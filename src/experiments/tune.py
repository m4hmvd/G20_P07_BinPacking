"""GA parameter tuning experiment.

Written by Yousef Mohiey (248679). Run from the repo root:

    python src/experiments/tune.py

It tries a few populations, crossover rates and mutation rates on a fixed
20-item instance, two seeds each, and writes tuning_results.csv.
"""

import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from algorithms.genetic import solve
from experiments.stats import summary

ITEMS = [88, 30, 72, 75, 72, 41, 38, 75, 46, 33,
         85, 84, 65, 54, 93, 38, 70, 81, 97, 67]
CAPACITY = 150
SEEDS = [1, 2]
POPULATIONS = [20, 50]
CROSSOVERS = [0.6, 0.9]
MUTATIONS = [0.1, 0.3]
OUTPUT = os.path.join(os.path.dirname(__file__), "..", "..",
                      "tuning_results.csv")


def main():
    """Try every parameter combination and save one CSV row per setting."""
    rows = []
    # Try every population, crossover and mutation combination.
    for population in POPULATIONS:
        for crossover in CROSSOVERS:
            for mutation in MUTATIONS:
                bins = []
                # Repeat each setting with two seeds.
                for seed in SEEDS:
                    result = solve(ITEMS, CAPACITY, population, 100, 3,
                                   seed=seed, crossover_rate=crossover,
                                   mutation_rate=mutation)
                    bins.append(result.num_bins())
                s = summary(bins)
                rows.append([population, crossover, mutation, s["mean"],
                             s["best"], s["worst"], s["std"]])

    with open(OUTPUT, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["population", "crossover", "mutation", "mean_bins",
                         "best_bins", "worst_bins", "std_bins"])
        writer.writerows(rows)

    best = rows[0]
    for row in rows:
        if row[3] < best[3]:
            best = row
    print("Best:", best)
    print("Saved", os.path.abspath(OUTPUT))


if __name__ == "__main__":
    main()
