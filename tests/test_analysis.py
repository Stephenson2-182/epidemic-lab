import numpy as np
import pytest

from analysis import (
    attack_rate,
    calculate_peak,
    calculate_R0,
    constant_intervention_u,
    cumulative_infections,
    infectious_person_days,
    infections_prevented,
    intervention_effort,
    new_infections,
    objective_value,
)
from simulation import run_sir_simulation, simulate_piecewise

S0, I0, R0 = 9990, 10, 0
BETA, GAMMA, DAYS = 0.00004, 0.2, 100
BUDGET, U_MAX = 30, 0.8


def test_calculate_R0_reference():
    # R0 = beta * S0 / gamma = 0.00004 * 9990 / 0.2 = 1.998
    assert calculate_R0(BETA, GAMMA, S0) == pytest.approx(1.998)


def test_calculate_R0_rejects_zero_gamma():
    with pytest.raises(ValueError):
        calculate_R0(BETA, 0.0, S0)


def test_constant_intervention_reference():
    assert constant_intervention_u(BUDGET, DAYS, U_MAX) == pytest.approx(0.3)


def test_constant_intervention_capped():
    # budget/days = 0.9 > u_max = 0.8 -> capped
    assert constant_intervention_u(90, DAYS, U_MAX) == pytest.approx(0.8)


def test_peak_metrics():
    t = np.linspace(0, 10, 11)
    I = np.array([0, 1, 3, 7, 4, 2, 1, 0, 0, 0, 0], dtype=float)
    peak, day = calculate_peak(t, I)
    assert peak == 7
    assert day == 3


def test_new_and_cumulative_infections():
    S = np.array([1000.0, 900.0])
    assert new_infections(S) == 100.0
    assert cumulative_infections(S, 10.0) == 110.0


def test_attack_rate_denominator():
    # denominator = initial total population (S0 + I0 + R0)
    S = np.array([1000.0, 500.0])
    S0_, I0_, R0_ = 1000.0, 10.0, 40.0  # N0 = 1050, new infections = 500
    assert attack_rate(S, S0_, I0_, R0_) == pytest.approx(500.0 / 1050.0)


def test_attack_rate_zero_population():
    with pytest.raises(ValueError):
        attack_rate(np.array([0.0, 0.0]), 0, 0, 0)


def test_infectious_person_days():
    t = np.array([0.0, 1.0, 2.0])
    I = np.array([10.0, 10.0, 10.0])
    assert infectious_person_days(t, I) == pytest.approx(20.0)


def test_intervention_effort():
    u = np.array([0.5, 0.25])
    widths = np.array([7.0, 7.0])
    assert intervention_effort(u, widths) == pytest.approx(5.25)


def test_infections_prevented_positive_under_intervention():
    t0, Sb, Ib, Rb = run_sir_simulation(S0, I0, R0, BETA, GAMMA, DAYS)
    u = constant_intervention_u(BUDGET, DAYS, U_MAX)
    t1, Sc, Ic, Rc = simulate_piecewise(S0, I0, R0, BETA, GAMMA, DAYS, u)
    prevented = infections_prevented(Sb, Sc, I0, I0)
    assert prevented > 0


def test_objective_value_constant_strategy_reference():
    u_val = constant_intervention_u(BUDGET, DAYS, U_MAX)
    t, S, I, R = simulate_piecewise(S0, I0, R0, BETA, GAMMA, DAYS, u_val)
    # u is scalar 0.3 applied for 100 days (one interval of width 100)
    u_arr = np.array([u_val])
    widths = np.array([float(DAYS)])
    obj = objective_value(I, t, u_arr, widths, 100, 10000, DAYS)
    # constant objective from the reference check: ~23836.9
    assert obj == pytest.approx(23836.92, rel=0.01)


def test_indicator_reference_values():
    t, S, I, R = run_sir_simulation(S0, I0, R0, BETA, GAMMA, DAYS)
    new_inf = new_infections(S)
    cum = cumulative_infections(S, I0)
    # cum = I0 + new_inf (I0 were already infectious at t=0)
    assert cum == pytest.approx(new_inf + I0, rel=1e-9)
    assert new_inf > 5000  # R0≈2: strong epidemic, most susceptibles infected
    # attack rate denominator is N0 = S0+I0+R0 = S0+I0 (R0=0 in reference)
    assert attack_rate(S, S0, I0, R0) == pytest.approx(new_inf / (S0 + I0 + R0), rel=1e-9)
