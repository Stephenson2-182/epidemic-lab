
import numpy as np
import matplotlib.pyplot as plt

from network_model import simulate_network, CITIES, M


S0 = np.array([9990, 10000, 10000, 10000, 10000])

I0 = np.array([10, 0, 0, 0, 0])

R0 = np.zeros(5)

beta = 0.00004
gamma = 0.2

days = 100

t, S, I, R = simulate_network(
    S0, I0, R0,
    beta, gamma,
    M, days
)


# Population conservation test

total = np.sum(S + I + R, axis=1)

assert np.allclose(total, total[0])

print("Initial population:", total[0])
print("Final population:", total[-1])
print("Population conservation: OK")


# City indicators

for i, city in enumerate(CITIES):

    peak = np.max(I[:, i])

    peak_day = t[np.argmax(I[:, i])]

    print(
        f"{city}: "
        f"Peak = {peak:.2f}, "
        f"Day = {peak_day:.0f}"
    )


# Visualization

plt.figure(figsize=(12, 7))

for i, city in enumerate(CITIES):

    plt.plot(
        t,
        I[:, i],
        linewidth=2.5,
        label=city
    )

plt.xlabel("Time (days)")
plt.ylabel("Infected individuals")

plt.title("Spatial epidemic propagation")

plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
plt.show()
