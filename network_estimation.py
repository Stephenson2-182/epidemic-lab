
import numpy as np

from scipy.integrate import odeint
from scipy.optimize import least_squares

from network_model import network_sir


def estimate_network_parameters(days, S, I, R, M):

    n = S.shape[1]

    if I[0].sum() <= 0 or S[0].sum() <= 0:
        raise ValueError(
            "Initial susceptible and infected populations "
            "must be positive."
        )

    y0 = np.concatenate([
        S[0],
        I[0],
        R[0]
    ])

    observed = np.concatenate(
        [S, I, R],
        axis=1
    )

    scale = np.mean(S[0] + I[0] + R[0])

    def residuals(params):

        transmission, gamma = params

        beta = transmission / scale

        predicted = odeint(
            network_sir,
            y0,
            days,
            args=(beta, gamma, M),
            rtol=1e-9,
            atol=1e-9
        )

        return (
            (predicted - observed) / scale
        ).ravel()

    result = least_squares(
        residuals,
        x0=[0.3, 0.15],
        bounds=(
            [0, 1e-8],
            [np.inf, np.inf]
        ),
        max_nfev=1000,
        ftol=1e-10,
        xtol=1e-10,
        gtol=1e-10
    )

    beta = result.x[0] / scale
    gamma = result.x[1]

    fitted = odeint(
        network_sir,
        y0,
        days,
        args=(beta, gamma, M),
        rtol=1e-9,
        atol=1e-9
    )

    rmse = np.sqrt(
        np.mean((fitted - observed)**2)
    )

    return {
        "beta": beta,
        "gamma": gamma,
        "rmse": rmse,
        "infectious_duration": 1 / gamma,
        "success": result.success,
        "message": result.message,
        "fitted_S": fitted[:, :n],
        "fitted_I": fitted[:, n:2*n],
        "fitted_R": fitted[:, 2*n:3*n]
    }


def predict_network_future(
    days, S, I, R, beta, gamma, M, future_days
):

    n = S.shape[1]

    y0 = np.concatenate([
        S[-1],
        I[-1],
        R[-1]
    ])

    t = np.linspace(
        days[-1],
        days[-1] + future_days,
        future_days + 1
    )

    predicted = odeint(
        network_sir,
        y0,
        t,
        args=(beta, gamma, M),
        rtol=1e-9,
        atol=1e-9
    )

    return (
        t,
        predicted[:, :n],
        predicted[:, n:2*n],
        predicted[:, 2*n:3*n]
    )
