"""QUAKEWISE olay tabanlı simülasyon motoru (yalnızca standart kütüphane).

Saat dakika cinsindendir (deprem = 0). Kurallar:
  * Aynı dakikadaki TÜM olaylar işlendikten sonra tek bir karar anı çalışır.
  * Karar, yalnızca o ana kadar ulaşmış raporlara ve açık yollara dayanır.
  * Yol kapanırsa yoldaki ekip, üzerinde bulunduğu yolu bitirir; kapalı yol
    kalan rotadaysa bir sonraki düğümde rotayı yeniden planlar. Rota yoksa
    o düğümde bekler, yol açılınca devam eder. Görev iptal edilmez.
  * Görev bitince ekip bulunduğu binada AVAILABLE olur (merkeze dönmez).
Rastgelelik yoktur: aynı girdi her zaman aynı sonucu verir.
"""
import heapq
import itertools
import math

from src.sensor.dispatch_policies import dispatch
from src.sensor.sensor_priority import build_priority
from src.sensor.simulation_kpis import calculate_kpis
from src.sensor.team_dispatch import open_graph, shortest_route

HORIZON_MIN = 180
SERVICE_MIN = 30
_ROUND = 6
# Aynı dakikada işlem sırası: yollar, raporlar, ekip olayları
_ORDER = {"ROAD_CLOSURE": 0, "ROAD_REOPEN": 0, "PHOTO_REPORT": 1,
          "SENSOR_REPORT": 1, "REPLAN": 2, "ARRIVE": 3, "COMPLETE": 4}
LOG_FIELDS = ("time_min", "event_type", "target_id", "detail")
MISSION_FIELDS = ("building_id", "team_id", "ready_min", "dispatch_min",
                  "arrival_min", "completion_min", "high_priority",
                  "travel_min", "replan_count")


def _positive_finite(name, value):
    """Süre parametreleri sonlu ve sıfırdan büyük olmalı; aksi halde olay sırası bozulur."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} bir sayı olmalı: {value!r}") from None
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{name} sonlu ve sıfırdan büyük olmalı: {value!r}")
    return number


class Simulation:
    def __init__(self, policy, buildings, roads, scenario, statuses, *,
                 horizon_min=HORIZON_MIN, service_min=SERVICE_MIN):
        self.policy = policy
        self.buildings = buildings
        self.roads = roads
        self.scenario = scenario
        self.statuses = statuses
        self.horizon = _positive_finite("horizon_min", horizon_min)
        self.service = _positive_finite("service_min", service_min)
        self.destination = {b["building_id"]: b["node_id"] for b in buildings}
        self.edge_min = {r["edge_id"]: float(r["travel_min"]) for r in roads}
        self.open_edges = set(self.edge_min)
        self.teams = {t["team_id"]: dict(team_id=t["team_id"], node_id=t["node_id"],
                                         state="AVAILABLE", mission=None, leg=None,
                                         token=0, stranded=False, pending_replan=False)
                      for t in scenario["teams"]}
        self.predictions = scenario["predictions"]
        self.sensor_received, self.photo_received = set(), set()
        self.first_report = {}
        self.report_times = {}  # (olay turu, bina) -> ulaşma dakikası
        self.missions, self.assigned = {}, set()
        self.intervals, self.log, self.assignments = [], [], []
        self.queue, self.seq = [], itertools.count()
        self.clock, self.started = 0.0, False

    # ---------- kuyruk ----------
    def _push(self, time, kind, payload):
        t = round(float(time), _ROUND)
        if t <= self.horizon + 1e-9:
            heapq.heappush(self.queue, (t, _ORDER[kind], next(self.seq), kind, payload))

    def _note(self, now, kind, target, detail=""):
        self.log.append(dict(time_min=now, event_type=kind, target_id=target, detail=detail))

    def start(self):
        """Senaryo olaylarını kuyruğa koyar (bir kez)."""
        if self.started:
            return
        self.started = True
        for e in self.scenario["events"]:
            if e["event_type"] not in _ORDER:
                raise ValueError(f"Bilinmeyen olay turu: {e['event_type']}")
            self._push(e["time_min"], e["event_type"], e["target_id"])

    def next_event_time(self):
        """Sıradaki olayın dakikası; olay kalmadıysa None."""
        return self.queue[0][0] if self.queue else None

    def advance(self, until):
        """Saati `until` dakikasına (en fazla ufuk) ilerletir; o ana dek olan olayları işler."""
        self.start()
        until = min(float(until), self.horizon)
        while self.queue and self.queue[0][0] <= until + 1e-9:
            now = self.queue[0][0]
            while self.queue and self.queue[0][0] == now:
                _, _, _, kind, payload = heapq.heappop(self.queue)
                getattr(self, "_on_" + kind.lower())(now, payload)
            self._decide(now)
        self.clock = max(self.clock, until)

    def run(self):
        """Tüm koşuyu ufka kadar çalıştırıp sonucu döndürür."""
        self.advance(self.horizon)
        return self._finish()

    # ---------- dış olaylar ----------
    def _on_photo_report(self, now, bid):
        self._report(now, bid, self.photo_received, "PHOTO_REPORT")

    def _on_sensor_report(self, now, bid):
        self._report(now, bid, self.sensor_received, "SENSOR_REPORT")

    def _report(self, now, bid, received, kind):
        if bid not in self.destination:
            raise ValueError(f"Tanimsiz bina: {bid}")
        received.add(bid)
        self.first_report.setdefault(bid, now)
        self.report_times.setdefault((kind, bid), now)
        self._note(now, kind, bid)

    def _on_road_reopen(self, now, edge):
        self._check_edge(edge)
        self.open_edges.add(edge)
        self._note(now, "ROAD_REOPEN", edge)

    def _on_road_closure(self, now, edge):
        self._check_edge(edge)
        self.open_edges.discard(edge)
        self._note(now, "ROAD_CLOSURE", edge)
        for team in self.teams.values():
            leg = team["leg"]
            if team["state"] != "TRAVELING" or team["stranded"] or leg is None \
                    or team["pending_replan"]:
                continue
            elapsed = now - leg["depart"]
            # Ekibin henüz geçmediği ilk düğüm: üzerinde olduğu yol bitirilir
            k = next((i for i, c in enumerate(leg["cum"]) if c >= elapsed - 1e-9), None)
            if k is None or not any(e not in self.open_edges for e in leg["edges"][k:]):
                continue
            team["pending_replan"] = True
            self._push(leg["depart"] + leg["cum"][k], "REPLAN", (team["team_id"], team["token"], k))

    def _check_edge(self, edge):
        if edge not in self.edge_min:
            raise ValueError(f"Tanimsiz yol: {edge}")

    # ---------- ekip olayları ----------
    def _start_leg(self, team, now, nodes, edges):
        cum = [0.0]
        for e in edges:
            cum.append(cum[-1] + self.edge_min[e])
        team["token"] += 1
        team["leg"] = dict(depart=now, nodes=list(nodes), edges=list(edges), cum=cum)
        team["stranded"] = team["pending_replan"] = False
        self._push(now + cum[-1], "ARRIVE", (team["team_id"], team["token"]))

    def _end_leg(self, team, now):
        mission = self.missions[team["mission"]]
        mission["travel_min"] += max(0.0, now - team["leg"]["depart"])
        team["leg"] = None

    def _route(self, start, building_id):
        return shortest_route(open_graph(self.roads, set(self.open_edges)),
                              start, self.destination[building_id])

    def _on_replan(self, now, payload):
        tid, token, k = payload
        team = self.teams[tid]
        if token != team["token"]:
            return
        team["pending_replan"] = False
        leg, bid = team["leg"], team["mission"]
        if all(e in self.open_edges for e in leg["edges"][k:]):
            return  # yol bu arada açıldı, rota hâlâ geçerli
        node = leg["nodes"][k]
        route = self._route(node, bid)
        self._end_leg(team, now)
        team["node_id"] = node
        team["token"] += 1  # eski varış olayını geçersiz kıl
        if route is None:
            team["stranded"] = True
            self._note(now, "STRANDED", tid, f"{bid} icin rota yok, {node} dugumunde bekliyor")
            return
        self.missions[bid]["replan_count"] += 1
        self._start_leg(team, now, route[1], route[2])
        self._note(now, "REPLAN", tid, f"{bid}: yeni rota {route[0]:.2f} dk")

    def _on_arrive(self, now, payload):
        tid, token = payload
        team = self.teams[tid]
        if token != team["token"]:
            return
        bid = team["mission"]
        self._end_leg(team, now)
        team["state"], team["node_id"] = "ON_SITE", self.destination[bid]
        self.missions[bid]["arrival_min"] = now
        self._note(now, "ARRIVE", tid, bid)
        self._push(now + self.service, "COMPLETE", (tid, token))

    def _on_complete(self, now, payload):
        tid, _ = payload
        team = self.teams[tid]
        bid = team["mission"]
        self.missions[bid]["completion_min"] = now
        self.intervals.append(dict(team_id=tid, start_min=self.missions[bid]["dispatch_min"], end_min=now))
        team["state"], team["mission"] = "AVAILABLE", None
        self._note(now, "COMPLETE", tid, bid)

    # ---------- karar anı ----------
    def _decide(self, now):
        for tid in sorted(self.teams):  # rotası olmayan ekipleri tekrar dene
            team = self.teams[tid]
            if team["stranded"]:
                route = self._route(team["node_id"], team["mission"])
                if route is not None:
                    self.missions[team["mission"]]["replan_count"] += 1
                    self._start_leg(team, now, route[1], route[2])
                    self._note(now, "REPLAN", tid, f"{team['mission']}: yol acildi, devam ediyor")

        priorities = build_priority(self.buildings, self.statuses, self.predictions,
                                    sensor_received=self.sensor_received,
                                    photo_received=self.photo_received)
        for row in priorities:
            bid = row["building_id"]
            if row["priority"] > 0 and bid not in self.missions:
                self.missions[bid] = dict(building_id=bid, team_id=None, ready_min=now,
                                          dispatch_min=None, arrival_min=None,
                                          completion_min=None, high_priority=row["priority"] == 3,
                                          travel_min=0.0, replan_count=0)
        available = {t for t, v in self.teams.items() if v["state"] == "AVAILABLE"}
        if not available or all(b in self.assigned for b in self.missions):
            return
        team_rows = [dict(team_id=t["team_id"], node_id=t["node_id"], state=t["state"])
                     for t in self.teams.values()]
        decisions = dispatch(self.policy, priorities, self.buildings, team_rows, self.roads,
                             open_edge_ids=set(self.open_edges),
                             eligible_building_ids=self.sensor_received | self.photo_received,
                             assigned_building_ids=set(self.assigned),
                             report_times=dict(self.first_report))
        for d in decisions:
            if d["status"] == "ASSIGNED":
                self._assign(now, d, available)

    def _assign(self, now, d, available):
        bid, tid = d["building_id"], d["team_id"]
        # Savunma kontrolleri: bilgi sızıntısı, kapalı yol, çifte atama
        if tid not in available or bid in self.assigned:
            raise RuntimeError(f"Gecersiz atama: {tid} -> {bid}")
        if bid not in self.first_report or self.first_report[bid] > now:
            raise RuntimeError(f"Bilgi sizintisi: {bid} raporu henuz gelmedi (dk {now})")
        if any(e not in self.open_edges for e in d["route_edges"]):
            raise RuntimeError(f"Kapali yol secildi: {bid} (dk {now})")
        team = self.teams[tid]
        available.discard(tid)
        self.assigned.add(bid)
        mission = self.missions[bid]
        mission["team_id"], mission["dispatch_min"] = tid, now
        team["state"], team["mission"] = "TRAVELING", bid
        self._start_leg(team, now, d["route_nodes"], d["route_edges"])
        self.assignments.append(dict(time_min=now, team_id=tid, building_id=bid,
                                     route_edges=list(d["route_edges"])))
        eta = now + team["leg"]["cum"][-1]
        self._note(now, "ASSIGN", tid, f"{bid} tahmini varis dk {eta:.2f}")

    # ---------- sonuç ----------
    def finish(self):
        """Koşuyu kapatır (yoldaki ekipleri ufukta keser) ve sonucu döndürür."""
        return self._finish()

    def _finish(self):
        for team in self.teams.values():
            if team["leg"] is not None:  # ufukta hâlâ yolda
                self._end_leg(team, self.horizon)
            if team["mission"] is not None:
                start = self.missions[team["mission"]]["dispatch_min"]
                self.intervals.append(dict(team_id=team["team_id"], start_min=start,
                                           end_min=self.horizon))
        rows = []
        for bid in sorted(self.missions):
            m = dict(self.missions[bid])
            m["travel_min"] = round(m["travel_min"], 4)
            rows.append(m)
        return dict(missions=rows, intervals=self.intervals, log=self.log,
                    assignments=self.assignments, team_ids=sorted(self.teams),
                    horizon_min=self.horizon)


def run_simulation(policy, buildings, roads, scenario, statuses, **options):
    """Tek koşu: görev kayıtlarını, KPI'ları ve olay günlüğünü döndürür."""
    result = Simulation(policy, buildings, roads, scenario, statuses, **options).run()
    result["kpis"] = calculate_kpis(result["missions"], result["intervals"],
                                    team_ids=result["team_ids"],
                                    horizon_min=result["horizon_min"])
    return result
