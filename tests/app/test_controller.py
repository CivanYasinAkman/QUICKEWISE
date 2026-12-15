"""Denetleyici testleri (tez 4.5): ekransız. Kök dizinden: python -m unittest tests.app.test_controller -v"""
import unittest

from src.app import labels
from src.app.controller import AppController


class ControllerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = AppController()

    def run_to(self, minute, scenario="S4_ROAD_CLOSURES", policy="QUAKEWISE"):
        self.c.start_run(scenario, policy)
        self.c.advance_to(minute)

    def test_citizen_sees_nothing_before_any_report(self):
        self.run_to(0)
        rows = self.c.citizen_lookup()
        self.assertEqual(len(rows), 30)
        self.assertFalse(any(r["has_record"] for r in rows))
        self.assertTrue(all(r["status"] == labels.NO_RECORD for r in rows))

    def test_future_reports_are_hidden(self):
        """Bir bina yalnızca raporu ulaştıktan sonra görünür (gelecek olay gizli)."""
        arrivals = {}
        for e in self.c.events:
            if e["event_type"] in ("PHOTO_REPORT", "SENSOR_REPORT"):
                arrivals[e["target_id"]] = min(arrivals.get(e["target_id"], 1e9), float(e["time_min"]))
        for minute in (5, 20, 47, 90):
            self.run_to(minute)
            for r in self.c.citizen_lookup():
                self.assertEqual(r["has_record"], arrivals[r["building_id"]] <= minute, (minute, r["building_id"]))

    def test_no_record_is_distinct_from_no_visible_damage(self):
        self.run_to(100)
        # Hazır tahminlerden "belirgin hasar yok" (sınıf 0) olan bir bina seç; sabit bina kimliği varsayma.
        class0 = sorted(b for b, v in self.c.predictions.items() if str(v) == "0")
        self.assertTrue(class0, "veride sınıf 0 tahmini olan bina yok")
        bid = class0[0]
        no_damage = next(r for r in self.c.citizen_lookup() if r["building_id"] == bid)
        self.assertTrue(no_damage["has_record"])
        self.assertIn("güvenli olduğu anlamına gelmez", no_damage["image_text"])
        self.run_to(0)
        empty = self.c.citizen_lookup(query=bid)[0]
        self.assertEqual(empty["status"], labels.NO_RECORD)
        self.assertNotIn("hasar işareti yok", empty["image_text"])

    def test_citizen_rows_never_expose_operator_data(self):
        self.run_to(100)
        forbidden = {"estimated_people", "units", "people_per_unit", "team_id", "priority",
                     "mission_state", "dispatch_min", "route_edges"}
        for r in self.c.citizen_lookup():
            self.assertFalse(forbidden & set(r), r)
            self.assertNotIn("güvenli", r["status"].lower().replace("güvenli olduğu", ""))

    def test_missing_and_invalid_sensor_wording(self):
        self.run_to(100)
        texts = {r["building_id"]: r["sensor_text"] for r in self.c.citizen_lookup()}
        self.assertEqual(texts["B007"], labels.SENSOR_CITIZEN["UNKNOWN"])   # eksik veri
        self.assertEqual(texts["B008"], labels.SENSOR_CITIZEN["INVALID"])   # geçersiz akış
        self.assertEqual(texts["B002"], labels.NO_SENSOR_RECORD)            # sensörsüz bina

    def test_neighborhood_and_search_filters(self):
        self.run_to(100)
        self.assertEqual({r["neighborhood"] for r in self.c.citizen_lookup("N2")}, {"Papatya Mahallesi"})
        self.assertEqual(len(self.c.citizen_lookup("N2")), 10)
        self.assertEqual([r["building_id"] for r in self.c.citizen_lookup(query="b012")], ["B012"])
        self.assertEqual([r["building_id"] for r in self.c.citizen_lookup(query="BAHAR")], ["B001"])
        self.assertEqual(self.c.citizen_lookup("N3", "B001"), [])

    def test_runs_are_isolated_and_repeatable(self):
        self.run_to(120)
        first = (self.c.building_rows(), self.c.summary()["mission_states"])
        self.run_to(60, scenario="S3_MORE_TEAMS", policy="FCFS")
        self.run_to(120)
        self.assertEqual((self.c.building_rows(), self.c.summary()["mission_states"]), first)
        runs = {r[0] for r in self.c.conn.execute("SELECT DISTINCT run_id FROM reports")}
        self.assertEqual(runs, {self.c.run_id})  # eski koşunun verisi kalmadı

    def test_step_by_step_equals_single_jump(self):
        self.run_to(75)
        jump = (self.c.building_rows(), self.c.team_rows(), self.c.road_rows())
        self.c.start_run("S4_ROAD_CLOSURES", "QUAKEWISE")
        while self.c.next_event_time() is not None and self.c.next_event_time() <= 75:
            self.c.step()
        self.c.advance_to(75)  # pause/step sonrası aynı ana getir
        self.assertEqual((self.c.building_rows(), self.c.team_rows(), self.c.road_rows()), jump)

    def test_closed_road_layer_follows_events(self):
        self.run_to(45)  # 12, 25, 40. dakikalarda kapanan üç yol
        self.assertEqual(self.c.summary()["closed_roads"], 3)
        self.c.advance_to(60)  # 55'te E026 açıldı, 60'ta E023 kapandı
        self.assertEqual(self.c.summary()["closed_roads"], 3)
        self.run_to(60, scenario="S1_BASELINE")
        self.assertEqual(self.c.summary()["closed_roads"], 0)

    def test_finished_run_has_kpis_matching_batch_runner(self):
        self.run_to(180)
        self.assertTrue(self.c.finished)
        import csv
        with open("data/simulation/kpi_summary.csv", encoding="utf-8") as f:
            row = next(r for r in csv.DictReader(f)
                       if r["scenario"] == "S4_ROAD_CLOSURES" and r["policy"] == "QUAKEWISE")
        self.assertEqual((self.c.kpis["arrived"], self.c.kpis["completed"]), (int(row["arrived"]), int(row["completed"])))

    def test_reports_carry_source_type(self):
        self.run_to(100)
        kinds = {tuple(r) for r in self.c.conn.execute("SELECT DISTINCT kind, source_type FROM reports")}
        self.assertEqual(kinds, {("PHOTO_REPORT", "MODEL_PREDICTION"), ("SENSOR_REPORT", "SYNTHETIC_SENSOR")})
        self.run_to(100, scenario="S6_HIGH_DEMAND")
        self.assertIn(("PHOTO_REPORT", "SYNTHETIC_STRESS_TEST"),
                      {tuple(r) for r in self.c.conn.execute("SELECT DISTINCT kind, source_type FROM reports")})


if __name__ == "__main__":
    unittest.main()

    def test_invalid_parameters_do_not_wipe_the_current_run(self):
        self.run_to(60)
        before = len(self.c.event_rows())
        for kwargs in (dict(service_min=-1), dict(service_min=0), dict(horizon_min=0)):
            with self.assertRaises(ValueError):
                self.c.start_run("S4_ROAD_CLOSURES", "QUAKEWISE", **kwargs)
        self.assertEqual(len(self.c.event_rows()), before)
