"""Draw the experiment charts from the CSV made by experiments/run_batch.py.

Every chart puts all the algorithms on the same axes, so they are easy to
compare. Each point is the average over all runs with that number of items.
All charts are saved at 300 DPI (good enough for the report).

How to run (from the src folder):
    uv run python -m experiments.plots                 uses results/batch_results.csv
    uv run python -m experiments.plots quick           uses results/batch_results_quick.csv

Output (in the results folder):
    time_vs_n.png       running time against the number of items
    memory_vs_n.png     peak memory against the number of items
    gap_vs_n.png        gap to the lower bound / best known, in %
    success_vs_n.png    % of runs that reached the lower bound / best known
    scalability.png     the four charts above in one figure (log scale for n)
"""

import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")   # draw to files only, no window
import matplotlib.pyplot as plt

RESULTS_DIR = Path(__file__).resolve().parent.parent.parent / "results"
DPI = 300

# Same colour and marker for each algorithm in every chart.
STYLES = {
    "Backtracking": {"color": "#1f77b4", "marker": "o"},
    "GA": {"color": "#ff7f0e", "marker": "s"},
    "MA": {"color": "#2ca02c", "marker": "^"},
}
OTHER_STYLE = {"color": "#7f7f7f", "marker": "x"}   # for any other algorithm name

# Which columns of the CSV hold numbers (the rest stay as text).
NUMBER_COLUMNS = ["n", "seed", "bins", "lower_bound", "reference", "gap", "gap_pct",
                  "success", "valid", "time_s", "peak_mem_mb", "iterations"]

# (column, y-axis label, chart title, file name, use a log scale for y?)
CHARTS = [
    ("time_s", "Time (s)", "Running time vs number of items", "time_vs_n.png", True),
    ("peak_mem_mb", "Peak memory (MB)", "Peak memory vs number of items", "memory_vs_n.png", False),
    ("gap_pct", "Gap to lower bound / best known (%)", "Solution gap vs number of items",
     "gap_vs_n.png", False),
    ("success_pct", "Runs reaching lower bound / best known (%)", "Success rate vs number of items",
     "success_vs_n.png", False),
]


def read_rows(path):
    """Read the batch CSV and return a list of rows with numbers turned into floats."""
    with open(path, newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        for column in NUMBER_COLUMNS:
            if column in row and row[column] != "":
                row[column] = float(row[column])
        # success is 0 or 1, so success * 100 averaged over runs is the success rate in %.
        row["success_pct"] = row["success"] * 100
    return rows


def algorithms_in(rows):
    """Return the algorithm names in the rows, in a fixed order (Backtracking, GA, MA, others)."""
    found = []
    for row in rows:
        if row["algorithm"] not in found:
            found.append(row["algorithm"])
    known_order = [name for name in STYLES if name in found]
    others = sorted(name for name in found if name not in STYLES)
    return known_order + others


def mean_by_n(rows, algorithm, column):
    """Return (list of n, list of averages of column) for one algorithm, sorted by n."""
    groups = {}   # n -> list of values
    for row in rows:
        if row["algorithm"] == algorithm:
            n = int(row["n"])
            if n not in groups:
                groups[n] = []
            groups[n].append(row[column])

    sizes = sorted(groups)
    means = [sum(groups[n]) / len(groups[n]) for n in sizes]
    return sizes, means


def draw_chart(axes, rows, column, ylabel, title, log_y):
    """Draw one line per algorithm on the given matplotlib axes."""
    for algorithm in algorithms_in(rows):
        sizes, means = mean_by_n(rows, algorithm, column)
        style = STYLES.get(algorithm, OTHER_STYLE)
        axes.plot(sizes, means, label=algorithm, color=style["color"], marker=style["marker"])
    axes.set_xlabel("Number of items (n)")
    axes.set_ylabel(ylabel)
    axes.set_title(title)
    if log_y:
        axes.set_yscale("log")
    axes.grid(alpha=0.3)
    axes.legend()


def save_single_charts(rows, out_dir):
    """Save one PNG per chart in CHARTS. Returns the list of saved paths."""
    saved = []
    for column, ylabel, title, file_name, log_y in CHARTS:
        figure, axes = plt.subplots(figsize=(7, 4.5))
        draw_chart(axes, rows, column, ylabel, title, log_y)
        figure.tight_layout()
        path = Path(out_dir) / file_name
        figure.savefig(path, dpi=DPI)
        plt.close(figure)
        saved.append(path)
    return saved


def save_scalability_chart(rows, out_dir):
    """Save all four charts in one 2 x 2 figure that shares the same n axis (log scale)."""
    figure, grid = plt.subplots(2, 2, figsize=(12, 8), sharex=True)
    panels = [grid[0][0], grid[0][1], grid[1][0], grid[1][1]]
    all_sizes = sorted(set(int(row["n"]) for row in rows))
    for panel, (column, ylabel, title, file_name, log_y) in zip(panels, CHARTS):
        draw_chart(panel, rows, column, ylabel, title, log_y)
        panel.set_xscale("log")
        # Label the x axis with the real sizes (10, 50, ...) instead of 10^1 style numbers.
        panel.set_xticks(all_sizes)
        panel.set_xticklabels([str(n) for n in all_sizes])
        panel.minorticks_off()
    figure.suptitle("Scalability of Backtracking, GA and MA")
    figure.tight_layout()
    path = Path(out_dir) / "scalability.png"
    figure.savefig(path, dpi=DPI)
    plt.close(figure)
    return path


def make_all_plots(csv_path, out_dir):
    """Read csv_path and save every chart into out_dir. Returns the list of saved paths."""
    rows = read_rows(csv_path)
    if len(rows) == 0:
        raise ValueError(f"{csv_path} has no rows. Run experiments/run_batch.py first.")
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    saved = save_single_charts(rows, out_dir)
    saved.append(save_scalability_chart(rows, out_dir))
    return saved


def main():
    """Draw the charts for the full batch (or the quick batch if "quick" is given)."""
    csv_name = "batch_results_quick.csv" if "quick" in sys.argv else "batch_results.csv"
    csv_path = RESULTS_DIR / csv_name
    if not csv_path.exists():
        print(f"{csv_path} not found. Run experiments/run_batch.py first.")
        return
    for path in make_all_plots(csv_path, RESULTS_DIR):
        print("Saved", path)


if __name__ == "__main__":
    main()
