
import numpy as np
from scipy.integrate import odeint


CITIES = [
    "Rabat",
    "Casablanca",
    "Fes",
    "Marrakech",
    "Agadir"
]


M = np.array([
    [0,     0.02,  0.01,  0,     0],
    [0.02,  0,     0.015, 0.01,  0],
    [0.01,  0.015, 0,     0.02,  0],
    [0,     0.01,  0.02,  0,     0.005],
    [0,     0,     0,     0.005, 0]
])


def network_sir(y, t, beta, gamma, M):

    n = len(M)

    S = y[:n]
    I = y[n:2*n]
    R = y[2*n:3*n]

    degree = np.sum(M, axis=1)

    mobility_S = M @ S - degree * S
    mobility_I = M @ I - degree * I
    mobility_R = M @ R - degree * R

    dS = -beta * S * I + mobility_S

    dI = beta * S * I - gamma * I + mobility_I

    dR = gamma * I + mobility_R

    return np.concatenate([dS, dI, dR])


def simulate_network(
    S0, I0, R0, beta, gamma, M, days
):

    n = len(M)

    y0 = np.concatenate([S0, I0, R0])

    t = np.linspace(0, days, days + 1)

    result = odeint(
        network_sir,
        y0,
        t,
        args=(beta, gamma, M),
        rtol=1e-9,
        atol=1e-9
    )

    S = result[:, :n]
    I = result[:, n:2*n]
    R = result[:, 2*n:3*n]

    return t, S, I, R
