import numpy as np


def calculate_R0(beta, gamma, S0):
    """Basic reproduction number for unnormalized transmission:
    R0 = beta * S0 / gamma (S0 in individuals, beta in 1/(person*day))."""
    if gamma <= 0:
        raise ValueError("gamma must be greater than zero")
    return beta * S0 / gamma


def calculate_peak(t, I):
    """Return (peak infections, day of peak)."""
    index = int(np.argmax(I))
    return I[index], t[index]


def new_infections(S):
    """New infections over the horizon: S_initial - S_final."""
    return S[0] - S[-1]


def cumulative_infections(S, I0):
    """Cumulative infections: I0 + S_initial - S_final."""
    return I0 + S[0] - S[-1]


def calculate_final_size(S):
    """Final epidemic size (individuals ever infected): S_initial - S_final."""
    return S[0] - S[-1]


def attack_rate(S, S0, I0, R0):
    """Attack rate: (S0 - S_final) / N_initial.

    The denominator is the initial total population N0 = S0 + I0 + R0.
    """
    N0 = S0 + I0 + R0
    if N0 <= 0:
        raise ValueError("initial population must be greater than zero")
    return (S[0] - S[-1]) / N0


def infectious_person_days(t, I):
    """Infectious person-days: integral of I over time."""
    return float(np.trapezoid(I, t))


def intervention_effort(u, widths):
    """Intervention effort: sum(u_i * width_i) (budget consumption)."""
    u = np.asarray(u, dtype=float)
    widths = np.asarray(widths, dtype=float)
    return float(np.dot(u, widths))


def objective_value(I, t, u, widths, intervention_cost, N, days):
    """Objective function value (same formula as the optimizer, unnormalized)."""
    epidemic_cost = np.trapezoid(I, t)
    control_cost = intervention_cost * np.sum(np.asarray(u, dtype=float) ** 2 * widths)
    return epidemic_cost + control_cost


def infections_prevented(S_baseline, S_strategy, I0_baseline, I0_strategy):
    """Infections prevented relative to the uncontrolled baseline:
    (baseline new infections) - (strategy new infections)."""
    return (I0_baseline + S_baseline[0] - S_baseline[-1]) - (
        I0_strategy + S_strategy[0] - S_strategy[-1]
    )


def constant_intervention_u(budget, days, u_max):
    """Budget-matched constant intervention intensity:
    u = min(budget / days, u_max), applied every day."""
    if days <= 0:
        raise ValueError("days must be greater than zero")
    return min(budget / days, u_max)


def compute_indicators(t, S, I, R, S0, I0, R0, beta, gamma, u, widths,
                       intervention_cost, baseline_new_infections=None):
    """Full indicator set for one strategy. If baseline_new_infections is
    given (the uncontrolled scenario), infections prevented is computed."""
    N0 = S0 + I0 + R0
    peak, peak_day = calculate_peak(t, I)
    indicators = {
        "R0": calculate_R0(beta, gamma, S0),
        "new_infections": new_infections(S),
        "cumulative_infections": cumulative_infections(S, I0),
        "attack_rate": attack_rate(S, S0, I0, R0),
        "peak_infections": float(peak),
        "peak_day": float(peak_day),
        "infectious_person_days": infectious_person_days(t, I),
        "intervention_effort": intervention_effort(u, widths),
        "objective": objective_value(I, t, u, widths, intervention_cost, N0, len(t) - 1),
    }
    if baseline_new_infections is not None:
        indicators["infections_prevented"] = (
            baseline_new_infections - indicators["new_infections"]
        )
    return indicators



