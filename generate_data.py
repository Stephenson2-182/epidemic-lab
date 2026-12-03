
import csv
import os
import numpy as np
from scipy.integrate import odeint
from estimation import sir_calibration_model


beta = 0.00004
gamma = 0.2

y0 = [9990, 10, 0]

days = np.arange(31)

data = odeint(
    sir_calibration_model,
    y0,
    days,
    args=(beta, gamma)
)

os.makedirs("data", exist_ok=True)

with open("data/epidemic.csv", "w", newline="") as file:

    writer = csv.writer(file)

    writer.writerow(["day", "S", "I", "R"])

    for day, values in zip(days, data):

        writer.writerow([day, *values])

print("Dataset generated successfully.")
