"""Measure how running time and memory grow with problem size (report section 5.3).

Run it from the repo folder with:   uv run python src/experiments/complexity.py

It writes:
  results/complexity_backtracking.csv   one row per backtracking run
  results/complexity_no_pruning.csv     backtracking with pruning switched off
  results/complexity_ga_ma.csv          one row per GA / MA run
  results/complexity_backtracking.png   nodes and time against n (log scale)
  results/complexity_ga_ma.png          time per generation against n
"""

import csv
import random
import sys
import time
import tracemalloc
from pathlib import Path

# Let "python src/experiments/complexity.py" find the core and algorithms folders.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib

matplotlib.use("Agg")  # draw to files, no window needed
import matplotlib.pyplot as plt

from algorithms import backtracking
from core.instance import Instance

RESULTS = Path("results")
CAPACITY = 150
BT_SIZES = [10, 15, 20, 25, 30, 35, 40]  # backtracking with pruning
NO_PRUNING_SIZES = [
    6,
    7,
    8,
    9,
    10,
    11,
    12,
]  # backtracking without pruning (grows very fast)
GA_MA_SIZES = [20, 40, 80, 160, 320]  # GA and MA can go much bigger
INSTANCES_PER_SIZE = 10
BT_TIME_LIMIT = 10  # seconds per backtracking run
GA_MA_TIME_LIMIT = 30  # seconds per GA / MA run


def random_instance(n, seed):
    """Make a random instance: n items with sizes from 20 to 100, capacity 150."""
    rng = random.Random(seed)
    sizes = [rng.randint(20, 100) for _ in range(n)]
    return Instance(sizes, CAPACITY, f"random_n{n}_s{seed}")


def peak_memory_mb(solve, instance, params, time_limit):
    """Run solve once with tracemalloc on and return the peak memory in MB."""
    tracemalloc.start()
    solve(instance, params, time_limit, 1)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return peak / 1_000_000


def bell_number(n):
    """Return the Bell number B(n): how many ways n items can be split into groups."""
    row = [1]
    for _ in range(n):
        new_row = [row[-1]]
        for value in row:
            new_row.append(new_row[-1] + value)
        row = new_row
    return row[0]


def run_no_pruning():
    """Run backtracking with pruning switched off, to see the raw growth of the search."""
    rows = []
    for n in NO_PRUNING_SIZES:
        for seed in range(5):
            rng = random.Random(seed)
            sizes = [
                rng.randint(10, 40) for _ in range(n)
            ]  # small items, so most splits fit
            result = backtracking.solve(Instance(sizes, 100), {"pruning": False}, 60)
            rows.append(
                {
                    "algorithm": "No pruning",
                    "n": n,
                    "seed": seed,
                    "nodes": result.iterations,
                    "time_ms": round(result.time_s * 1000, 3),
                }
            )
            print(f"BT no pruning n={n:2d} seed={seed} nodes={result.iterations}")
    return rows


def run_backtracking():
    """Run backtracking on every size and return a list of result rows."""
    rows = []
    for n in BT_SIZES:
        for seed in range(INSTANCES_PER_SIZE):
            instance = random_instance(n, seed)
            result = backtracking.solve(instance, {}, BT_TIME_LIMIT)
            memory = peak_memory_mb(backtracking.solve, instance, {}, BT_TIME_LIMIT)
            rows.append(
                {
                    "algorithm": "Backtracking",
                    "n": n,
                    "seed": seed,
                    "bins": result.num_bins(),
                    "lower_bound": result.lower_bound,
                    "status": result.status,
                    "nodes": result.iterations,
                    "time_ms": round(result.time_s * 1000, 3),
                    "peak_mem_mb": round(memory, 4),
                }
            )
            print(
                f"BT  n={n:3d} seed={seed} bins={result.num_bins()} "
                f"nodes={result.iterations} time={result.time_s:.3f}s {result.status}"
            )
    return rows


def get_solvers():
    """Return the GA and MA solve functions that exist so far."""
    solvers = {}
    for name, module_name in [("GA", "genetic"), ("MA", "memetic")]:
        try:
            module = __import__(f"algorithms.{module_name}", fromlist=["solve"])
        except ImportError:
            continue
        if hasattr(module, "solve"):
            solvers[name] = module.solve
    return solvers


def run_ga_ma():
    """Run GA and MA for a fixed number of generations and return result rows."""
    rows = []
    params = {"max_generations": 30}
    for name, solve in get_solvers().items():
        for n in GA_MA_SIZES:
            for seed in range(INSTANCES_PER_SIZE):
                instance = random_instance(n, seed)
                try:
                    result = solve(instance, params, GA_MA_TIME_LIMIT, seed)
                except NotImplementedError:
                    print(f"{name} is not written yet, skipping it.")
                    break
                if result.iterations == 0:
                    continue  # solved before the first generation: no time per generation
                memory = peak_memory_mb(solve, instance, params, GA_MA_TIME_LIMIT)
                rows.append(
                    {
                        "algorithm": name,
                        "n": n,
                        "seed": seed,
                        "bins": result.num_bins(),
                        "generations": result.iterations,
                        "time_ms": round(result.time_s * 1000, 3),
                        "ms_per_generation": round(
                            result.time_s * 1000 / result.iterations, 3
                        ),
                        "peak_mem_mb": round(memory, 4),
                    }
                )
                print(
                    f"{name}  n={n:3d} seed={seed} gens={result.iterations} "
                    f"ms/gen={result.time_s * 1000 / result.iterations:.2f}"
                )
    return rows


def save_csv(rows, path):
    """Write a list of dictionaries to a CSV file."""
    if not rows:
        return
    with open(path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def mean_by_n(rows, column, algorithm):
    """Return (sizes, mean of column) for one algorithm, one point per size."""
    sizes = sorted({row["n"] for row in rows if row["algorithm"] == algorithm})
    means = []
    for n in sizes:
        values = [
            row[column]
            for row in rows
            if row["algorithm"] == algorithm and row["n"] == n
        ]
        means.append(sum(values) / len(values))
    return sizes, means


def plot_backtracking(rows, no_pruning_rows):
    """Left: search size without pruning next to B(n). Right: with pruning, median and worst."""
    figure, (left, right) = plt.subplots(1, 2, figsize=(10, 4))

    sizes, nodes = mean_by_n(no_pruning_rows, "nodes", "No pruning")
    left.plot(sizes, nodes, "o-", label="measured nodes (mean of 5)")
    left.plot(sizes, [bell_number(n) for n in sizes], "s--", label="Bell number B(n)")
    left.set_yscale("log")
    left.set_xlabel("Number of items n")
    left.set_ylabel("Nodes explored (log scale)")
    left.set_title("Backtracking without pruning")
    left.legend()

    sizes = sorted({row["n"] for row in rows})
    medians = []
    worst = []
    for n in sizes:
        values = sorted(row["nodes"] for row in rows if row["n"] == n)
        medians.append(values[len(values) // 2])
        worst.append(values[-1])
    right.plot(sizes, medians, "o-", label="median")
    right.plot(sizes, worst, "^-", color="tab:red", label="worst instance")
    right.set_yscale("log")
    right.set_xlabel("Number of items n")
    right.set_ylabel("Nodes explored (log scale)")
    right.set_title(f"Backtracking with pruning ({INSTANCES_PER_SIZE} instances per n)")
    right.legend()

    figure.tight_layout()
    figure.savefig(RESULTS / "complexity_backtracking.png", dpi=300)


def plot_ga_ma(rows):
    """Plot time per generation against n for GA and MA on the same axes."""
    if not rows:
        return
    figure, ax = plt.subplots(figsize=(6, 4))
    for name in ["GA", "MA"]:
        sizes, values = mean_by_n(rows, "ms_per_generation", name)
        if sizes:
            ax.plot(sizes, values, "o-", label=name)
    ax.set_xlabel("Number of items n")
    ax.set_ylabel("Mean time per generation (ms)")
    ax.set_title("GA and MA: cost of one generation")
    ax.legend()
    figure.tight_layout()
    figure.savefig(RESULTS / "complexity_ga_ma.png", dpi=300)


def main():
    """Run all measurements, save the CSV files and draw the plots."""
    RESULTS.mkdir(exist_ok=True)
    bt_rows = run_backtracking()
    save_csv(bt_rows, RESULTS / "complexity_backtracking.csv")
    no_pruning_rows = run_no_pruning()
    save_csv(no_pruning_rows, RESULTS / "complexity_no_pruning.csv")
    plot_backtracking(bt_rows, no_pruning_rows)

    ga_ma_rows = run_ga_ma()
    save_csv(ga_ma_rows, RESULTS / "complexity_ga_ma.csv")
    plot_ga_ma(ga_ma_rows)
    print("Done. See the results folder.")


if __name__ == "__main__":
    main()
