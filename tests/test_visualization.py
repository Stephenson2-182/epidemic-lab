import matplotlib
matplotlib.use("Agg")
import numpy as np

from simulation import run_sir_simulation, simulate_piecewise
from visualization import (
    plot_full_dynamics,
    plot_intervention_schedule,
    plot_sir_results,
    plot_strategy_comparison,
)

S0, I0, R0 = 9990, 10, 0
BETA, GAMMA, DAYS = 0.00004, 0.2, 100


def _save(fig, tmp_path, name):
    path = tmp_path / name
    fig.savefig(path, dpi=80)
    assert path.stat().st_size > 1000


def test_full_dynamics_renders(tmp_path):
    t, S, I, R = run_sir_simulation(S0, I0, R0, BETA, GAMMA, DAYS)
    fig, ax = plot_full_dynamics(t, S, I, R)
    _save(fig, tmp_path, "dynamics.png")
    assert len(ax.lines) == 3


def test_plot_sir_results_wrapper(tmp_path):
    t, S, I, R = run_sir_simulation(S0, I0, R0, BETA, GAMMA, DAYS)
    fig, ax = plot_sir_results(t, S, I, R)
    _save(fig, tmp_path, "wrapper.png")
    assert len(ax.lines) == 3


def test_strategy_comparison_renders(tmp_path):
    t, S, I, R = run_sir_simulation(S0, I0, R0, BETA, GAMMA, DAYS)
    _, _, Ic, _ = simulate_piecewise(S0, I0, R0, BETA, GAMMA, DAYS, 0.3)
    fig, ax = plot_strategy_comparison(
        t, {"uncontrolled": I, "constant": Ic}
    )
    _save(fig, tmp_path, "comparison.png")
    assert len(ax.lines) == 2


def test_intervention_schedule_renders(tmp_path):
    edges = np.arange(0, 101, 7, dtype=float).tolist()
    if edges[-1] != 100.0:
        edges.append(100.0)
    u = np.full(len(edges) - 1, 0.4)
    fig, ax = plot_intervention_schedule(edges, u)
    _save(fig, tmp_path, "schedule.png")
    # step plot produces one line; fill_between adds a PolyCollection, not a line
    assert len(ax.lines) == 1


def test_no_pyplot_global_state():
    """Ensure our figure factories don't register figures with pyplot."""
    import matplotlib.pyplot as plt
    before = set(plt.get_fignums())
    t, S, I, R = run_sir_simulation(S0, I0, R0, BETA, GAMMA, DAYS)
    fig, _ = plot_full_dynamics(t, S, I, R)
    after = set(plt.get_fignums())
    assert after == before
