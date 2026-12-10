"""Draw the experiment charts from the CSVs made by experiments/run_batch.py.

All algorithms share the same axes; each point is the mean over all runs
with that number of items. Charts are saved at 300 DPI for the report.

Run from the src folder:
    python -m experiments.plots          uses results/batch_results.csv and
                                         batch_results_seeds5-9.csv (if present)
    python -m experiments.plots quick    uses results/batch_results_quick.csv
Output in results/: time_vs_n.png, memory_vs_n.png, gap_vs_n.png,
success_vs_n.png and scalability.png (all four together, log scale for n).
"""

import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")   # draw to files only, no window
import matplotlib.pyplot as plt

RESULTS_DIR = Path(__file__).resolve().parents[2] / "results"
DPI = 300
STYLES = {"Backtracking": ("#1f77b4", "o"), "GA": ("#ff7f0e", "s"), "MA": ("#2ca02c", "^")}

# (column, y label, title, file name, log scale for y?)
CHARTS = [
    ("time_s", "Time (s)", "Running time vs number of items", "time_vs_n.png", True),
    ("peak_mem_mb", "Peak memory (MB)", "Peak memory vs number of items", "memory_vs_n.png", False),
    ("gap_pct", "Gap to lower bound / best known (%)", "Solution gap vs number of items", "gap_vs_n.png", False),
    ("success_pct", "Runs reaching lower bound / best known (%)", "Success rate vs number of items",
     "success_vs_n.png", False),
]


def read_rows(*paths):
    """The batch CSVs as one list of dicts, with the chart columns as numbers.

    Backtracking is deterministic, so only its seed-0 run of each instance is kept.
    """
    rows = []
    for path in paths:
        with open(path, newline="") as file:
            rows += [row for row in csv.DictReader(file)
                     if row["algorithm"] != "Backtracking" or row["seed"] == "0"]
    for row in rows:
        for column in ["n", "time_s", "peak_mem_mb", "gap_pct", "success"]:
            row[column] = float(row[column])
        row["success_pct"] = row["success"] * 100   # mean over runs = success rate in %
    return rows


def draw_chart(axes, rows, column, ylabel, title, log_y):
    """One line per algorithm: the mean of `column` for each n."""
    names = list(dict.fromkeys(row["algorithm"] for row in rows))
    names.sort(key=lambda name: list(STYLES).index(name) if name in STYLES else len(STYLES))
    for name in names:
        groups = {}
        for row in rows:
            if row["algorithm"] == name:
                groups.setdefault(int(row["n"]), []).append(row[column])
        sizes = sorted(groups)
        color, marker = STYLES.get(name, ("#7f7f7f", "x"))
        axes.plot(sizes, [sum(groups[n]) / len(groups[n]) for n in sizes],
                  label=name, color=color, marker=marker)
    axes.set(xlabel="Number of items (n)", ylabel=ylabel, title=title)
    if log_y:
        axes.set_yscale("log")
    axes.grid(alpha=0.3)
    axes.legend()


def make_all_plots(csv_paths, out_dir):
    """Save every chart from the csv_paths into out_dir; return the saved paths."""
    rows = read_rows(*csv_paths)
    if not rows:
        raise ValueError(f"{csv_paths} have no rows. Run experiments/run_batch.py first.")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    saved = []

    for column, ylabel, title, file_name, log_y in CHARTS:
        figure, axes = plt.subplots(figsize=(7, 4.5))
        draw_chart(axes, rows, column, ylabel, title, log_y)
        figure.tight_layout()
        figure.savefig(out_dir / file_name, dpi=DPI)
        plt.close(figure)
        saved.append(out_dir / file_name)

    # All four charts in one 2 x 2 figure, log scale on n, labelled with the real sizes.
    figure, grid = plt.subplots(2, 2, figsize=(12, 8), sharex=True)
    all_sizes = sorted({int(row["n"]) for row in rows})
    for axes, (column, ylabel, title, _, log_y) in zip(grid.flat, CHARTS):
        draw_chart(axes, rows, column, ylabel, title, log_y)
        axes.set_xscale("log")
        axes.set_xticks(all_sizes, [str(n) for n in all_sizes])
        axes.minorticks_off()
    figure.suptitle("Scalability of Backtracking, GA and MA")
    figure.tight_layout()
    figure.savefig(out_dir / "scalability.png", dpi=DPI)
    plt.close(figure)
    saved.append(out_dir / "scalability.png")
    return saved


def main():
    """Draw the charts for the full batch, or the quick one if "quick" is given."""
    if "quick" in sys.argv:
        csv_paths = [RESULTS_DIR / "batch_results_quick.csv"]
    else:
        csv_paths = [RESULTS_DIR / "batch_results.csv"]
        if (RESULTS_DIR / "batch_results_seeds5-9.csv").exists():
            csv_paths.append(RESULTS_DIR / "batch_results_seeds5-9.csv")
    if not csv_paths[0].exists():
        print(f"{csv_paths[0]} not found. Run experiments/run_batch.py first.")
        return
    for path in make_all_plots(csv_paths, RESULTS_DIR):
        print("Saved", path)


if __name__ == "__main__":
    main()
