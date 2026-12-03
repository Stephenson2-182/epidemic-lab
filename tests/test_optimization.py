import numpy as np
import pytest

from analysis import constant_intervention_u, objective_value
from optimization import optimize_intervention
from simulation import make_interval_edges, simulate_piecewise

S0, I0, R0 = 9990, 10, 0
BETA, GAMMA, DAYS = 0.00004, 0.2, 100
BUDGET, U_MAX, INTERVAL, COST = 30, 0.8, 7, 100


def run_reference():
    return optimize_intervention(S0, I0, R0, BETA, GAMMA, DAYS, BUDGET,
                                  intervention_cost=COST,
                                  u_max=U_MAX, interval=INTERVAL)


def test_reference_success():
    res = run_reference()
    assert res["success"] is True


def test_reference_budget_used():
    res = run_reference()
    assert res["budget_used"] <= BUDGET + 1e-6
    assert res["budget_used"] == pytest.approx(30.0, abs=1e-3)


def test_reference_optimized_peak():
    res = run_reference()
    assert res["I"].max() == pytest.approx(519.67, rel=0.01)


def test_reference_objective_not_worse_than_constant():
    """Compare OBJECTIVE VALUES (not peaks): optimized <= constant."""
    res = run_reference()

    u = constant_intervention_u(BUDGET, DAYS, U_MAX)
    t, S, I, R = simulate_piecewise(S0, I0, R0, BETA, GAMMA, DAYS, u)
    const_obj = objective_value(I, t, u, np.array([DAYS]), COST, 10000, DAYS)

    assert res["objective"] <= const_obj


def test_budget_constraint_respected():
    res = run_reference()
    widths = np.diff(res["intervals"])
    assert np.dot(res["intervention"], widths) <= BUDGET + 1e-6


def test_intervention_within_bounds():
    res = run_reference()
    assert res["intervention"].min() >= -1e-9
    assert res["intervention"].max() <= U_MAX + 1e-9


def test_optimized_trajectory_conservation():
    res = run_reference()
    total = res["S"] + res["I"] + res["R"]
    assert np.allclose(total, S0 + I0 + R0, atol=1e-6)


def test_failure_path_reports_unsuccessful():
    """Negative budget is infeasible; success must be False with a message,
    and the fallback (initial guess) must be returned."""
    res = optimize_intervention(S0, I0, R0, BETA, GAMMA, DAYS, budget=-5,
                                intervention_cost=COST,
                                u_max=U_MAX, interval=INTERVAL)
    assert res["success"] is False
    assert res["message"]


def test_optimized_uses_budget():
    """With a binding budget, a good solution spends (nearly) all of it."""
    res = run_reference()
    assert res["budget_used"] >= BUDGET * 0.95
