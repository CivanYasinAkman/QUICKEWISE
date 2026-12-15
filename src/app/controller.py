"""Uygulama denetleyicisi: simülasyonu yürütür, durumu SQLite'a yazar, arayüze sade veri sunar.

Arayüz (PySide6) simülasyon, ML veya sensör modüllerini doğrudan çağırmaz; yalnızca bu
sınıfı kullanır (tez 3.10). Qt'ye bağımlılığı yoktur, bu yüzden ekransız test edilebilir.
"""
import json

from src.app import database, labels
from src.sensor.dispatch_policies import POLICIES
from src.sensor.experiment_config import SCENARIOS, prepare_scenario
from src.sensor.sensor_priority import build_priority, damage_class, read_csv
from src.sensor.simulation_kpis import calculate_kpis
from src.simulation.engine import HORIZON_MIN, SERVICE_MIN, Simulation
from src.simulation.run_experiments import ROOT, load_inputs


SNAPSHOT_VERSION = 1


class AppController:
    def __init__(self, db_path=":memory:"):
        self.buildings, self.roads, self.teams, self.events, self.predictions, self.statuses = load_inputs()
        scenario_dir = ROOT / "data" / "scenario"
        self.conn = database.connect(db_path)
        database.create_schema(self.conn)
        nodes = read_csv(scenario_dir / "nodes.csv")
        database.load_static(
            self.conn, neighborhoods=read_csv(scenario_dir / "neighborhoods.csv"),
            buildings=self.buildings, occupancy=read_csv(scenario_dir / "occupancy.csv"),
            nodes=nodes, roads=self.roads, teams=self.teams, events=self.events)
        self.node_xy = {n["node_id"]: (float(n["x_km"]), float(n["y_km"])) for n in nodes}
        self.sim = None
        self.run_id = None
        self.finished = False
        self.kpis = None
        self._logged = 0
        self._scenario = None

    # ---------- koşu yönetimi ----------
    @staticmethod
    def scenario_names():
        return list(SCENARIOS)

    @staticmethod
    def policy_names():
        return list(POLICIES)

    def start_run(self, scenario="S1_BASELINE", policy="QUAKEWISE", *,
                  service_min=SERVICE_MIN, horizon_min=HORIZON_MIN):
        """Yeni koşu başlatır; öncekinin tüm çalışma verisini siler (koşular arası izolasyon)."""
        # Önce geçerliliği doğrula; geçersiz parametre mevcut koşuyu/veriyi bozmasın.
        new_scenario = prepare_scenario(scenario, self.buildings, self.teams, self.events,
                                        self.predictions)
        new_sim = Simulation(policy, self.buildings, self.roads, new_scenario, self.statuses,
                             horizon_min=horizon_min, service_min=service_min)
        for table in database.RUNTIME_TABLES:
            self.conn.execute(f"DELETE FROM {table}")
        self._scenario, self.sim = new_scenario, new_sim
        self.sim.start()
        cursor = self.conn.execute(
            "INSERT INTO runs(scenario, policy, horizon_min, service_min, prediction_source, "
            "clock_min, finished) VALUES (?,?,?,?,?,0,0)",
            (scenario, policy, float(horizon_min), float(service_min), self._scenario["prediction_source"]))
        self.run_id = cursor.lastrowid
        self.finished, self.kpis, self._logged = False, None, 0
        self._sync()

    @property
    def clock(self):
        return self.sim.clock

    @property
    def horizon(self):
        return self.sim.horizon

    def next_event_time(self):
        return self.sim.next_event_time()

    def advance_to(self, minute):
        if self.finished:
            return
        self.sim.advance(minute)
        self._sync()
        if self.sim.clock >= self.sim.horizon - 1e-9:
            self._finish_run()

    def advance(self, delta_min):
        self.advance_to(self.sim.clock + delta_min)

    def step(self):
        """Sıradaki olaya atlar (olay yoksa ufka)."""
        upcoming = self.next_event_time()
        self.advance_to(self.horizon if upcoming is None else upcoming)

    def _finish_run(self):
        result = self.sim.finish()
        self.kpis = calculate_kpis(result["missions"], result["intervals"],
                                   team_ids=result["team_ids"], horizon_min=result["horizon_min"])
        self.finished = True
        self.conn.execute("UPDATE runs SET finished=1 WHERE run_id=?", (self.run_id,))
        self.conn.commit()

    # ---------- simülasyon -> SQLite ----------
    def _team_position(self, team):
        leg, now = team["leg"], self.sim.clock
        if team["state"] == "TRAVELING" and not team["stranded"] and leg:
            elapsed, cum, nodes = now - leg["depart"], leg["cum"], leg["nodes"]
            if elapsed >= cum[-1]:
                return self.node_xy[nodes[-1]]
            for i in range(len(cum) - 1):
                if cum[i] <= elapsed <= cum[i + 1]:
                    f = (elapsed - cum[i]) / (cum[i + 1] - cum[i]) if cum[i + 1] > cum[i] else 1.0
                    (ax, ay), (bx, by) = self.node_xy[nodes[i]], self.node_xy[nodes[i + 1]]
                    return ax + (bx - ax) * f, ay + (by - ay) * f
        return self.node_xy[team["node_id"]]

    def _mission_state(self, bid, priority, has_report):
        mission = self.sim.missions.get(bid)
        if mission is None:
            return "NOT_ACTIONABLE" if has_report else "NO_REPORT"
        if mission["completion_min"] is not None:
            return "COMPLETE"
        if mission["arrival_min"] is not None:
            return "ON_SITE"
        if mission["dispatch_min"] is not None:
            return "STRANDED" if self.sim.teams[mission["team_id"]]["stranded"] else "EN_ROUTE"
        return "WAITING"

    def _sync(self):
        sim, run = self.sim, self.run_id
        c = self.conn
        prediction_type = ("SYNTHETIC_STRESS_TEST" if self._scenario["prediction_source"]
                           == "SYNTHETIC_STRESS_TEST" else "MODEL_PREDICTION")
        for (kind, bid), minute in sim.report_times.items():
            if kind == "PHOTO_REPORT":
                value, source = str(damage_class(self.sim.predictions.get(bid))), prediction_type
            else:
                value, source = self.statuses[bid], "SYNTHETIC_SENSOR"
            c.execute("INSERT OR REPLACE INTO reports VALUES (?,?,?,?,?,?)",
                      (run, bid, kind, minute, value, source))

        priorities = build_priority(self.buildings, self.statuses, sim.predictions,
                                    sensor_received=sim.sensor_received, photo_received=sim.photo_received)
        c.execute("DELETE FROM building_status WHERE run_id=?", (run,))
        for row in priorities:
            bid = row["building_id"]
            has_report = bid in sim.first_report
            mission = sim.missions.get(bid)
            c.execute("INSERT INTO building_status VALUES (?,?,?,?,?,?,?,?)",
                      (run, bid, row["priority"], row["review_status"], row["sensor_status"],
                       row["predicted_damage"], self._mission_state(bid, row["priority"], has_report),
                       mission["team_id"] if mission else None))

        last_change = {}
        for entry in sim.log:
            if entry["event_type"] in ("ROAD_CLOSURE", "ROAD_REOPEN"):
                last_change[entry["target_id"]] = entry["time_min"]
        c.execute("DELETE FROM road_status WHERE run_id=?", (run,))
        c.executemany("INSERT INTO road_status VALUES (?,?,?,?)",
                      [(run, r["edge_id"], int(r["edge_id"] in sim.open_edges),
                        last_change.get(r["edge_id"])) for r in self.roads])

        c.execute("DELETE FROM team_state WHERE run_id=?", (run,))
        for tid in sorted(sim.teams):
            team = sim.teams[tid]
            x, y = self._team_position(team)
            state = "STRANDED" if team["stranded"] else team["state"]
            c.execute("INSERT INTO team_state VALUES (?,?,?,?,?,?,?)",
                      (run, tid, state, team["node_id"], team["mission"], x, y))

        routes = {a["building_id"]: a["route_edges"] for a in sim.assignments}
        c.execute("DELETE FROM assignments WHERE run_id=?", (run,))
        for bid, m in sorted(sim.missions.items()):
            if m["dispatch_min"] is not None:
                c.execute("INSERT INTO assignments VALUES (?,?,?,?,?,?,?)",
                          (run, bid, m["team_id"], m["dispatch_min"], m["arrival_min"],
                           m["completion_min"], json.dumps(routes.get(bid, []))))

        for seq in range(self._logged, len(sim.log)):
            e = sim.log[seq]
            c.execute("INSERT INTO event_log VALUES (?,?,?,?,?,?)",
                      (run, seq, e["time_min"], e["event_type"], e["target_id"], e["detail"]))
        self._logged = len(sim.log)
        c.execute("UPDATE runs SET clock_min=? WHERE run_id=?", (sim.clock, run))
        c.commit()

    # ---------- operatör görünümü ----------
    def run_info(self):
        row = self.conn.execute("SELECT * FROM runs WHERE run_id=?", (self.run_id,)).fetchone()
        return dict(row)

    def building_rows(self):
        rows = self.conn.execute("""
            SELECT b.building_id, b.building_name, n.name AS neighborhood, b.street, b.door_no,
                   b.has_sensor, o.units, o.people_per_unit, o.time_factor,
                   s.priority, s.review_status, s.sensor_status, s.damage_class, s.mission_state, s.team_id,
                   (SELECT received_min FROM reports r WHERE r.run_id=s.run_id AND r.building_id=b.building_id
                        AND r.kind='PHOTO_REPORT') AS photo_min,
                   (SELECT received_min FROM reports r WHERE r.run_id=s.run_id AND r.building_id=b.building_id
                        AND r.kind='SENSOR_REPORT') AS sensor_min,
                   a.dispatch_min, a.arrival_min, a.completion_min
            FROM buildings b JOIN neighborhoods n ON n.neighborhood_id=b.neighborhood_id
            JOIN occupancy o ON o.building_id=b.building_id
            JOIN building_status s ON s.building_id=b.building_id AND s.run_id=?
            LEFT JOIN assignments a ON a.building_id=b.building_id AND a.run_id=s.run_id
            ORDER BY b.building_id""", (self.run_id,)).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["estimated_people"] = round(d["units"] * d["people_per_unit"] * d["time_factor"])
            result.append(d)
        return result

    def team_rows(self):
        rows = self.conn.execute("""
            SELECT t.team_id, t.team_name, s.state, s.node_id, s.building_id, s.x_km, s.y_km,
                   nd.node_name
            FROM teams t JOIN team_state s ON s.team_id=t.team_id AND s.run_id=?
            JOIN nodes nd ON nd.node_id=s.node_id ORDER BY t.team_id""", (self.run_id,)).fetchall()
        return [dict(r) for r in rows if r["team_id"] in self.sim.teams]

    def event_rows(self):
        rows = self.conn.execute("SELECT * FROM event_log WHERE run_id=? ORDER BY seq", (self.run_id,))
        return [dict(r) for r in rows]

    def road_rows(self):
        rows = self.conn.execute("""
            SELECT r.edge_id, r.from_node, r.to_node, r.road_type, r.road_name, s.is_open, s.changed_min
            FROM roads r JOIN road_status s ON s.edge_id=r.edge_id AND s.run_id=?""", (self.run_id,))
        return [dict(r) for r in rows]

    def map_data(self):
        nodes = [dict(r) for r in self.conn.execute(
            "SELECT n.*, h.name AS neighborhood FROM nodes n LEFT JOIN neighborhoods h "
            "ON h.neighborhood_id=n.neighborhood_id")]
        return dict(nodes=nodes, roads=self.road_rows(), buildings=self.building_rows(),
                    teams=self.team_rows(), clock=self.clock)

    def summary(self):
        photo = self.conn.execute("SELECT COUNT(*) FROM reports WHERE run_id=? AND kind='PHOTO_REPORT'",
                                  (self.run_id,)).fetchone()[0]
        sensor = self.conn.execute("SELECT COUNT(*) FROM reports WHERE run_id=? AND kind='SENSOR_REPORT'",
                                   (self.run_id,)).fetchone()[0]
        states = dict(self.conn.execute(
            "SELECT mission_state, COUNT(*) FROM building_status WHERE run_id=? GROUP BY mission_state",
            (self.run_id,)).fetchall())
        closed = self.conn.execute("SELECT COUNT(*) FROM road_status WHERE run_id=? AND is_open=0",
                                   (self.run_id,)).fetchone()[0]
        total_sensors = self.conn.execute("SELECT COUNT(*) FROM buildings WHERE has_sensor=1").fetchone()[0]
        return dict(photo_reports=photo, sensor_reports=sensor, buildings=len(self.buildings),
                    sensored_buildings=total_sensors, mission_states=states, closed_roads=closed,
                    finished=self.finished, kpis=self.kpis, run=self.run_info())

    # ---------- vatandaş görünümü ----------
    def neighborhoods(self):
        return [dict(r) for r in self.conn.execute("SELECT * FROM neighborhoods ORDER BY neighborhood_id")]

    def citizen_snapshot(self):
        """Ağdan paylaşılan, yalnızca vatandaş ekranının gösterdiği bilgi (salt okunur anlık görüntü).

        Doluluk, ekip, öncelik, senaryo/politika adı ve operatör kontrolü içermez.
        """
        return {"version": SNAPSHOT_VERSION, "clock_min": float(self.clock),
                "horizon_min": float(self.horizon), "finished": bool(self.finished),
                "neighborhoods": [dict(neighborhood_id=h["neighborhood_id"], name=h["name"])
                                  for h in self.neighborhoods()],
                "rows": self.citizen_lookup()}

    def citizen_lookup(self, neighborhood_id=None, query=""):
        """Yalnızca ulaşmış kayıtları gösterir. Doluluk, ekip, öncelik sayısı döndürülmez."""
        needle = labels.normalize(query)
        rows = self.conn.execute("""
            SELECT b.building_id, b.building_name, b.street, b.door_no, n.name AS neighborhood,
                   b.neighborhood_id AS neighborhood_id,
                   s.review_status, s.sensor_status, s.damage_class,
                   p.received_min AS photo_min, v.received_min AS sensor_min
            FROM buildings b JOIN neighborhoods n ON n.neighborhood_id=b.neighborhood_id
            JOIN building_status s ON s.building_id=b.building_id AND s.run_id=?
            LEFT JOIN reports p ON p.run_id=s.run_id AND p.building_id=b.building_id AND p.kind='PHOTO_REPORT'
            LEFT JOIN reports v ON v.run_id=s.run_id AND v.building_id=b.building_id AND v.kind='SENSOR_REPORT'
            WHERE (? IS NULL OR b.neighborhood_id=?) ORDER BY b.building_id""",
                                 (self.run_id, neighborhood_id, neighborhood_id)).fetchall()
        result = []
        for r in rows:
            if needle and needle not in labels.normalize(r["building_id"]) \
                    and needle not in labels.normalize(r["building_name"]):
                continue
            has_photo, has_sensor = r["photo_min"] is not None, r["sensor_min"] is not None
            entry = dict(building_id=r["building_id"], building_name=r["building_name"],
                         address=f"{r['street']} No: {r['door_no']}", neighborhood=r["neighborhood"],
                         neighborhood_id=r["neighborhood_id"], has_record=has_photo or has_sensor)
            if not entry["has_record"]:
                entry.update(status=labels.NO_RECORD, image_text="", sensor_text="", report_min=None)
            else:
                entry["status"] = (labels.STATUS_REVIEW if r["review_status"] in labels.NEEDS_REVIEW
                                   else labels.STATUS_PRELIMINARY)
                entry["image_text"] = (labels.DAMAGE_CITIZEN[r["damage_class"]] if has_photo
                                       else labels.NO_PHOTO_RECORD)
                entry["sensor_text"] = (labels.SENSOR_CITIZEN[r["sensor_status"]] if has_sensor
                                        else labels.NO_SENSOR_RECORD)
                entry["report_min"] = min(m for m in (r["photo_min"], r["sensor_min"]) if m is not None)
            result.append(entry)
        return result
