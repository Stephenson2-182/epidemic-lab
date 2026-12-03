import numpy as np
import pytest
from scipy.integrate import odeint

from model import sir_model
from simulation import (
    make_interval_edges,
    run_controlled_simulation,
    run_sir_simulation,
    simulate_piecewise,
)

S0, I0, R0 = 9990, 10, 0
BETA, GAMMA, DAYS = 0.00004, 0.2, 100


def test_make_interval_edges_regular():
    edges = make_interval_edges(100, 7)
    assert edges[0] == 0
    assert edges[-1] == 100
    assert np.all(np.diff(edges) <= 7)
    assert np.allclose(edges, np.round(edges))


def test_make_interval_edges_handles_remainder():
    edges = make_interval_edges(100, 30)
    assert edges[-1] == 100
    assert edges[-2] == 90


def test_make_interval_edges_rejects_bad_input():
    with pytest.raises(ValueError):
        make_interval_edges(0, 7)
    with pytest.raises(ValueError):
        make_interval_edges(100, 0)


def test_uncontrolled_matches_plain_sir_odeint():
    """u=0 piecewise integration must match a direct odeint of sir_model."""
    t, S, I, R = run_sir_simulation(S0, I0, R0, BETA, GAMMA, DAYS)
    ref = odeint(sir_model, [S0, I0, R0], t, args=(BETA, GAMMA), rtol=1e-9, atol=1e-9)
    assert np.allclose(np.array([S, I, R]), ref.T, atol=1e-4)


def test_population_conservation():
    for u in (0.0, 0.3, 0.8):
        t, S, I, R = simulate_piecewise(S0, I0, R0, BETA, GAMMA, DAYS, u)
        total = S + I + R
        assert np.allclose(total, S0 + I0 + R0, atol=1e-6)


def test_intervention_lowers_peak():
    t0, _, I0t, _ = run_sir_simulation(S0, I0, R0, BETA, GAMMA, DAYS)
    t1, _, I1t, _ = run_controlled_simulation(S0, I0, R0, BETA, GAMMA, DAYS, 0.3)
    assert I1t.max() < I0t.max()


def test_no_seed_infections_no_epidemic():
    t, S, I, R = run_sir_simulation(10000, 0, 0, BETA, GAMMA, DAYS)
    assert I.max() == pytest.approx(0.0)
    assert S[-1] == pytest.approx(10000.0)


def test_non_divisible_days():
    t, S, I, R = simulate_piecewise(S0, I0, R0, BETA, GAMMA, 97,
                                    np.full(14, 0.3),
                                    make_interval_edges(97, 7))
    assert len(t) == 98
    assert t[-1] == 97


def test_mismatched_u_length_rejected():
    with pytest.raises(ValueError):
        simulate_piecewise(S0, I0, R0, BETA, GAMMA, DAYS,
                           np.zeros(10), make_interval_edges(DAYS, 7))


def test_non_integer_edges_rejected():
    with pytest.raises(ValueError):
        simulate_piecewise(S0, I0, R0, BETA, GAMMA, DAYS,
                           np.zeros(14), np.array([0, 7.5, 14, 100.0]))


def test_reference_uncontrolled_peak_regression():
    t, S, I, R = run_sir_simulation(S0, I0, R0, BETA, GAMMA, DAYS)
    assert I.max() == pytest.approx(1538.84, rel=0.01)
    assert t[I.argmax()] == pytest.approx(34)


def test_reference_constant_peak_regression():
    u = 0.3
    t, S, I, R = simulate_piecewise(S0, I0, R0, BETA, GAMMA, DAYS, u)
    assert I.max() == pytest.approx(460.78, rel=0.01)
    assert t[I.argmax()] == pytest.approx(67)
