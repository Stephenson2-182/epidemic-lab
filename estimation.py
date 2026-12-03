
import numpy as np
from scipy.integrate import odeint
from scipy.optimize import least_squares


def sir_calibration_model(y, t, beta, gamma):

    S, I, R = y

    dSdt = -beta * S * I
    dIdt = beta * S * I - gamma * I
    dRdt = gamma * I

    return [dSdt, dIdt, dRdt]


def estimate_parameters(days, S, I, R):

    days = np.asarray(days, dtype=float)
    S = np.asarray(S, dtype=float)
    I = np.asarray(I, dtype=float)
    R = np.asarray(R, dtype=float)

    y0 = [S[0], I[0], R[0]]

    N = sum(y0)

    observed = np.column_stack((S, I, R))

    def residuals(params):

        transmission, gamma = params

        beta = transmission / N

        predicted = odeint(
            sir_calibration_model,
            y0,
            days,
            args=(beta, gamma),
            rtol=1e-9,
            atol=1e-9
        )

        return ((predicted - observed) / N).ravel()

    result = least_squares(
        residuals,
        x0=[0.4, 0.2],
        bounds=([0, 1e-8], [np.inf, np.inf]),
        max_nfev=1000,
        ftol=1e-10,
        xtol=1e-10,
        gtol=1e-10
    )

    transmission, gamma = result.x

    beta = transmission / N

    fitted = odeint(
        sir_calibration_model,
        y0,
        days,
        args=(beta, gamma),
        rtol=1e-9,
        atol=1e-9
    )

    rmse = np.sqrt(np.mean((fitted - observed)**2))

    return {
        "beta": beta,
        "gamma": gamma,
        "R0": beta * S[0] / gamma,
        "infectious_duration": 1 / gamma,
        "rmse": rmse,
        "fitted": fitted,
        "success": result.success,
        "message": result.message,
        "evaluations": result.nfev
    }

def predict_future(days, S, I, R, beta, gamma, future_days):

    last_day = days[-1]

    y0 = [S[-1], I[-1], R[-1]]

    t = np.linspace(
        last_day,
        last_day + future_days,
        future_days + 1
    )

    predicted = odeint(
        sir_calibration_model,
        y0,
        t,
        args=(beta, gamma),
        rtol=1e-9,
        atol=1e-9
    )

    S_future, I_future, R_future = predicted.T

    return t, S_future, I_future, R_future
