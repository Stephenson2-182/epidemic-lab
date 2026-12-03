
import numpy as np
import matplotlib.pyplot as plt

from network_data_loader import load_network_dataset

from network_estimation import (
    estimate_network_parameters,
    predict_network_future
)


days, cities, S, I, R, M = load_network_dataset(
    "data/network_epidemic.csv",
    "data/mobility.csv"
)

print("Cities:", cities)
print("Number of cities:", len(cities))
print("Number of historical days:", len(days))

print("\nMobility matrix:")
print(M)

result = estimate_network_parameters(
    days, S, I, R, M
)

print("\nEstimated beta:", result["beta"])
print("Estimated gamma:", result["gamma"])
print("RMSE:", result["rmse"])
print("Success:", result["success"])

assert result["success"]

assert np.isclose(
    result["beta"], 0.00004, rtol=1e-3
)

assert np.isclose(
    result["gamma"], 0.2, rtol=1e-3
)

t, Sf, If, Rf = predict_network_future(
    days, S, I, R,
    result["beta"],
    result["gamma"],
    M,
    future_days=70
)

assert np.allclose(
    (Sf + If + Rf).sum(axis=1),
    (S[-1] + I[-1] + R[-1]).sum()
)

plt.figure(figsize=(12, 7))

for i, city in enumerate(cities):

    line, = plt.plot(
        days,
        result["fitted_I"][:, i],
        label=city,
        linewidth=2
    )

    color = line.get_color()

    plt.scatter(
        days,
        I[:, i],
        color=color,
        s=12
    )

    plt.plot(
        t,
        If[:, i],
        color=color,
        linestyle="--",
        linewidth=2
    )

plt.axvline(
    days[-1],
    color="black",
    linestyle=":",
    label="Forecast starts"
)

plt.xlabel("Time (days)")
plt.ylabel("Infected individuals")
plt.title("Data-driven spatial epidemic prediction")

plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
plt.show()
