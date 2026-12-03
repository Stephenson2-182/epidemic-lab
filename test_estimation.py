
import numpy as np
from scipy.integrate import odeint
from estimation import (
    estimate_parameters,
    sir_calibration_model
)


def test_parameter_recovery():

    true_beta = 0.00004
    true_gamma = 0.2

    y0 = [9990, 10, 0]

    days = np.arange(31, dtype=float)

    data = odeint(
        sir_calibration_model,
        y0,
        days,
        args=(true_beta, true_gamma),
        rtol=1e-10,
        atol=1e-10
    )

    S, I, R = data.T

    result = estimate_parameters(days, S, I, R)

    print("----- PARAMETER ESTIMATION -----")

    print("True beta:", true_beta)
    print("Estimated beta:", result["beta"])

    print("True gamma:", true_gamma)
    print("Estimated gamma:", result["gamma"])

    print("Reproduction number:", result["R0"])
    print("Infectious duration:", result["infectious_duration"])
    print("RMSE:", result["rmse"])
    print("Success:", result["success"])

    assert result["success"]

    assert np.isclose(
        result["beta"], true_beta, rtol=1e-3
    )

    assert np.isclose(
        result["gamma"], true_gamma, rtol=1e-3
    )


if __name__ == "__main__":
    test_parameter_recovery()
