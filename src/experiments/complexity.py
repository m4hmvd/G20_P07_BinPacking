"""Measure how time, nodes and memory grow with problem size (report section 5.3).

Run from the src folder:   python -m experiments.complexity

Writes to the results folder:
  complexity_backtracking.csv / complexity_no_pruning.csv / complexity_ga_ma.csv
  complexity_backtracking.png   nodes against n, with and without pruning (log scale)
  complexity_ga_ma.png          time per generation against n
"""

import csv
import random
from pathlib import Path

import matplotlib
matplotlib.use("Agg")   # draw to files, no window
import matplotlib.pyplot as plt

from algorithms import backtracking
from core.instance import Instance
from core.loaders import random_instance
from core.metrics import measure
from experiments.run_batch import get_solvers

RESULTS = Path(__file__).resolve().parents[2] / "results"
CAPACITY = 150
BT_SIZES = [10, 15, 20, 25, 30, 35, 40]          # backtracking with pruning
NO_PRUNING_SIZES = [6, 7, 8, 9, 10, 11, 12]      # without pruning (grows very fast)
GA_MA_SIZES = [20, 40, 80, 160, 320]
INSTANCES_PER_SIZE = 10
BT_TIME_LIMIT, GA_MA_TIME_LIMIT = 10, 30         # seconds per run


def make_instance(n, seed):
    """n random sizes from 20 to 100, capacity 150."""
    return random_instance(n, CAPACITY, seed, 20, 100, f"random_n{n}_s{seed}")


def run_and_measure(solve, instance, params, time_limit):
    """Run once for the time, then again with tracemalloc for the peak memory (MB).

    Two runs, because tracemalloc slows the code down and would distort the time.
    """
    result = solve(instance, params, time_limit, 1)
    _, _, peak_mb = measure(solve, [instance, params, time_limit, 1])
    return result, round(peak_mb, 4)


def bell_number(n):
    """B(n): the number of ways to split n items into groups (Bell triangle)."""
    row = [1]
    for _ in range(n):
        new_row = [row[-1]]
        for value in row:
            new_row.append(new_row[-1] + value)
        row = new_row
    return row[0]


def run_no_pruning():
    """Backtracking with pruning off, to show the raw growth of the search."""
    rows = []
    for n in NO_PRUNING_SIZES:
        for seed in range(5):
            rng = random.Random(seed)
            sizes = [rng.randint(10, 40) for _ in range(n)]   # small items, so most splits fit
            result = backtracking.solve(Instance(sizes, 100), {"pruning": False}, 60)
            rows.append({"algorithm": "No pruning", "n": n, "seed": seed,
                         "nodes": result.iterations, "time_ms": round(result.time_s * 1000, 3)})
            print(f"BT no pruning n={n:2d} seed={seed} nodes={result.iterations}")
    return rows


def run_backtracking():
    """Backtracking with pruning on every size."""
    rows = []
    for n in BT_SIZES:
        for seed in range(INSTANCES_PER_SIZE):
            result, memory = run_and_measure(backtracking.solve, make_instance(n, seed), {}, BT_TIME_LIMIT)
            rows.append({"algorithm": "Backtracking", "n": n, "seed": seed,
                         "bins": result.num_bins(), "lower_bound": result.lower_bound,
                         "status": result.status, "nodes": result.iterations,
                         "time_ms": round(result.time_s * 1000, 3), "peak_mem_mb": memory})
            print(f"BT  n={n:3d} seed={seed} bins={result.num_bins()} "
                  f"nodes={result.iterations} time={result.time_s:.3f}s {result.status}")
    return rows


def run_ga_ma():
    """GA and MA for at most 30 generations; records time per generation."""
    rows = []
    params = {"max_generations": 30}
    for name, solve in get_solvers().items():
        if name == "Backtracking":
            continue
        for n in GA_MA_SIZES:
            for seed in range(INSTANCES_PER_SIZE):
                result, memory = run_and_measure(solve, make_instance(n, seed), params, GA_MA_TIME_LIMIT)
                if result.iterations == 0:
                    continue   # solved before the first generation: no time per generation
                per_generation = result.time_s * 1000 / result.iterations
                rows.append({"algorithm": name, "n": n, "seed": seed, "bins": result.num_bins(),
                             "generations": result.iterations,
                             "time_ms": round(result.time_s * 1000, 3),
                             "ms_per_generation": round(per_generation, 3), "peak_mem_mb": memory})
                print(f"{name}  n={n:3d} seed={seed} gens={result.iterations} ms/gen={per_generation:.2f}")
    return rows


def save_csv(rows, file_name):
    """Write a list of dicts to results/file_name."""
    if rows:
        with open(RESULTS / file_name, "w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def values_by_n(rows, column, algorithm=None):
    """{n: [values of column]} for one algorithm (or all rows)."""
    groups = {}
    for row in rows:
        if algorithm is None or row["algorithm"] == algorithm:
            groups.setdefault(row["n"], []).append(row[column])
    return dict(sorted(groups.items()))


def plot_backtracking(rows, no_pruning_rows):
    """Left: nodes without pruning next to B(n). Right: with pruning, median and worst."""
    figure, (left, right) = plt.subplots(1, 2, figsize=(10, 4))

    groups = values_by_n(no_pruning_rows, "nodes")
    left.plot(list(groups), [sum(v) / len(v) for v in groups.values()], "o-", label="measured nodes (mean of 5)")
    left.plot(list(groups), [bell_number(n) for n in groups], "s--", label="Bell number B(n)")
    left.set_title("Backtracking without pruning")

    groups = values_by_n(rows, "nodes")
    right.plot(list(groups), [sorted(v)[len(v) // 2] for v in groups.values()], "o-", label="median")
    right.plot(list(groups), [max(v) for v in groups.values()], "^-", color="tab:red", label="worst instance")
    right.set_title(f"Backtracking with pruning ({INSTANCES_PER_SIZE} instances per n)")

    for axes in (left, right):
        axes.set_yscale("log")
        axes.set_xlabel("Number of items n")
        axes.set_ylabel("Nodes explored (log scale)")
        axes.legend()
    figure.tight_layout()
    figure.savefig(RESULTS / "complexity_backtracking.png", dpi=300)


def plot_ga_ma(rows):
    """Time per generation against n for the GA and MA on the same axes."""
    if not rows:
        return
    figure, axes = plt.subplots(figsize=(6, 4))
    for name in ["GA", "MA"]:
        groups = values_by_n(rows, "ms_per_generation", name)
        if groups:
            axes.plot(list(groups), [sum(v) / len(v) for v in groups.values()], "o-", label=name)
    axes.set_xlabel("Number of items n")
    axes.set_ylabel("Mean time per generation (ms)")
    axes.set_title("GA and MA: cost of one generation")
    axes.legend()
    figure.tight_layout()
    figure.savefig(RESULTS / "complexity_ga_ma.png", dpi=300)


def main():
    """Run every measurement, save the CSVs and draw the plots."""
    RESULTS.mkdir(exist_ok=True)
    bt_rows, no_pruning_rows, ga_ma_rows = run_backtracking(), run_no_pruning(), run_ga_ma()
    save_csv(bt_rows, "complexity_backtracking.csv")
    save_csv(no_pruning_rows, "complexity_no_pruning.csv")
    save_csv(ga_ma_rows, "complexity_ga_ma.csv")
    plot_backtracking(bt_rows, no_pruning_rows)
    plot_ga_ma(ga_ma_rows)
    print("Done. See the results folder.")


if __name__ == "__main__":
    main()
