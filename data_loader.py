
import csv
import numpy as np


def load_dataset(filepath):

    days = []
    S = []
    I = []
    R = []

    with open(filepath, "r", encoding="utf-8-sig") as file:

        reader = csv.DictReader(file)

        required = {"day", "S", "I", "R"}

        if not required.issubset(reader.fieldnames or []):
            raise ValueError(
                "CSV must contain day, S, I and R columns."
            )

        for row in reader:

            days.append(float(row["day"]))
            S.append(float(row["S"]))
            I.append(float(row["I"]))
            R.append(float(row["R"]))

    days = np.array(days)
    S = np.array(S)
    I = np.array(I)
    R = np.array(R)

    if len(days) < 3:
        raise ValueError("At least 3 observations are required.")

    if not np.all(np.isfinite([days, S, I, R])):
        raise ValueError("Dataset contains invalid numerical values.")

    if np.any(np.diff(days) <= 0):
        raise ValueError("Days must be strictly increasing.")

    if np.any(S < 0) or np.any(I < 0) or np.any(R < 0):
        raise ValueError("Population values cannot be negative.")

    N = S + I + R

    if N[0] <= 0:
        raise ValueError("Population must be positive.")

    if not np.allclose(N, N[0], rtol=1e-6, atol=1e-3):
        raise ValueError("Total population must remain constant.")

    if not np.any(I > 0):
        raise ValueError("No infections found in the dataset.")

    return days, S, I, R
