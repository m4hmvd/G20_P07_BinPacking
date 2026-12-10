"""Parameter tuning for the GA (and the MA once it exists).

Written by Yousef Mohiey (248679). Run from the src folder:
    python -m experiments.tune

Tries every combination of a few populations, crossover rates and mutation
rates on a fixed 20-item instance with two seeds, then writes
results/tuning_results.csv and the best settings to results/best_params.json
(which the GUI and run_batch.py read).
"""

import csv
import itertools
import json
from pathlib import Path

from algorithms import genetic
from core.instance import Instance
from core.metrics import summary

INSTANCE = Instance([88, 30, 72, 75, 72, 41, 38, 75, 46, 33,
                     85, 84, 65, 54, 93, 38, 70, 81, 97, 67], 150, "tuning_n20")
SEEDS = [1, 2]
GRID = {"population": [20, 50], "crossover_rate": [0.6, 0.9], "mutation_rate": [0.1, 0.3]}
GENERATIONS, TIME_LIMIT_S = 100, 3
RESULTS_DIR = Path(__file__).resolve().parents[2] / "results"


def main():
    """Try every setting, save one CSV row each, and save the best one as JSON."""
    rows = []
    for values in itertools.product(*GRID.values()):
        params = dict(zip(GRID, values), max_generations=GENERATIONS)
        bins = [genetic.solve(INSTANCE, params, TIME_LIMIT_S, seed).num_bins() for seed in SEEDS]
        s = summary(bins)
        rows.append({**params, "mean_bins": s["mean"], "best_bins": s["best"],
                     "worst_bins": s["worst"], "std_bins": s["std"]})

    RESULTS_DIR.mkdir(exist_ok=True)
    with open(RESULTS_DIR / "tuning_results.csv", "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    best = min(rows, key=lambda row: row["mean_bins"])   # first one wins ties
    best_params = {key: best[key] for key in [*GRID, "max_generations"]}
    (RESULTS_DIR / "best_params.json").write_text(json.dumps({"GA": best_params}, indent=2))
    print("Best:", best_params, "mean bins", best["mean_bins"])
    print("Saved", RESULTS_DIR / "tuning_results.csv", "and best_params.json")


if __name__ == "__main__":
    main()
