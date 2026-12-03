import numpy as np
from scipy.optimize import minimize

from simulation import simulate_piecewise, make_interval_edges


def optimize_intervention(S0, I0, R0, beta, gamma, days,
                          budget, intervention_cost=100,
                          u_max=0.8, interval=7):

    edges = make_interval_edges(days, interval)
    widths = np.diff(edges)
    m = len(widths)

    y0 = [S0, I0, R0]
    N = S0 + I0 + R0
    t = np.linspace(0, days, days + 1)

    def simulate(u):
        tt, S, I, R = simulate_piecewise(S0, I0, R0, beta, gamma, days, u, edges)
        return S, I, R

    def objective(u):
        S, I, R = simulate(u)
        epidemic_cost = np.trapezoid(I, t)
        control_cost = intervention_cost * np.sum(u**2 * widths)
        return (epidemic_cost + control_cost) / (N * days)

    def budget_constraint(u):
        return (budget - np.dot(u, widths)) / days

    initial_guess = np.full(m, min(u_max, budget / days))

    result = minimize(
        objective,
        initial_guess,
        method="SLSQP",
        bounds=[(0, u_max)] * m,
        constraints=[
            {
                "type": "ineq",
                "fun": budget_constraint
            }
        ],
        options={
            "maxiter": 500,
            "ftol": 1e-10,
            "eps": 1e-5
        }
    )

    budget_used = np.dot(result.x, widths)

    success = bool(
        result.success
        and budget_used <= budget + 1e-6
    )

    if success:
        u = result.x
    else:
        u = initial_guess

    S, I, R = simulate(u)

    return {
        "success": success,
        "message": result.message,
        "t": t,
        "S": S,
        "I": I,
        "R": R,
        "intervention": u,
        "intervals": edges,
        "objective": objective(u) * N * days,
        "budget_used": np.dot(u, widths)
    }
