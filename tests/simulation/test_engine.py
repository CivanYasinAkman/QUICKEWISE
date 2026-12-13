"""Simülasyon motoru testleri.  Kök dizinden:  python -m unittest tests.simulation.test_engine -v"""
import unittest

from src.sensor.experiment_config import experiment_plan, prepare_scenario
from src.simulation.engine import run_simulation
from src.simulation.run_experiments import load_inputs

# Küçük deneme ağı:  C --5-- A --5-- B1      alternatif: C --8-- D --8-- B1
BUILDINGS = [dict(building_id="B001", neighborhood="N1", node_id="B1", has_sensor="0"),
             dict(building_id="B002", neighborhood="N1", node_id="B2", has_sensor="0")]
ROADS = [dict(edge_id="E1", from_node="C", to_node="A", travel_min="5"),
         dict(edge_id="E2", from_node="A", to_node="B1", travel_min="5"),
         dict(edge_id="E3", from_node="C", to_node="D", travel_min="8"),
         dict(edge_id="E4", from_node="D", to_node="B1", travel_min="8"),
         dict(edge_id="E5", from_node="C", to_node="B2", travel_min="4")]
STATUSES = {"B001": "UNKNOWN", "B002": "UNKNOWN"}


def ev(t, kind, target):
    return dict(event_id=f"{kind}{t}{target}", time_min=t, event_type=kind, target_id=target)


def toy(events, roads=ROADS, damage=None, teams=1, **options):
    scenario = dict(teams=[dict(team_id=f"T{i}", node_id="C", state="AVAILABLE")
                           for i in range(1, teams + 1)],
                    events=events, predictions=damage or {"B001": 3, "B002": 3})
    return run_simulation("QUAKEWISE", BUILDINGS, roads, scenario, STATUSES, **options)


def mission(result, bid="B001"):
    return next(m for m in result["missions"] if m["building_id"] == bid)


class ToyNetwork(unittest.TestCase):
    def test_basic_timing_and_kpis(self):
        r = toy([ev(2, "PHOTO_REPORT", "B001")], damage={"B001": 3})
        m = mission(r)
        self.assertEqual((m["ready_min"], m["dispatch_min"], m["arrival_min"], m["completion_min"]),
                         (2, 2, 12, 42))
        self.assertEqual((m["travel_min"], m["replan_count"]), (10.0, 0))
        self.assertEqual(r["kpis"]["average_response_min"], 10.0)
        self.assertEqual(r["kpis"]["team_utilization_percent"], round(100 * 40 / 180, 4))

    def test_no_dispatch_before_report_arrives(self):
        r = toy([ev(2, "PHOTO_REPORT", "B001"), ev(50, "PHOTO_REPORT", "B002")], teams=2)
        self.assertEqual(mission(r, "B002")["ready_min"], 50)
        self.assertEqual(mission(r, "B002")["dispatch_min"], 50)
        self.assertEqual([a["building_id"] for a in r["assignments"] if a["time_min"] < 50], ["B001"])

    def test_closure_ahead_of_team_triggers_replan_at_next_node(self):
        # t=6: ekip C-A yolunda (5 dk), A-B1 kapanıyor -> A'da (t=7... ) yeniden planlar
        r = toy([ev(2, "PHOTO_REPORT", "B001"), ev(6, "ROAD_CLOSURE", "E2")], damage={"B001": 3})
        m = mission(r)
        # C-A 2..7, A'dan C-D-B1: 5+8+8 = 21 -> varış 28
        self.assertEqual((m["arrival_min"], m["completion_min"], m["replan_count"]), (28, 58, 1))
        self.assertEqual(m["travel_min"], 5 + 21)

    def test_closing_the_edge_already_being_traveled_is_not_a_replan(self):
        r = toy([ev(2, "PHOTO_REPORT", "B001"), ev(3, "ROAD_CLOSURE", "E1")], damage={"B001": 3})
        m = mission(r)  # E1 üzerinde; bitirir, kalan rota (E2) açık
        self.assertEqual((m["arrival_min"], m["replan_count"]), (12, 0))

    def test_stranded_team_waits_then_resumes_on_reopen(self):
        roads = ROADS[:2]  # alternatif yol yok
        r = toy([ev(2, "PHOTO_REPORT", "B001"), ev(6, "ROAD_CLOSURE", "E2"),
                 ev(20, "ROAD_REOPEN", "E2")], roads=roads, damage={"B001": 3})
        m = mission(r)  # A'da 7..20 bekler, 20'de 5 dk -> 25 varış
        self.assertEqual((m["arrival_min"], m["completion_min"], m["replan_count"]), (25, 55, 1))
        self.assertEqual(m["travel_min"], 5 + 5)
        self.assertEqual(r["intervals"], [dict(team_id="T1", start_min=2, end_min=55)])

    def test_closure_then_reopen_before_replan_point_keeps_route(self):
        r = toy([ev(2, "PHOTO_REPORT", "B001"), ev(5, "ROAD_CLOSURE", "E2"),
                 ev(6, "ROAD_REOPEN", "E2")], damage={"B001": 3})
        m = mission(r)  # A'ya t=7'de varıp rota geçerli
        self.assertEqual((m["arrival_min"], m["replan_count"]), (12, 0))

    def test_horizon_clips_unfinished_work(self):
        r = toy([ev(2, "PHOTO_REPORT", "B001")], damage={"B001": 3}, horizon_min=20)
        m = mission(r)
        self.assertEqual((m["arrival_min"], m["completion_min"]), (12, None))
        self.assertEqual(r["intervals"], [dict(team_id="T1", start_min=2, end_min=20)])
        self.assertEqual(r["kpis"]["team_utilization_percent"], 90.0)
        self.assertEqual(r["kpis"]["unserved"], 0)

    def test_unreported_building_is_not_a_mission(self):
        r = toy([ev(2, "PHOTO_REPORT", "B001")])
        self.assertEqual([m["building_id"] for m in r["missions"]], ["B001"])

    def test_deterministic(self):
        events = [ev(2, "PHOTO_REPORT", "B001"), ev(6, "ROAD_CLOSURE", "E2")]
        self.assertEqual(toy(events)["missions"], toy(events)["missions"])


class ParameterValidation(unittest.TestCase):
    """Buse'nin PR #7 yorumu: süre parametreleri sonlu ve > 0 olmalı."""

    def test_invalid_service_and_horizon_are_rejected(self):
        for bad in (-1, 0, float("nan"), float("inf"), "abc", None):
            with self.assertRaises(ValueError, msg=f"service_min={bad!r}"):
                toy([], service_min=bad)
            with self.assertRaises(ValueError, msg=f"horizon_min={bad!r}"):
                toy([], horizon_min=bad)

    def test_valid_small_values_still_work(self):
        r = toy([ev(2, "PHOTO_REPORT", "B001")], service_min=0.5, horizon_min=1)
        self.assertEqual(r["horizon_min"], 1.0)


class CommandLine(unittest.TestCase):
    """run_experiments.py komut satırı uç durumları (PR #7)."""

    def run_cli(self, *args):
        import subprocess, sys, tempfile
        from pathlib import Path
        out = tempfile.mkdtemp()
        root = Path(__file__).resolve().parents[2]
        proc = subprocess.run([sys.executable, "-m", "src.simulation.run_experiments",
                               "--out", out, *args], cwd=root, capture_output=True, text=True)
        return proc, Path(out)

    def test_horizon_1_writes_valid_empty_csvs(self):
        import csv
        from src.simulation.engine import LOG_FIELDS, MISSION_FIELDS
        proc, out = self.run_cli("--horizon", "1")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with (out / "runs" / "S1_BASELINE__FCFS_missions.csv").open(encoding="utf-8") as f:
            self.assertEqual(next(csv.reader(f)), list(MISSION_FIELDS))
        with (out / "runs" / "S1_BASELINE__FCFS_events.csv").open(encoding="utf-8") as f:
            self.assertEqual(next(csv.reader(f)), list(LOG_FIELDS))
        self.assertEqual(len(list((out / "runs").glob("*.csv"))), 36)

    def test_non_positive_service_min_fails_before_running(self):
        for bad in ("-1", "0", "nan", "inf"):
            proc, out = self.run_cli("--service-min", bad)
            self.assertNotEqual(proc.returncode, 0, bad)
            self.assertIn("service-min", proc.stderr)
            self.assertFalse((out / "kpi_summary.csv").exists())


class RepositoryScenarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.buildings, cls.roads, cls.teams, cls.events, preds, cls.statuses = load_inputs()
        cls.edge = {r["edge_id"]: r for r in cls.roads}
        cls.results = {}
        for name, policy in experiment_plan():
            scenario = prepare_scenario(name, cls.buildings, cls.teams, cls.events, preds)
            cls.results[name, policy] = (scenario, run_simulation(
                policy, cls.buildings, cls.roads, scenario, cls.statuses))

    def test_all_18_runs_complete_with_valid_kpis(self):
        self.assertEqual(len(self.results), 18)
        for (_, _), (_, r) in self.results.items():
            self.assertEqual(r["kpis"]["missions"], len(r["missions"]))
            self.assertLessEqual(r["kpis"]["team_utilization_percent"], 100)

    def test_independent_replay_of_every_assignment(self):
        """Olay dosyasından bağımsız olarak: rapor önce gelmiş, rota o an açık, ekip tek görevde."""
        for (name, policy), (scenario, r) in self.results.items():
            reports, road_events = {}, []
            for e in scenario["events"]:
                if e["event_type"] in ("PHOTO_REPORT", "SENSOR_REPORT"):
                    reports[e["target_id"]] = min(reports.get(e["target_id"], 1e9), float(e["time_min"]))
                else:
                    road_events.append((float(e["time_min"]), e["event_type"], e["target_id"]))
            for a in r["assignments"]:
                closed = set()
                for t, kind, edge in sorted(road_events):
                    if t <= a["time_min"]:
                        closed.add(edge) if kind == "ROAD_CLOSURE" else closed.discard(edge)
                msg = f"{name}/{policy}: {a}"
                self.assertLessEqual(reports[a["building_id"]], a["time_min"], msg)
                self.assertFalse(closed & set(a["route_edges"]), msg)
            ids = [a["building_id"] for a in r["assignments"]]
            self.assertEqual(len(ids), len(set(ids)), f"{name}/{policy}: ayni bina iki kez atandi")

    def test_without_closures_travel_equals_shortest_path_from_start(self):
        try:
            import networkx as nx  # yalnızca test için bağımsız kontrol
        except ImportError:
            self.skipTest("networkx kurulu degil (pip install networkx)")
        graph = nx.Graph()
        for road in self.roads:
            graph.add_edge(road["from_node"], road["to_node"], w=float(road["travel_min"]))
        node = {b["building_id"]: b["node_id"] for b in self.buildings}
        scenario, r = self.results["S1_BASELINE", "NEAREST_TEAM"]
        first = [a for a in r["assignments"] if a["time_min"] == min(x["time_min"] for x in r["assignments"])]
        for a in first:  # ilk atamalar merkezden çıkar
            m = next(x for x in r["missions"] if x["building_id"] == a["building_id"])
            expected = nx.dijkstra_path_length(graph, "C01", node[a["building_id"]], weight="w")
            self.assertAlmostEqual(m["arrival_min"] - m["dispatch_min"], expected, places=4)

    def test_closure_scenario_differs_only_when_closures_enabled(self):
        for policy in ("FCFS", "NEAREST_TEAM", "QUAKEWISE"):
            self.assertEqual(self.results["S1_BASELINE", policy][1]["log"]
                             != self.results["S4_ROAD_CLOSURES", policy][1]["log"], True)
            closures = [x for x in self.results["S1_BASELINE", policy][1]["log"]
                        if x["event_type"].startswith("ROAD_")]
            self.assertEqual(closures, [])


if __name__ == "__main__":
    unittest.main()
