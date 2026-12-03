import numpy as np
from scipy.integrate import odeint

from model import controlled_sir_model


def _validate_edges(edges, days):
    """Validate and return integer-aligned interval edges in [0, days]."""
    edges = np.asarray(edges, dtype=float)
    if edges.ndim != 1 or len(edges) < 2:
        raise ValueError("edges must be a 1-D array with at least two values")
    if edges[0] != 0:
        raise ValueError("edges must start at 0")
    if edges[-1] != float(days):
        raise ValueError("edges must end at the simulation duration")
    if np.any(np.diff(edges) <= 0):
        raise ValueError("edges must be strictly increasing")
    if not np.allclose(edges, np.round(edges)):
        raise ValueError("edges must be integer-aligned (whole days)")
    return edges


def make_interval_edges(days, interval):
    """Build integer-aligned interval edges [0, interval, 2*interval, ..., days]."""
    days = int(days)
    interval = int(interval)
    if days < 1:
        raise ValueError("days must be >= 1")
    if interval < 1:
        raise ValueError("interval must be >= 1")
    if interval > days:
        interval = days
    edges = list(range(0, days, interval))
    if edges[-1] != days:
        edges.append(days)
    return np.array(edges, dtype=float)


def simulate_piecewise(S0, I0, R0, beta, gamma, days, u, edges=None):
    """Integrate the controlled SIR model with a piecewise-constant intervention.

    The intervention u[i] is applied on [edges[i], edges[i+1]). Each interval
    is integrated with odeint at rtol=atol=1e-9, re-starting from the end state
    of the previous interval, so the trajectory is continuous and consistent
    with the optimizer's internal simulator.

    Parameters
    ----------
    u : array-like, one value per interval (len(edges) - 1), or scalar
        (applied on the whole horizon; edges may then be [0, days]).

    Returns
    -------
    t : (days+1,) ndarray of day grid points
    S, I, R : (days+1,) ndarrays of compartment trajectories
    """
    days = int(days)
    if days < 1:
        raise ValueError("days must be >= 1")

    if edges is None:
        edges = make_interval_edges(days, days)
    else:
        edges = _validate_edges(edges, days)

    u = np.asarray(u, dtype=float)
    if u.ndim == 0:
        u = np.full(len(edges) - 1, float(u))
    if len(u) != len(edges) - 1:
        raise ValueError(
            "u must have one value per interval (len(edges) - 1 = %d)" % (len(edges) - 1)
        )

    state = np.array([S0, I0, R0], dtype=float)

    t_all = [np.array([0.0])]
    traj_all = [state.copy()]

    for i in range(len(u)):
        t_start, t_end = edges[i], edges[i + 1]
        local_t = np.arange(t_start, t_end + 1, dtype=float)
        ret = odeint(
            controlled_sir_model,
            state,
            local_t,
            args=(beta, gamma, u[i]),
            rtol=1e-9,
            atol=1e-9,
        )
        t_all.append(local_t[1:])
        traj_all.append(ret[1:])
        state = ret[-1]

    t = np.concatenate(t_all)
    traj = np.vstack(traj_all)
    S, I, R = traj.T
    return t, S, I, R


def run_sir_simulation(S0, I0, R0, beta, gamma, days):
    """Uncontrolled SIR simulation (u = 0 everywhere)."""
    t, S, I, R = simulate_piecewise(S0, I0, R0, beta, gamma, days, 0.0)
    return t, S, I, R


def run_controlled_simulation(S0, I0, R0, beta, gamma, days, u, edges=None):
    """Controlled SIR simulation with piecewise-constant intervention u."""
    return simulate_piecewise(S0, I0, R0, beta, gamma, days, u, edges)
