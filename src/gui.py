"""Bin Packing Solver GUI (Streamlit). Group 20, Project 7.

Start it from the repository folder:   python src/main.py
(or:  streamlit run src/gui.py)

Streamlit re-runs this whole file on every click, so anything that must survive
between clicks (the last results) is kept in st.session_state.

Layout: helpers -> drawings -> export -> page sections -> main().
"""

import csv
import io
import json
import os

import matplotlib.pyplot as plt
import streamlit as st
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from algorithms import backtracking, genetic
from core.instance import Instance
from core.loaders import parse_text, random_instance
from core.validator import is_valid
from core.metrics import summary

ALGORITHMS = ["Backtracking", "Genetic algorithm", "Memetic algorithm"]
DEFAULT_PARAMS = {"time_limit": 10.0, "seed": 1, "population": 20, "generations": 100,
                  "crossover_rate": 0.9, "mutation_rate": 0.3, "b": 2, "i_max": 3}
BEST_PARAMS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "results", "best_params.json")
COLORS = plt.get_cmap("tab20")   # 20 colours for the item boxes
LINE_COLORS = {"Genetic algorithm": "tab:blue", "Memetic algorithm": "tab:green"}
EXPORT_HEADER = ["algorithm", "items", "capacity", "bins", "lower_bound", "gap",
                 "time_seconds", "iterations", "status", "valid"]


# ---------------------------------------------------------------- 1. Helpers

def parse_sizes(text):
    """Turn "4, 3 5,4" into [4, 3, 5, 4]; commas and spaces both work."""
    parts = text.replace(",", " ").split()
    if not parts:
        raise ValueError("Enter at least one item size.")
    for part in parts:
        if not part.isdigit() or int(part) == 0:
            raise ValueError(f"Item size '{part}' must be a positive whole number.")
    return [int(part) for part in parts]


def load_best_params():
    """Tuned settings from results/best_params.json, or {} if tune.py has not run."""
    if not os.path.exists(BEST_PARAMS_FILE):
        return {}
    with open(BEST_PARAMS_FILE, encoding="utf-8") as file:
        return json.load(file)


def get_memetic_solve():
    """memetic.solve once the MA is written, otherwise None."""
    from algorithms import memetic
    return getattr(memetic, "solve", None)


def run_algorithm(name, sizes, capacity, params, on_progress=None):
    """Run one algorithm with the page's settings; returns a Result (None if the MA is missing)."""
    solve = {"Backtracking": backtracking.solve, "Genetic algorithm": genetic.solve}.get(name)
    solve = solve or get_memetic_solve()
    if solve is None:
        return None
    settings = {"population": int(params["population"]),
                "max_generations": int(params["generations"]),
                "crossover_rate": float(params["crossover_rate"]),
                "mutation_rate": float(params["mutation_rate"]),
                "b": int(params["b"]), "i_max": int(params["i_max"])}
    return solve(Instance(sizes, capacity), settings, float(params["time_limit"]),
                 seed=int(params["seed"]), on_progress=on_progress)


def repeat_runs(name, sizes, capacity, params, runs=10):
    """Run an algorithm with seeds 1..runs; return (bin counts, times in seconds)."""
    results = [run_algorithm(name, sizes, capacity, {**params, "seed": seed})
               for seed in range(1, runs + 1)]
    return [r.num_bins() for r in results], [r.time_s for r in results]


def stats_row(name, bins, times):
    """One row of the 10-run statistics table."""
    b = summary(bins)
    return {"algorithm": name, "runs": len(bins), "mean bins": round(b["mean"], 2),
            "median bins": b["median"], "best bins": b["best"], "worst bins": b["worst"],
            "std bins": round(b["std"], 2), "mean time (s)": round(summary(times)["mean"], 3)}


# ---------------------------------------------------------------- 2. Drawings

def draw_packing(figure, sizes, capacity, bins, title=None):
    """Draw every bin of a packing: one stacked box per item, labelled with its size."""
    figure.clear()
    ax = figure.add_subplot(111)
    few_bins = len(bins) <= 20
    for x, items in enumerate(bins):
        bottom = 0
        for item in items:
            size = sizes[item]
            ax.add_patch(Rectangle((x + 0.05, bottom), 0.9, size, facecolor=COLORS(item % 20),
                                   edgecolor="white", linewidth=0.6))
            if few_bins and size >= capacity / 18:   # label only boxes with room for text
                ax.text(x + 0.5, bottom + size / 2, str(size), ha="center", va="center", fontsize=7)
            bottom += size
    ax.set_xlim(0, max(len(bins), 1))
    ax.set_ylim(0, capacity)
    ax.set_ylabel("Size")
    if few_bins:
        ax.set_xticks(range(len(bins) + 1))
        ax.set_xlabel("Bin")
    else:
        ax.set_xticks([])
    if title:
        ax.set_title(title, fontsize=9)
    figure.tight_layout()


def packing_figure(sizes, capacity, bins, title=None):
    """A new Figure with one packing drawn on it."""
    figure = Figure(figsize=(4, 4), dpi=100)
    draw_packing(figure, sizes, capacity, bins, title)
    return figure


def convergence_figure(histories):
    """Best bins per generation for the GA and MA (history entries are (time, bins, fitness))."""
    figure = Figure(figsize=(7, 3.5), dpi=100)
    ax = figure.add_subplot(111)
    drawn = False
    for name in LINE_COLORS:
        values = [entry[1] for entry in histories.get(name, [])]
        if values:
            ax.plot(values, label=name, color=LINE_COLORS[name], marker="o" if len(values) < 40 else None)
            drawn = True
    if drawn:
        ax.set_xlabel("Generation")
        ax.set_ylabel("Best number of bins")
        ax.legend()
    else:
        ax.text(0.5, 0.5, "Run the GA or MA to see the convergence",
                ha="center", va="center", transform=ax.transAxes)
        ax.set_axis_off()
    figure.tight_layout()
    return figure


# ---------------------------------------------------------------- 3. Export

def make_rows(results, sizes, capacity):
    """One export row (a list, in EXPORT_HEADER order) per (name, Result) pair."""
    return [[name, " ".join(map(str, sizes)), capacity, r.num_bins(), r.lower_bound, r.gap(),
             round(r.time_s, 4), r.iterations, r.status,
             "yes" if is_valid(sizes, capacity, r.bins) else "no"]
            for name, r in results]


def make_csv(results, sizes, capacity):
    """The results table as CSV text."""
    text = io.StringIO()
    writer = csv.writer(text)
    writer.writerow(EXPORT_HEADER)
    writer.writerows(make_rows(results, sizes, capacity))
    return text.getvalue()


def make_json(results, sizes, capacity):
    """The instance, the results table and every packing as JSON text."""
    entries = []
    for row, (_, result) in zip(make_rows(results, sizes, capacity), results):
        entry = dict(zip(EXPORT_HEADER, row))
        del entry["items"]   # saved once at the top
        entry["packing"] = result.bins
        entries.append(entry)
    return json.dumps({"items": list(sizes), "capacity": capacity, "results": entries}, indent=2)


def figure_png(figure):
    """A Figure as PNG bytes for a download button (300 DPI for the report)."""
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=300, bbox_inches="tight")
    return buffer.getvalue()


# ---------------------------------------------------------------- 4. The page

def input_section():
    """The three ways to give a problem. Returns (sizes, capacity), or None on bad input."""
    sb = st.sidebar
    sb.header("1. Instance")
    how = sb.radio("Input", ["Manual", "Random", "File"], horizontal=True)
    try:
        if how == "Manual":
            sizes = parse_sizes(sb.text_input("Item sizes", "4, 3, 5, 4, 1, 2, 4"))
            capacity = sb.number_input("Capacity", min_value=1, value=8)
        elif how == "Random":
            count = sb.number_input("Number of items", min_value=1, value=20)
            capacity = sb.number_input("Capacity", min_value=1, value=100)
            low = sb.number_input("Min size", min_value=1, value=10)
            high = sb.number_input("Max size", min_value=1, value=60)
            seed = sb.number_input("Random seed", min_value=0, value=1)
            instance = random_instance(count, capacity, seed, low, high)
            sizes = instance.sizes
        else:
            upload = sb.file_uploader("Instance file (.txt, BPPLIB or OR-Library)")
            if upload is None:
                sb.info("Choose an instance file.")
                return None
            instances = parse_text(upload.getvalue().decode("utf-8"), upload.name)
            chosen = sb.selectbox("Instance", instances, format_func=lambda i: i.name)
            sizes, capacity = chosen.sizes, chosen.capacity
        Instance(sizes, capacity)   # raises ValueError if an item does not fit
    except ValueError as error:
        sb.error(str(error))
        return None
    sb.caption(f"{len(sizes)} items, capacity {capacity}, total size {sum(sizes)}")
    return sizes, int(capacity)


def algorithm_section():
    """One tick box per algorithm; returns the ticked names."""
    st.sidebar.header("2. Algorithms")
    ma_ready = get_memetic_solve() is not None
    chosen = []
    for name in ALGORITHMS:
        missing = name == "Memetic algorithm" and not ma_ready
        if st.sidebar.checkbox(name, value=not missing, disabled=missing):
            chosen.append(name)
    if not ma_ready:
        st.sidebar.caption("The MA is not written yet, so it is skipped.")
    return chosen


def params_section():
    """The parameter boxes, pre-filled with tuned values when they exist."""
    sb = st.sidebar
    sb.header("3. Parameters")
    defaults = dict(DEFAULT_PARAMS)
    tuned = load_best_params()
    for key, value in (tuned.get("MA") or tuned.get("GA") or {}).items():
        key = {"max_generations": "generations"}.get(key, key)   # tune.py uses the solver's name
        if key in defaults:
            defaults[key] = type(DEFAULT_PARAMS[key])(value)
    return {
        "time_limit": sb.number_input("Time limit (s)", 0.1, 600.0, defaults["time_limit"]),
        "seed": sb.number_input("Seed", 0, 10**6, defaults["seed"]),
        "population": sb.number_input("Population", 2, 1000, defaults["population"]),
        "generations": sb.number_input("Generations", 1, 100000, defaults["generations"]),
        "crossover_rate": sb.slider("Crossover rate", 0.0, 1.0, defaults["crossover_rate"]),
        "mutation_rate": sb.slider("Mutation rate", 0.0, 1.0, defaults["mutation_rate"]),
        "b": sb.number_input("MA b (local search size)", 1, 100, defaults["b"]),
        "i_max": sb.number_input("MA i_max", 1, 100, defaults["i_max"]),
    }


def run_all(names, sizes, capacity, params):
    """Run each chosen algorithm with a live progress bar and live drawing; keep the results."""
    results = {}
    progress = st.progress(0.0, text="Starting...")
    live_picture = st.empty()   # redrawn while an algorithm runs
    figure = Figure(figsize=(6, 3), dpi=100)
    for name in names:
        progress.progress(0.0, text=f"Running {name}...")

        def on_progress(info, name=name):
            """GA/MA report generations; backtracking reports search nodes."""
            if "generation" in info:
                step = info["generation"]
                fraction = min(step / params["generations"], 1.0)
                text = f"{name}: generation {step}, best {info['best_bins']} bins"
                redraw = step % 5 == 1
            else:
                fraction = 0.0
                text = f"{name}: {info['nodes']:,} nodes searched, best {info['best_bins']} bins"
                redraw = info["nodes"] % 50000 == 0
            progress.progress(fraction, text=text)
            if redraw:
                draw_packing(figure, sizes, capacity, info["bins"], name + " (running)")
                live_picture.pyplot(figure)

        result = run_algorithm(name, sizes, capacity, params, on_progress)
        if result is None:
            st.warning(f"{name} is not available yet, skipped.")
        else:
            results[name] = result
    progress.progress(1.0, text="Finished.")
    live_picture.empty()
    st.session_state["results"] = results
    st.session_state["instance"] = (sizes, capacity)


def results_section():
    """The last results: bin diagrams, comparison table, convergence and downloads."""
    results = st.session_state.get("results")
    if not results:
        st.info("Choose an instance and click 'Run and compare'.")
        return
    sizes, capacity = st.session_state["instance"]
    pairs = [(name, results[name]) for name in ALGORITHMS if name in results]
    figures = {name: packing_figure(sizes, capacity, r.bins, f"{name}: {r.num_bins()} bins")
               for name, r in pairs}
    figures["convergence"] = convergence_figure({name: r.history for name, r in pairs})

    tab_bins, tab_table, tab_conv = st.tabs(["Bin diagrams", "Comparison table", "Convergence"])
    with tab_bins:
        for column, (name, _) in zip(st.columns(len(pairs)), pairs):
            column.pyplot(figures[name])
    with tab_table:
        shown = ["algorithm", "bins", "lower bound", "gap", "time (s)", "iterations", "status", "valid"]
        table = [dict(zip(shown, [r[0], *r[3:]])) for r in make_rows(pairs, sizes, capacity)]
        st.dataframe(table, hide_index=True)
        st.caption("Gap = bins - lower bound. Valid means every item is packed once "
                   "and no bin is over capacity. Iterations = nodes (backtracking) or generations.")
    with tab_conv:
        st.pyplot(figures["convergence"])

    st.subheader("Export")
    col1, col2 = st.columns(2)
    col1.download_button("Download CSV", make_csv(pairs, sizes, capacity),
                         "bin_packing_results.csv", "text/csv")
    col2.download_button("Download JSON", make_json(pairs, sizes, capacity),
                         "bin_packing_results.json", "application/json")
    for column, (name, figure) in zip(st.columns(len(figures)), figures.items()):
        column.download_button(f"PNG: {name}", figure_png(figure),
                               name.replace(" ", "_") + ".png", "image/png")


def stats_section(instance, params):
    """Run the GA and MA ten times each and show mean, median, best, worst and std."""
    st.subheader("10-run statistics (GA / MA)")
    if st.button("Run 10 times each", disabled=instance is None):
        names = ["Genetic algorithm"] + (["Memetic algorithm"] if get_memetic_solve() else [])
        with st.spinner("Running... this can take a while."):
            st.session_state["stats"] = [stats_row(name, *repeat_runs(name, *instance, params))
                                         for name in names]
    if st.session_state.get("stats"):
        st.dataframe(st.session_state["stats"], hide_index=True)


def main():
    """Build the page (Streamlit calls this on every click)."""
    st.set_page_config(page_title="Bin Packing Solver - Group 20", layout="wide")
    st.title("Bin Packing Solver")
    st.caption("Group 20 - Backtracking, Genetic algorithm and Memetic algorithm")

    instance = input_section()
    names = algorithm_section()
    params = params_section()
    if st.button("Run and compare", type="primary", disabled=instance is None or not names):
        run_all(names, *instance, params)
    results_section()
    st.divider()
    stats_section(instance, params)


if __name__ == "__main__":   # Streamlit runs the file as __main__; tests can import it safely
    main()
