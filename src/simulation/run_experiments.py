"""6 senaryo x 3 politika = 18 koşuyu çalıştırır.

Kök dizinden:  python -m src.simulation.run_experiments
Çıktılar:      data/simulation/kpi_summary.csv  ve  data/simulation/runs/
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(getattr(sys, "_MEIPASS", None) or Path(__file__).resolve().parents[2])  # PyInstaller paketinde veri _MEIPASS altındadır
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.sensor.experiment_config import experiment_plan, prepare_scenario  # noqa: E402
from src.sensor.sensor_priority import read_csv, sensor_statuses  # noqa: E402
from src.simulation.engine import (HORIZON_MIN, LOG_FIELDS, MISSION_FIELDS,  # noqa: E402
                                   SERVICE_MIN, _positive_finite, run_simulation)


def write_csv(path, rows, fields=None):
    """Boş liste de geçerli CSV üretir: başlıklar her zaman `fields` ile (yoksa ilk satırdan) gelir."""
    if fields is None:
        if not rows:
            raise ValueError("Boş satır listesi için fields verilmeli")
        fields = list(rows[0])
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: ("" if row.get(k) is None else row.get(k)) for k in fields})


def load_inputs():
    scenario_dir, sensor_dir = ROOT / "data" / "scenario", ROOT / "data" / "sensor"
    buildings = read_csv(scenario_dir / "buildings.csv")
    predictions = {r["building_id"]: r["predicted_damage"]
                   for r in read_csv(sensor_dir / "image_predictions.csv")}
    statuses = sensor_statuses(buildings, read_csv(sensor_dir / "sensor_data.csv"))
    return (buildings, read_csv(scenario_dir / "roads.csv"), read_csv(scenario_dir / "teams.csv"),
            read_csv(scenario_dir / "events.csv"), predictions, statuses)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--horizon", type=float, default=HORIZON_MIN)
    parser.add_argument("--service-min", type=float, default=SERVICE_MIN)
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "simulation")
    args = parser.parse_args()
    for flag, value in (("--horizon", args.horizon), ("--service-min", args.service_min)):
        try:
            _positive_finite(flag, value)
        except ValueError as err:
            parser.error(str(err))
    buildings, roads, teams, events, predictions, statuses = load_inputs()
    (args.out / "runs").mkdir(parents=True, exist_ok=True)
    summary = []
    for name, policy in experiment_plan():
        scenario = prepare_scenario(name, buildings, teams, events, predictions)
        result = run_simulation(policy, buildings, roads, scenario, statuses,
                                horizon_min=args.horizon, service_min=args.service_min)
        stem = f"{name}__{policy}"
        write_csv(args.out / "runs" / f"{stem}_missions.csv", result["missions"], MISSION_FIELDS)
        write_csv(args.out / "runs" / f"{stem}_events.csv", result["log"], LOG_FIELDS)
        summary.append(dict(scenario=name, policy=policy, teams=len(result["team_ids"]),
                            horizon_min=args.horizon, service_min=args.service_min,
                            prediction_source=scenario["prediction_source"], **result["kpis"]))
        k = result["kpis"]
        print(f"{name:20s} {policy:13s} varan {k['arrived']:2d}/{k['missions']:2d}  "
              f"tamamlanan {k['completed']:2d}  yanit {k['average_response_min']}  "
              f"yuksek oncelik {k['high_priority_response_min']}  kullanim %{k['team_utilization_percent']}")
    write_csv(args.out / "kpi_summary.csv", summary)
    print(f"\n{len(summary)} kosu tamamlandi -> {args.out}")


if __name__ == "__main__":
    main()
