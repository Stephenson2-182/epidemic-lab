"""CSV/PNG export helpers (offline, stdlib csv + matplotlib only)."""

import csv

import numpy as np


def export_trajectory_csv(path, t, S, I, R):
    """Write one strategy's trajectory: day, S, I, R."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["day", "susceptible", "infected", "recovered"])
        for row in zip(t, S, I, R):
            writer.writerow(["%.6f" % v for v in row])


def export_schedule_csv(path, edges, u):
    """Write the optimized intervention schedule: interval start/end, u."""
    edges = np.asarray(edges, dtype=float)
    u = np.asarray(u, dtype=float)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["interval_start_day", "interval_end_day",
                         "intervention_intensity"])
        for i in range(len(u)):
            writer.writerow(["%d" % edges[i], "%d" % edges[i + 1],
                             "%.6f" % u[i]])


def export_comparison_csv(path, t, infected_by_strategy):
    """Write day-by-day infected counts for all strategies side by side.

    infected_by_strategy: dict name -> I array (all share the same time grid).
    """
    names = list(infected_by_strategy.keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["day"] + names)
        for j, day in enumerate(t):
            row = ["%.6f" % day]
            row += ["%.6f" % infected_by_strategy[n][j] for n in names]
            writer.writerow(row)
