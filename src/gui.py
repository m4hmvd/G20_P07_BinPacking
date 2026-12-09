"""The whole Bin Packing Solver GUI in one file, made with Streamlit.

Group 20, Project 7.

Start it from the repo root with either of these:

    uv run python src/main.py
    uv run streamlit run src/gui.py

Streamlit opens the page in your web browser.

How Streamlit works (the one thing to know):
  Every time you click a button or change a box, Streamlit runs this whole
  file again from the top. Anything that must survive between clicks, like
  the results of the last run, is kept in st.session_state (a dict).

How the file is laid out (top to bottom):
  1. Small helper functions that do not need a page (easy to test).
  2. draw_packing() and draw_convergence(): matplotlib drawings.
  3. Export functions: CSV, JSON and PNG.
  4. The page: one function per part, and main() that puts them together.
"""

import csv
import io
import json
import os
import random
import statistics
import tempfile

import matplotlib.pyplot as plt
import streamlit as st
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from algorithms import backtracking, genetic
from core.instance import Instance
from core.validator import is_valid

# The three algorithms, in the order they are shown everywhere.
ALGORITHMS = ["Backtracking", "Genetic algorithm", "Memetic algorithm"]

# Default numbers shown in the parameter boxes.
DEFAULT_PARAMS = {
    "time_limit": 10.0,
    "seed": 1,
    "population": 20,
    "generations": 100,
    "crossover_rate": 0.9,
    "mutation_rate": 0.3,
    "b": 2,
    "i_max": 3,
}

# tune.py writes the best GA and MA settings here.
BEST_PARAMS_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "results", "best_params.json"
)

COLORS = plt.get_cmap("tab20")  # 20 colours for the item boxes
LINE_COLORS = {"Genetic algorithm": "tab:blue", "Memetic algorithm": "tab:green"}

EXPORT_HEADER = [
    "algorithm",
    "items",
    "capacity",
    "bins",
    "lower_bound",
    "gap",
    "time_seconds",
    "iterations",
    "status",
    "valid",
]


# ---------------------------------------------------------------------------
# 1. Helper functions (no page needed)
# ---------------------------------------------------------------------------


def parse_whole_number(text, what):
    """Turn text into a positive whole number, or raise ValueError.

    what -- a name for the value used in the error message, e.g. "Capacity"
    """
    text = str(text).strip()
    if not text.isdigit() or int(text) <= 0:
        raise ValueError(what + " must be a positive whole number.")
    return int(text)


def parse_sizes(text):
    """Turn "4, 3 5,4" into [4, 3, 5, 4]. Commas and spaces both work."""
    parts = text.replace(",", " ").split()
    if not parts:
        raise ValueError("Enter at least one item size.")
    return [parse_whole_number(part, "Item size '" + part + "'") for part in parts]


def random_sizes(count, capacity, min_size, max_size, seed):
    """Return `count` random item sizes between min_size and max_size.

    The same seed always gives the same items.
    """
    if min_size > max_size:
        raise ValueError("Min size must not be bigger than max size.")
    if max_size > capacity:
        raise ValueError("Max size must not be bigger than the capacity.")
    rng = random.Random(seed)
    return [rng.randint(min_size, max_size) for _ in range(count)]


def read_instance_text(text):
    """Read an instance from the text of a file and return (sizes, capacity).

    Uses Yosef's core.loaders when it is in the repo (BPPLIB and
    OR-Library formats). Otherwise reads the simple BPPLIB format:
    line 1 = number of items, line 2 = capacity, then one size per line.
    """
    try:
        from core.loaders import load_instance
    except ImportError:
        load_instance = None
    if load_instance is not None:
        # The loader reads from a path, so save the text to a temporary file.
        with tempfile.NamedTemporaryFile(
            "w", suffix=".txt", delete=False, encoding="utf-8"
        ) as file:
            file.write(text)
        try:
            instance = load_instance(file.name)
        finally:
            os.remove(file.name)
        return list(instance.sizes), instance.capacity

    numbers = text.split()
    if len(numbers) < 3:
        raise ValueError("The file is too short to be an instance.")
    count = parse_whole_number(numbers[0], "Number of items")
    capacity = parse_whole_number(numbers[1], "Capacity")
    sizes = [parse_whole_number(n, "Item size") for n in numbers[2 : 2 + count]]
    if len(sizes) != count:
        raise ValueError(
            "The file says " + str(count) + " items but has " + str(len(sizes)) + "."
        )
    return sizes, capacity


def load_best_params(path=BEST_PARAMS_FILE):
    """Return the tuned settings from best_params.json, or {} if missing."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def get_memetic_solve():
    """Return memetic.solve if the MA file has a solve() function, otherwise None."""
    try:
        from algorithms import memetic
    except ImportError:
        return None
    return getattr(memetic, "solve", None)


def solver_params(params):
    """Turn the page's settings into the params dict every solver reads.

    The page calls the generation limit "generations"; the solvers call it
    "max_generations".
    """
    return {
        "population": int(params["population"]),
        "crossover_rate": float(params["crossover_rate"]),
        "mutation_rate": float(params["mutation_rate"]),
        "max_generations": int(params["generations"]),
        "b": int(params["b"]),
        "i_max": int(params["i_max"]),
    }


def run_algorithm(name, sizes, capacity, params, on_progress=None):
    """Run one algorithm and return its Result (None if the MA is missing).

    name        -- one of ALGORITHMS
    params      -- dict of numbers: time_limit, seed, population,
                   generations, crossover_rate, mutation_rate, b, i_max
    on_progress -- function called with a dict after each GA/MA generation

    Every solver is called the same way:
        solve(instance, params, time_limit_s, seed=None, on_progress=None)
    """
    instance = Instance(sizes, capacity)
    settings = solver_params(params)
    time_limit = float(params["time_limit"])
    seed = int(params["seed"])

    if name == "Backtracking":
        solve = backtracking.solve
        on_progress = None  # backtracking reports nodes, not generations
    elif name == "Genetic algorithm":
        solve = genetic.solve
    else:
        solve = get_memetic_solve()
        if solve is None:
            return None
    return solve(instance, settings, time_limit, seed=seed, on_progress=on_progress)


def history_values(history):
    """Return the best bin count of each generation from Result.history.

    The GA stores (time, bins, fitness) tuples; a plain list of numbers
    also works.
    """
    values = []
    for entry in history:
        if isinstance(entry, (tuple, list)):
            values.append(entry[1])
        else:
            values.append(entry)
    return values


def summary(values):
    """Return mean, median, best, worst and standard deviation of numbers."""
    return {
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "best": min(values),
        "worst": max(values),
        "std": statistics.pstdev(values),
    }


def repeat_runs(name, sizes, capacity, params, runs=10):
    """Run an algorithm `runs` times with seeds 1..runs.

    Returns two lists: bin counts and times in seconds.
    """
    bins, times = [], []
    for seed in range(1, runs + 1):
        run_params = dict(params)
        run_params["seed"] = seed
        result = run_algorithm(name, sizes, capacity, run_params)
        bins.append(result.num_bins())
        times.append(result.time_s)
    return bins, times


def stats_row(name, bins, times):
    """Return one row (a dict) for the statistics table."""
    b = summary(bins)
    t = summary(times)
    return {
        "algorithm": name,
        "runs": len(bins),
        "mean bins": round(b["mean"], 2),
        "median bins": b["median"],
        "best bins": b["best"],
        "worst bins": b["worst"],
        "std bins": round(b["std"], 2),
        "mean time (s)": round(t["mean"], 3),
    }


# ---------------------------------------------------------------------------
# 2. Drawings
# ---------------------------------------------------------------------------


def draw_packing(figure, sizes, capacity, bins, title=None):
    """Draw every bin of one packing on a matplotlib Figure.

    figure   -- the Figure to draw on (it is cleared first)
    sizes    -- list of item sizes
    capacity -- how much one bin can hold
    bins     -- list of bins; each bin is a list of item positions
    title    -- optional title shown above the drawing
    """
    figure.clear()
    ax = figure.add_subplot(111)
    for x, items in enumerate(bins):
        bottom = 0
        for item in items:
            size = sizes[item]
            # One coloured box per item, stacked from the bottom of the bin.
            ax.add_patch(
                Rectangle(
                    (x + 0.05, bottom),
                    0.9,
                    size,
                    facecolor=COLORS(item % 20),
                    edgecolor="white",
                    linewidth=0.6,
                )
            )
            # Write the size inside the box if there is room.
            if len(bins) <= 20 and size >= capacity / 18:
                ax.text(
                    x + 0.5,
                    bottom + size / 2,
                    str(size),
                    ha="center",
                    va="center",
                    fontsize=7,
                )
            bottom += size
    ax.set_xlim(0, max(len(bins), 1))
    ax.set_ylim(0, capacity)
    ax.set_ylabel("Size")
    if len(bins) <= 20:
        ax.set_xticks(range(len(bins) + 1))
        ax.set_xlabel("Bin")
    else:
        ax.set_xticks([])
    if title:
        ax.set_title(title, fontsize=9)
    figure.tight_layout()


def packing_figure(sizes, capacity, bins, title=None):
    """Make a new Figure with one packing drawn on it."""
    figure = Figure(figsize=(4, 4), dpi=100)
    draw_packing(figure, sizes, capacity, bins, title)
    return figure


def draw_convergence(figure, histories):
    """Draw best bins per generation for the GA and MA on one Figure.

    histories -- dict of algorithm name -> Result.history
    """
    figure.clear()
    ax = figure.add_subplot(111)
    drawn = False
    for name in ["Genetic algorithm", "Memetic algorithm"]:
        values = history_values(histories.get(name, []))
        if values:
            ax.plot(
                range(len(values)),
                values,
                label=name,
                color=LINE_COLORS[name],
                marker="o" if len(values) < 40 else None,
            )
            drawn = True
    if drawn:
        ax.set_xlabel("Generation")
        ax.set_ylabel("Best number of bins")
        ax.legend()
    else:
        ax.text(
            0.5,
            0.5,
            "Run the GA or MA to see the convergence",
            ha="center",
            va="center",
            transform=ax.transAxes,
        )
        ax.set_axis_off()
    figure.tight_layout()


# ---------------------------------------------------------------------------
# 3. Export
# ---------------------------------------------------------------------------


def make_rows(results, sizes, capacity):
    """Return one row (a list) per result for the CSV and JSON files.

    results -- list of (algorithm name, Result) pairs
    """
    rows = []
    for name, result in results:
        rows.append(
            [
                name,
                " ".join(str(s) for s in sizes),
                capacity,
                result.num_bins(),
                result.lower_bound,
                result.num_bins() - result.lower_bound,
                round(result.time_s, 4),
                result.iterations,
                result.status,
                "yes" if is_valid(sizes, capacity, result.bins) else "no",
            ]
        )
    return rows


def make_csv(results, sizes, capacity):
    """Return the results table as CSV text."""
    text = io.StringIO()
    writer = csv.writer(text)
    writer.writerow(EXPORT_HEADER)
    writer.writerows(make_rows(results, sizes, capacity))
    return text.getvalue()


def make_json(results, sizes, capacity):
    """Return the instance, the results table and every packing as JSON text."""
    data = {"items": list(sizes), "capacity": capacity, "results": []}
    for row, (name, result) in zip(make_rows(results, sizes, capacity), results):
        entry = dict(zip(EXPORT_HEADER, row))
        del entry["items"]  # already saved once at the top
        entry["packing"] = result.bins
        data["results"].append(entry)
    return json.dumps(data, indent=2)


def figure_png(figure):
    """Return a matplotlib Figure as PNG bytes (for a download button)."""
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=200, bbox_inches="tight")
    return buffer.getvalue()


# ---------------------------------------------------------------------------
# 4. The page
# ---------------------------------------------------------------------------


def input_section():
    """Show the three ways to give a problem. Returns (sizes, capacity) or None."""
    st.sidebar.header("1. Instance")
    how = st.sidebar.radio("Input", ["Manual", "Random", "File"], horizontal=True)
    try:
        if how == "Manual":
            sizes = parse_sizes(
                st.sidebar.text_input("Item sizes", "4, 3, 5, 4, 1, 2, 4")
            )
            capacity = st.sidebar.number_input("Capacity", min_value=1, value=8)
        elif how == "Random":
            count = st.sidebar.number_input("Number of items", min_value=1, value=20)
            capacity = st.sidebar.number_input("Capacity", min_value=1, value=100)
            min_size = st.sidebar.number_input("Min size", min_value=1, value=10)
            max_size = st.sidebar.number_input("Max size", min_value=1, value=60)
            seed = st.sidebar.number_input("Random seed", min_value=0, value=1)
            sizes = random_sizes(count, capacity, min_size, max_size, seed)
        else:
            upload = st.sidebar.file_uploader("Instance file (.txt)")
            if upload is None:
                st.sidebar.info("Choose a file (BPPLIB format).")
                return None
            sizes, capacity = read_instance_text(upload.getvalue().decode("utf-8"))
        Instance(sizes, capacity)  # checks every item fits in a bin
    except ValueError as error:
        st.sidebar.error(str(error))
        return None
    st.sidebar.caption(
        f"{len(sizes)} items, capacity {capacity}, total size {sum(sizes)}"
    )
    return sizes, int(capacity)


def algorithm_section():
    """Show one tick box per algorithm. Returns the ticked names."""
    st.sidebar.header("2. Algorithms")
    ma_ready = get_memetic_solve() is not None
    chosen = []
    for name in ALGORITHMS:
        disabled = name == "Memetic algorithm" and not ma_ready
        if st.sidebar.checkbox(name, value=not disabled, disabled=disabled):
            chosen.append(name)
    if not ma_ready:
        st.sidebar.caption("The MA is not written yet, so it is skipped.")
    return chosen


def params_section():
    """Show the parameter boxes, using tuned values when they exist."""
    st.sidebar.header("3. Parameters")
    defaults = dict(DEFAULT_PARAMS)
    tuned = load_best_params()
    ma = tuned.get("MA") or tuned.get("GA") or {}
    for key in ["population", "crossover_rate", "mutation_rate", "b", "i_max"]:
        if key in ma:
            defaults[key] = type(DEFAULT_PARAMS[key])(ma[key])
    sb = st.sidebar
    return {
        "time_limit": sb.number_input(
            "Time limit (s)", 0.1, 600.0, defaults["time_limit"]
        ),
        "seed": sb.number_input("Seed", 0, 10**6, defaults["seed"]),
        "population": sb.number_input("Population", 2, 1000, defaults["population"]),
        "generations": sb.number_input(
            "Generations", 1, 100000, defaults["generations"]
        ),
        "crossover_rate": sb.slider(
            "Crossover rate", 0.0, 1.0, defaults["crossover_rate"]
        ),
        "mutation_rate": sb.slider(
            "Mutation rate", 0.0, 1.0, defaults["mutation_rate"]
        ),
        "b": sb.number_input("MA b (local search size)", 1, 100, defaults["b"]),
        "i_max": sb.number_input("MA i_max", 1, 100, defaults["i_max"]),
    }


def run_all(names, sizes, capacity, params):
    """Run each chosen algorithm with a live progress bar and live drawing.

    Saves the results in st.session_state so they stay after the next click.
    """
    results = {}
    progress = st.progress(0.0, text="Starting...")
    live_picture = st.empty()  # a spot on the page we redraw while running
    figure = Figure(figsize=(6, 3), dpi=100)
    for name in names:
        progress.progress(0.0, text="Running " + name + "...")

        def on_progress(info, name=name):
            """Move the bar and draw the best packing so far (every 5 generations)."""
            generation = info.get("generation", 0)
            progress.progress(
                min(generation / params["generations"], 1.0),
                text=f"{name}: generation {generation}, "
                f"best {info.get('best_bins')} bins",
            )
            if "bins" in info and generation % 5 == 1:
                draw_packing(figure, sizes, capacity, info["bins"], name + " (running)")
                live_picture.pyplot(figure)

        result = run_algorithm(name, sizes, capacity, params, on_progress)
        if result is None:
            st.warning(name + " is not available yet, skipped.")
        else:
            results[name] = result
    progress.progress(1.0, text="Finished.")
    live_picture.empty()
    st.session_state["results"] = results
    st.session_state["instance"] = (sizes, capacity)


def results_section():
    """Show the last results: diagrams, table, convergence and downloads."""
    results = st.session_state.get("results")
    if not results:
        st.info("Choose an instance and click 'Run and compare'.")
        return
    sizes, capacity = st.session_state["instance"]
    pairs = [(name, results[name]) for name in ALGORITHMS if name in results]
    figures = {
        name: packing_figure(
            sizes, capacity, result.bins, f"{name}: {result.num_bins()} bins"
        )
        for name, result in pairs
    }
    convergence = Figure(figsize=(7, 3.5), dpi=100)
    draw_convergence(convergence, {name: r.history for name, r in pairs})

    tab_bins, tab_table, tab_conv = st.tabs(
        ["Bin diagrams", "Comparison table", "Convergence"]
    )
    with tab_bins:
        columns = st.columns(len(pairs))
        for column, (name, _) in zip(columns, pairs):
            column.pyplot(figures[name])
    with tab_table:
        rows = make_rows(pairs, sizes, capacity)
        table = [
            {
                "algorithm": r[0],
                "bins": r[3],
                "lower bound": r[4],
                "gap": r[5],
                "time (s)": r[6],
                "iterations": r[7],
                "status": r[8],
                "valid": r[9],
            }
            for r in rows
        ]
        st.dataframe(table, hide_index=True)
        st.caption(
            "Gap = bins - lower bound. Valid means every item is "
            "packed once and no bin is over capacity."
        )
    with tab_conv:
        st.pyplot(convergence)

    st.subheader("Export")
    col1, col2 = st.columns(2)
    col1.download_button(
        "Download CSV",
        make_csv(pairs, sizes, capacity),
        "bin_packing_results.csv",
        "text/csv",
    )
    col2.download_button(
        "Download JSON",
        make_json(pairs, sizes, capacity),
        "bin_packing_results.json",
        "application/json",
    )
    figures["convergence"] = convergence
    png_columns = st.columns(len(figures))
    for column, (name, figure) in zip(png_columns, figures.items()):
        column.download_button(
            "PNG: " + name,
            figure_png(figure),
            name.replace(" ", "_") + ".png",
            "image/png",
        )


def stats_section(instance, params):
    """Run the GA and MA ten times each and show a statistics table."""
    st.subheader("10-run statistics (GA / MA)")
    if st.button("Run 10 times each", disabled=instance is None):
        sizes, capacity = instance
        rows = []
        with st.spinner("Running... this can take a while."):
            for name in ["Genetic algorithm", "Memetic algorithm"]:
                if name == "Memetic algorithm" and get_memetic_solve() is None:
                    continue
                bins, times = repeat_runs(name, sizes, capacity, params)
                rows.append(stats_row(name, bins, times))
        st.session_state["stats"] = rows
    if st.session_state.get("stats"):
        st.dataframe(st.session_state["stats"], hide_index=True)


def main():
    """Build the whole page. Streamlit calls this on every click."""
    st.set_page_config(page_title="Bin Packing Solver - Group 20", layout="wide")
    st.title("Bin Packing Solver")
    st.caption("Group 20 - Backtracking, Genetic algorithm and Memetic algorithm")

    instance = input_section()
    names = algorithm_section()
    params = params_section()

    if st.button(
        "Run and compare", type="primary", disabled=instance is None or not names
    ):
        run_all(names, instance[0], instance[1], params)
    results_section()
    st.divider()
    stats_section(instance, params)


# Streamlit runs this file as "__main__". Tests can import it without
# drawing anything.
if __name__ == "__main__":
    main()
