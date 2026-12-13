"""QUAKEWISE yerel SQLite deposu. Her iki arayüz de aynı veriyi okur (tez 3.11)."""
import sqlite3

STATIC = """
CREATE TABLE neighborhoods(neighborhood_id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE buildings(building_id TEXT PRIMARY KEY, neighborhood_id TEXT NOT NULL,
    node_id TEXT NOT NULL, has_sensor INTEGER NOT NULL, building_name TEXT, street TEXT, door_no INTEGER);
CREATE TABLE occupancy(building_id TEXT PRIMARY KEY, units INTEGER, people_per_unit REAL, time_factor REAL);
CREATE TABLE nodes(node_id TEXT PRIMARY KEY, node_type TEXT, neighborhood_id TEXT,
    x_km REAL, y_km REAL, node_name TEXT);
CREATE TABLE roads(edge_id TEXT PRIMARY KEY, from_node TEXT, to_node TEXT, travel_min REAL,
    road_type TEXT, road_name TEXT);
CREATE TABLE teams(team_id TEXT PRIMARY KEY, team_name TEXT, center_id TEXT, node_id TEXT, state TEXT);
CREATE TABLE scenario_events(event_id TEXT PRIMARY KEY, time_min REAL, observed_min REAL,
    event_type TEXT, target_id TEXT);
"""

# Çalışma tabloları: her satır bir koşuya (run_id) aittir; yeni koşu eskisini siler.
RUNTIME = """
CREATE TABLE runs(run_id INTEGER PRIMARY KEY AUTOINCREMENT, scenario TEXT, policy TEXT,
    horizon_min REAL, service_min REAL, prediction_source TEXT, clock_min REAL, finished INTEGER);
CREATE TABLE reports(run_id INTEGER, building_id TEXT, kind TEXT, received_min REAL,
    value TEXT, source_type TEXT, PRIMARY KEY(run_id, building_id, kind));
CREATE TABLE building_status(run_id INTEGER, building_id TEXT, priority INTEGER, review_status TEXT,
    sensor_status TEXT, damage_class INTEGER, mission_state TEXT, team_id TEXT,
    PRIMARY KEY(run_id, building_id));
CREATE TABLE road_status(run_id INTEGER, edge_id TEXT, is_open INTEGER, changed_min REAL,
    PRIMARY KEY(run_id, edge_id));
CREATE TABLE team_state(run_id INTEGER, team_id TEXT, state TEXT, node_id TEXT, building_id TEXT,
    x_km REAL, y_km REAL, PRIMARY KEY(run_id, team_id));
CREATE TABLE assignments(run_id INTEGER, building_id TEXT, team_id TEXT, dispatch_min REAL,
    arrival_min REAL, completion_min REAL, route_edges TEXT, PRIMARY KEY(run_id, building_id));
CREATE TABLE event_log(run_id INTEGER, seq INTEGER, time_min REAL, event_type TEXT, target_id TEXT,
    detail TEXT, PRIMARY KEY(run_id, seq));
"""
RUNTIME_TABLES = ("reports", "building_status", "road_status", "team_state", "assignments", "event_log")


def connect(path=":memory:"):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def create_schema(conn):
    for table in ("neighborhoods", "buildings", "occupancy", "nodes", "roads", "teams",
                  "scenario_events", "runs", *RUNTIME_TABLES):
        conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.executescript(STATIC + RUNTIME)


def load_static(conn, *, neighborhoods, buildings, occupancy, nodes, roads, teams, events):
    conn.executemany("INSERT INTO neighborhoods VALUES (?,?)",
                     [(r["neighborhood_id"], r["neighborhood_name"]) for r in neighborhoods])
    conn.executemany("INSERT INTO buildings VALUES (?,?,?,?,?,?,?)",
                     [(r["building_id"], r["neighborhood"], r["node_id"], int(r["has_sensor"]),
                       r["building_name"], r["street"], int(r["door_no"])) for r in buildings])
    conn.executemany("INSERT INTO occupancy VALUES (?,?,?,?)",
                     [(r["building_id"], int(r["units"]), float(r["people_per_unit"]),
                       float(r["time_factor"])) for r in occupancy])
    conn.executemany("INSERT INTO nodes VALUES (?,?,?,?,?,?)",
                     [(r["node_id"], r["node_type"], r["neighborhood"] or None, float(r["x_km"]),
                       float(r["y_km"]), r["node_name"]) for r in nodes])
    conn.executemany("INSERT INTO roads VALUES (?,?,?,?,?,?)",
                     [(r["edge_id"], r["from_node"], r["to_node"], float(r["travel_min"]),
                       r["road_type"], r["road_name"]) for r in roads])
    conn.executemany("INSERT INTO teams VALUES (?,?,?,?,?)",
                     [(r["team_id"], r["team_name"], r["center_id"], r["node_id"], r["state"])
                      for r in teams])
    conn.executemany("INSERT INTO scenario_events VALUES (?,?,?,?,?)",
                     [(r["event_id"], float(r["time_min"]), float(r["observed_min"]),
                       r["event_type"], r["target_id"]) for r in events])
    conn.commit()
