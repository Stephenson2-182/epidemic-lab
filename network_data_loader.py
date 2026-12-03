
import csv
import numpy as np


def load_network_dataset(epidemic_path, mobility_path):

    records = {}

    with open(epidemic_path, encoding="utf-8-sig") as file:

        reader = csv.DictReader(file)

        required = {"day", "city", "S", "I", "R"}

        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Invalid epidemic CSV columns.")

        for row in reader:

            day = float(row["day"])
            city = row["city"].strip()

            values = [
                float(row["S"]),
                float(row["I"]),
                float(row["R"])
            ]

            if not city or not np.isfinite(day):
                raise ValueError("Invalid city or day.")

            if not np.all(np.isfinite(values)):
                raise ValueError("Invalid population values.")

            if min(values) < 0:
                raise ValueError("Negative population values.")

            key = (day, city)

            if key in records:
                raise ValueError(f"Duplicate observation: {key}")

            records[key] = values

    cities = list(dict.fromkeys(
        city for day, city in records
    ))

    days = np.array(sorted({
        day for day, city in records
    }))

    n = len(cities)

    if n < 2 or len(days) < 3:
        raise ValueError(
            "At least two cities and three days are required."
        )

    S = np.zeros((len(days), n))
    I = np.zeros((len(days), n))
    R = np.zeros((len(days), n))

    for k, day in enumerate(days):

        for i, city in enumerate(cities):

            if (day, city) not in records:
                raise ValueError(
                    f"Missing observation: {city}, day {day}"
                )

            S[k, i], I[k, i], R[k, i] = records[day, city]

    population = S + I + R

    total = population.sum(axis=1)

    if np.any(population <= 0):
        raise ValueError("City populations must be positive.")

    if not np.allclose(total, total[0], rtol=1e-6):
        raise ValueError("Total population is not conserved.")

    # Construct the adjacency matrix

    M = np.zeros((n, n))

    city_index = {
        city: i for i, city in enumerate(cities)
    }

    edges = set()

    with open(mobility_path, encoding="utf-8-sig") as file:

        reader = csv.DictReader(file)

        required = {"source", "target", "weight"}

        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Invalid mobility CSV columns.")

        for row in reader:

            source = row["source"].strip()
            target = row["target"].strip()

            weight = float(row["weight"])

            if source not in city_index or target not in city_index:
                raise ValueError("Unknown city in mobility CSV.")

            if not np.isfinite(weight) or weight < 0:
                raise ValueError("Invalid mobility weight.")

            i = city_index[source]
            j = city_index[target]

            if i == j:
                raise ValueError("Self-connections are not allowed.")

            edge = tuple(sorted((i, j)))

            if edge in edges:
                raise ValueError("Duplicate mobility connection.")

            edges.add(edge)

            M[i, j] = weight
            M[j, i] = weight

    return days, cities, S, I, R, M
