import csv

import numpy as np

from export import export_comparison_csv, export_schedule_csv, export_trajectory_csv


def test_trajectory_csv(tmp_path):
    path = tmp_path / "traj.csv"
    t = np.array([0.0, 1.0, 2.0])
    S = np.array([1000.0, 900.0, 800.0])
    I = np.array([10.0, 20.0, 30.0])
    R = np.array([0.0, 5.0, 10.0])
    export_trajectory_csv(path, t, S, I, R)
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    assert rows[0] == ["day", "susceptible", "infected", "recovered"]
    assert len(rows) == 4
    assert rows[1][0] == "0.000000"


def test_schedule_csv(tmp_path):
    path = tmp_path / "sched.csv"
    edges = np.array([0, 7, 14, 100], dtype=float)
    u = np.array([0.0, 0.5, 0.3])
    export_schedule_csv(path, edges, u)
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    assert rows[0] == ["interval_start_day", "interval_end_day",
                       "intervention_intensity"]
    assert rows[1] == ["0", "7", "0.000000"]
    assert rows[2] == ["7", "14", "0.500000"]


def test_comparison_csv(tmp_path):
    path = tmp_path / "comp.csv"
    t = np.array([0.0, 1.0])
    data = {"uncontrolled": np.array([10.0, 12.0]),
            "constant": np.array([10.0, 11.0])}
    export_comparison_csv(path, t, data)
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    assert rows[0] == ["day", "uncontrolled", "constant"]
    assert rows[1] == ["0.000000", "10.000000", "10.000000"]
    assert len(rows) == 3
