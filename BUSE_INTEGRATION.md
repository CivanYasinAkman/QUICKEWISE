# Buse — Sensor analysis, inspection priority and dispatch

Run from the repository root (Python 3.9+; no additional packages):

```bash
python src/sensor/sensor_priority.py --predictions data/sensor/image_predictions.csv
```

The generated table is `data/sensor/building_priorities.csv`. The input CSV
contains `building_id` and `predicted_damage` (0 = no visible damage,
1 = minor, 2 = moderate, 3 = severe or collapse).
The five fictional predictions in `data/sensor/example_image_predictions.csv`
can be used for a demo.

Absent predictions remain unknown. The batch table assumes all sensor reports
have arrived. The application applies event timing to determine which reports
are available at each decision instant.

## Sensor and priority

For each 10-second, 50 Hz window calculate vector acceleration RMS and peak
magnitude. Compare post-event features to per-building reference-window mean
and sample standard deviation; use absolute standardized deviation >= 3 with
a denominator floor of 0.01 m/s². At least two usable reference windows and one
usable post-event window are required. Windows with >10% unpaired/missing
samples are unusable. Non-numeric, non-finite, off-grid or duplicate samples
produce INVALID. A building without sensor data has UNKNOWN status.

Priority is 3 for severe image evidence or sensor anomaly, 2 for moderate/minor
image evidence or invalid sensor data, 1 for an image with no visible damage,
and 0 if no actionable evidence exists. In particular an anomaly with low/no
visible damage is marked CONFLICTING_EVIDENCE. Sensor UNKNOWN is kept explicit.
These numerical priorities are prototype inspection rules; they are not
structural safety ratings. The threshold and missing-data criterion are initial
experimental choices. Synthetic labels are for evaluation only.

## Application integration

```python
from src.sensor.sensor_priority import read_csv, sensor_statuses, build_priority
from src.sensor.team_dispatch import recommend_assignments

buildings = read_csv("data/scenario/buildings.csv")
roads = read_csv("data/scenario/roads.csv")
statuses = sensor_statuses(buildings, read_csv("data/sensor/sensor_data.csv"))
predictions = {r["building_id"]: r["predicted_damage"] for r in
               read_csv("data/sensor/image_predictions.csv")}

# At each simulation decision instant, after applying every event at that minute:
priorities = build_priority(
    buildings, statuses, predictions,
    sensor_received=sensor_report_ids, photo_received=photo_report_ids,
)
decisions = recommend_assignments(
    priorities, buildings, current_teams, roads,
    open_edge_ids=current_open_edge_ids,
    eligible_building_ids=sensor_report_ids | photo_report_ids,
    assigned_building_ids=already_assigned_ids,
)
```

The application supplies the indicated live sets and current teams, using the
scenario CSV schema. Persist ASSIGNED recommendations and update team states
before making a subsequent call. A team is selected once per call; all teams
are assumed equally capable. Equal priority is ordered by building ID, equal
travel time by team ID. Roads are bidirectional and route cost is travel_min.
Results include building_id, team_id, route_nodes, route_edges, travel_min and
status (ASSIGNED, WAITING_NO_ROUTE, WAITING_NO_TEAM). Priority zero waits for
actionable evidence. The dispatcher recommends new assignments only; Yasin's
simulator handles mission progress and replanning.

Software verification used the existing 30-building synthetic scenario and
sensor data. All 20 labeled post-event sensor cases matched the injected
scenario types (8 normal, 6 anomalies, 3 missing, 3 invalid); ten sensorless
buildings were UNKNOWN. With all roads open, the sample assigned five distinct
teams. With no open roads or no available teams, waiting was returned. No
unreleased report may contribute to the live priority calculation. These checks
are software scenario checks, not a held-out physical validation.
