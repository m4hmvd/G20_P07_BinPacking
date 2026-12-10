"""Run every algorithm on every test instance and save one CSV row per run.

GA and MA run once per seed; backtracking has no randomness, so it runs once.
GA/MA settings come from results/best_params.json (written by tune.py) if it exists.
To keep the comparison fair, every algorithm gets the same time limit and stops only
at the lower bound or that limit (GA/MA have no generation limit here).

Run from the src folder:
    python -m experiments.run_batch          full batch (can take 30+ minutes)
    python -m experiments.run_batch quick    small batch (about a minute)
Then draw the charts with:  python -m experiments.plots
"""

import csv
import json
import sys
from pathlib import Path

from core.bounds import lower_bound
from core.loaders import load_instances, random_instance
from core.metrics import run_solver
from core.validator import is_valid

ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = ROOT / "results"
DATA_DIR = ROOT / "data"

FULL = {"sizes": [10, 20, 50, 100, 200, 500], "per_size": 3, "seeds": list(range(5)),
        "time_limit": 10, "orlib": ["binpack1.txt", "binpack5.txt", "binpack6.txt"], "csv": "batch_results.csv"}
QUICK = {"sizes": [10, 20, 50], "per_size": 1, "seeds": [0, 1],
         "time_limit": 2, "orlib": ["binpack5.txt"], "csv": "batch_results_quick.csv"}
ORLIB_PER_FILE = 5                              # first 5 instances of each OR-Library file
CAPACITY, MIN_SIZE, MAX_SIZE = 150, 20, 100     # random instances, like Falkenauer's U set

COLUMNS = ["instance", "source", "n", "capacity", "algorithm", "seed", "bins", "lower_bound",
           "best_known", "reference", "gap", "gap_pct", "success", "valid", "time_s",
           "peak_mem_mb", "iterations", "status", "proven_optimal"]


def get_solvers():
    """{name: solve} for each algorithm module that has a solve() function."""
    solvers = {}
    for name, module in [("Backtracking", "backtracking"), ("GA", "genetic"), ("MA", "memetic")]:
        solve = getattr(__import__(f"algorithms.{module}", fromlist=["solve"]), "solve", None)
        if solve is None:
            print(f"algorithms/{module}.py has no solve() yet, so {name} is skipped.")
        else:
            solvers[name] = solve
    return solvers


def load_best_params():
    """The tuned settings {"GA": {...}, "MA": {...}}, or {} if tune.py has not run."""
    path = RESULTS_DIR / "best_params.json"
    return json.loads(path.read_text()) if path.exists() else {}


def make_instances(settings):
    """The examples, the random instances and the OR-Library instances, each with a .source."""
    instances = []
    for path in sorted((DATA_DIR / "examples").glob("*.txt")):
        instances += [(i, "example") for i in load_instances(path)]
    for n in settings["sizes"]:
        for k in range(settings["per_size"]):   # seed 100n + k: different from tuning instances
            instances.append((random_instance(n, CAPACITY, 100 * n + k, MIN_SIZE, MAX_SIZE), "random"))
    for file_name in settings["orlib"]:
        instances += [(i, "orlib") for i in load_instances(DATA_DIR / "orlib" / file_name)[:ORLIB_PER_FILE]]
    return instances


def result_row(instance, source, algorithm, seed, result):
    """One CSV row. reference = best known bins if given, else the lower bound."""
    bound = lower_bound(instance.sizes, instance.capacity)
    reference = instance.best_known if instance.best_known is not None else bound
    bins = result.num_bins()
    return {
        "instance": instance.name, "source": source, "n": len(instance.sizes),
        "capacity": instance.capacity, "algorithm": algorithm, "seed": seed,
        "bins": bins, "lower_bound": bound,
        "best_known": "" if instance.best_known is None else instance.best_known,
        "reference": reference, "gap": bins - reference,
        "gap_pct": round(100 * (bins - reference) / reference, 3),
        "success": int(bins <= reference),
        "valid": int(is_valid(instance.sizes, instance.capacity, result.bins)),
        "time_s": round(result.time_s, 5), "peak_mem_mb": round(result.peak_mem_mb, 5),
        "iterations": result.iterations, "status": result.status,
        "proven_optimal": int(result.proven_optimal),
    }


def run_batch(instances, solvers, best_params, seeds, time_limit_s, csv_path):
    """Run every solver on every instance; each row is saved as soon as it is done."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(csv_path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        for instance, source in instances:
            for algorithm, solve in solvers.items():
                params = {**best_params.get(algorithm, {}), "max_generations": 10**9}  # same time budget for all
                for seed in seeds[:1] if algorithm == "Backtracking" else seeds:
                    result = run_solver(solve, instance, params, time_limit_s, seed)
                    row = result_row(instance, source, algorithm, seed, result)
                    writer.writerow(row)
                    file.flush()
                    rows.append(row)
                    print(f"{instance.name:>22} n={row['n']:<5} {algorithm:<12} seed={seed} "
                          f"bins={row['bins']} ref={row['reference']} time={row['time_s']:.3f}s "
                          f"mem={row['peak_mem_mb']:.3f}MB" + ("" if row["valid"] else "  NOT VALID!"))
    return rows


def main():
    """Run the full batch, or the quick one if "quick" is given."""
    settings = QUICK if "quick" in sys.argv else FULL
    instances = make_instances(settings)
    solvers = get_solvers()
    print(f"{len(instances)} instances, algorithms: {', '.join(solvers)}")
    csv_path = RESULTS_DIR / settings["csv"]
    rows = run_batch(instances, solvers, load_best_params(), settings["seeds"],
                     settings["time_limit"], csv_path)
    print(f"Saved {len(rows)} rows to {csv_path}")


if __name__ == "__main__":
    main()
