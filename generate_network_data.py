
import csv
import os
import numpy as np

from network_model import simulate_network, CITIES, M


n = len(CITIES)

S0 = np.full(n, 10000.0)
I0 = np.zeros(n)
R0 = np.zeros(n)

# Initial outbreak in Rabat

I0[0] = 10
S0[0] -= 10

beta = 0.00004
gamma = 0.2

days = 30

t, S, I, R = simulate_network(
    S0, I0, R0,
    beta, gamma,
    M, days
)

os.makedirs("data", exist_ok=True)

# Generate historical epidemic data

with open(
    "data/network_epidemic.csv",
    "w",
    newline=""
) as file:

    writer = csv.writer(file)

    writer.writerow(["day", "city", "S", "I", "R"])

    for k, day in enumerate(t):

        for i, city in enumerate(CITIES):

            writer.writerow([
                int(day),
                city,
                S[k, i],
                I[k, i],
                R[k, i]
            ])

# Generate mobility data

with open(
    "data/mobility.csv",
    "w",
    newline=""
) as file:

    writer = csv.writer(file)

    writer.writerow(["source", "target", "weight"])

    for i in range(n):

        for j in range(i + 1, n):

            if M[i, j] > 0:

                writer.writerow([
                    CITIES[i],
                    CITIES[j],
                    M[i, j]
                ])

print("Network dataset generated successfully.")
print("Mobility dataset generated successfully.")
print("Number of cities:", n)
print("Number of observations:", len(t) * n)
