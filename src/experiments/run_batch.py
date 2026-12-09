"""Run every algorithm on every test instance and save one CSV row per run.

One row = one (instance, algorithm, seed). The GA and MA use random numbers,
so they run once per seed. Backtracking has no randomness, so it runs once
(seed 0) per instance.

The GA and MA use the tuned settings in results/best_params.json, written by
experiments/tune.py in the format {"GA": {...}, "MA": {...}}. If the file is
missing, the solvers use their default settings.
If algorithms/memetic.py is missing or not finished, the MA is skipped.

How to run (from the src folder):
    uv run python -m experiments.run_batch          the full batch (can take 30+ minutes)
    uv run python -m experiments.run_batch quick    a small batch that takes about a minute

Output:
    results/batch_results.csv     (results/batch_results_quick.csv for the quick batch)
Then draw the charts with:
    uv run python -m experiments.plots
"""

import csv
import json
import sys
from pathlib import Path

from core.bounds import lower_bound
from core.loaders import load_instances, random_instance
from core.metrics import run_solver
from core.validator import is_valid

# Folders at the top of the repository.
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
RESULTS_DIR = ROOT_DIR / "results"
DATA_DIR = ROOT_DIR / "data"
BEST_PARAMS_FILE = RESULTS_DIR / "best_params.json"

# ---- Settings for the full batch (change these to make it bigger or smaller) ----
RANDOM_SIZES = [10, 20, 50, 100, 200, 500]   # number of items in the random instances
RANDOM_PER_SIZE = 3                          # random instances per size
CAPACITY = 150                               # same as the GA tuning and stats
MIN_SIZE = 20                                # item sizes 20 to 100, like Falkenauer's U set
MAX_SIZE = 100
ORLIB_FILES = ["binpack1.txt", "binpack5.txt"]   # u120 (U set) and t60 (T set)
ORLIB_PER_FILE = 5                               # first 5 instances of each file
SEEDS = [0, 1, 2, 3, 4]                          # seeds for the GA and MA
TIME_LIMIT_S = 10                                # seconds per run

# ---- Settings for the quick batch ----
QUICK_SIZES = [10, 20, 50]
QUICK_SEEDS = [0, 1]
QUICK_TIME_LIMIT_S = 2

# Algorithms with no randomness: run them with one seed only.
DETERMINISTIC = ["Backtracking"]

# The columns of the CSV file, in order.
COLUMNS = [
    "instance", "source", "n", "capacity", "algorithm", "seed",
    "bins", "lower_bound", "best_known", "reference", "gap", "gap_pct", "success",
    "valid", "time_s", "peak_mem_mb", "iterations", "status", "proven_optimal",
]


def get_solvers():
    """Return {name: solve function} for every algorithm that exists.

    A missing file (ImportError) or a file without solve() is skipped,
    so the batch still runs while the MA is being written.
    """
    solvers = {}
    for name, module_name in [("Backtracking", "backtracking"), ("GA", "genetic"), ("MA", "memetic")]:
        try:
            module = __import__(f"algorithms.{module_name}", fromlist=["solve"])
        except ImportError:
            print(f"algorithms/{module_name}.py not found, so {name} is skipped.")
            continue
        if hasattr(module, "solve"):
            solvers[name] = module.solve
        else:
            print(f"algorithms/{module_name}.py has no solve() yet, so {name} is skipped.")
    return solvers


def load_best_params(path=BEST_PARAMS_FILE):
    """Read the tuned settings {"GA": {...}, "MA": {...}}. Return {} if the file is missing."""
    path = Path(path)
    if not path.exists():
        print(f"{path.name} not found, so the GA and MA use their default settings.")
        return {}
    with open(path) as file:
        return json.load(file)


def params_for(algorithm, best_params):
    """Return the settings to pass to one algorithm (an empty dict means "use defaults")."""
    return dict(best_params.get(algorithm, {}))


def make_instances(quick=False):
    """Return the list of test instances. Each one gets a .source label for the CSV."""
    instances = []

    # 1. The two small examples from data/examples.
    for path in sorted((DATA_DIR / "examples").glob("*.txt")):
        for instance in load_instances(path):
            instance.source = "example"
            instances.append(instance)

    # 2. Random instances. Seed = 100 * size + k, so they differ from the tuning instances.
    sizes = QUICK_SIZES if quick else RANDOM_SIZES
    per_size = 1 if quick else RANDOM_PER_SIZE
    for n in sizes:
        for k in range(per_size):
            instance = random_instance(n, CAPACITY, 100 * n + k, MIN_SIZE, MAX_SIZE)
            instance.source = "random"
            instances.append(instance)

    # 3. Falkenauer instances from OR-Library (full batch only).
    if not quick:
        for file_name in ORLIB_FILES:
            path = DATA_DIR / "orlib" / file_name
            if not path.exists():
                print(f"{path} not found, skipping it.")
                continue
            for instance in load_instances(path)[:ORLIB_PER_FILE]:
                instance.source = "orlib"
                instances.append(instance)

    return instances


def result_row(instance, algorithm, seed, result):
    """Turn one run into a CSV row (a dictionary with the COLUMNS as keys).

    reference = the best known number of bins if the file gives one, else the lower bound.
    gap       = bins used - reference (0 means we matched it).
    success   = 1 if the run used no more bins than the reference, else 0.
    """
    bound = lower_bound(instance.sizes, instance.capacity)
    best_known = getattr(instance, "best_known", None)   # None for random instances
    reference = best_known if best_known is not None else bound
    bins = result.num_bins()
    gap = bins - reference

    return {
        "instance": instance.name,
        "source": getattr(instance, "source", "unknown"),
        "n": len(instance.sizes),
        "capacity": instance.capacity,
        "algorithm": algorithm,
        "seed": seed,
        "bins": bins,
        "lower_bound": bound,
        "best_known": "" if best_known is None else best_known,
        "reference": reference,
        "gap": gap,
        "gap_pct": round(100 * gap / reference, 3),
        "success": 1 if bins <= reference else 0,
        "valid": 1 if is_valid(instance.sizes, instance.capacity, result.bins) else 0,
        "time_s": round(result.time_s, 5),
        "peak_mem_mb": round(result.peak_mem_mb, 5),
        "iterations": result.iterations,
        "status": result.status,
        "proven_optimal": 1 if result.proven_optimal else 0,
    }


def run_batch(instances, solvers, best_params, seeds, time_limit_s, csv_path):
    """Run every solver on every instance and write the rows to csv_path as we go.

    Rows are written one at a time, so if the batch is stopped half way the
    finished runs are still in the file. Returns the list of rows.
    """
    csv_path = Path(csv_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    broken = []   # algorithms that raised NotImplementedError (e.g. an unfinished MA)

    with open(csv_path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()

        for instance in instances:
            for algorithm, solve in solvers.items():
                if algorithm in broken:
                    continue
                params = params_for(algorithm, best_params)
                algorithm_seeds = seeds[:1] if algorithm in DETERMINISTIC else seeds

                for seed in algorithm_seeds:
                    try:
                        result = run_solver(solve, instance, params, time_limit_s, seed)
                    except NotImplementedError:
                        print(f"{algorithm} is not finished yet, so it is skipped.")
                        broken.append(algorithm)
                        break

                    row = result_row(instance, algorithm, seed, result)
                    writer.writerow(row)
                    file.flush()   # save the row now, not at the end
                    rows.append(row)
                    print(f"{instance.name:>22} n={row['n']:<5} {algorithm:<12} seed={seed} "
                          f"bins={row['bins']} ref={row['reference']} "
                          f"time={row['time_s']:.3f}s mem={row['peak_mem_mb']:.3f}MB")
                    if row["valid"] == 0:
                        print("   WARNING: this packing is NOT valid!")

    return rows


def main():
    """Read the settings, run the batch and save the CSV."""
    quick = "quick" in sys.argv
    if quick:
        seeds, time_limit, csv_name = QUICK_SEEDS, QUICK_TIME_LIMIT_S, "batch_results_quick.csv"
    else:
        seeds, time_limit, csv_name = SEEDS, TIME_LIMIT_S, "batch_results.csv"

    instances = make_instances(quick)
    solvers = get_solvers()
    best_params = load_best_params()
    print(f"{len(instances)} instances, algorithms: {', '.join(solvers)}")

    rows = run_batch(instances, solvers, best_params, seeds, time_limit, RESULTS_DIR / csv_name)
    print(f"Saved {len(rows)} rows to {RESULTS_DIR / csv_name}")


if __name__ == "__main__":
    main()
