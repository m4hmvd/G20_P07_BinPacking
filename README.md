# Bin Packing Solver (Group 20, Project 7)

A Streamlit application that solves the one-dimensional **bin packing problem** with three algorithms and compares them side by side:

1. **Backtracking** (exact branch-and-bound search)
2. **Genetic algorithm** (GA, a grouping genetic algorithm)
3. **Memetic algorithm** (MA, the GA plus a local search; *in progress, see below*)

Given a list of item sizes and a bin capacity, the goal is to pack every item into as few bins as possible without any bin going over its capacity.

Course: 26CSCI05I Logic and Artificial Intelligence, Fall 2026, The British University in Egypt. Phase 2: implementation and final report.

---

## 1. Requirements

- Python 3.10 or newer (the team develops on Python 3.14)
- The libraries in `requirements.txt`:

```
streamlit==1.68.0
matplotlib==3.11.2
```

Everything else (`csv`, `json`, `random`, `statistics`, `tracemalloc`, ...) is in the Python standard library.

## 2. Installation

```bash
git clone https://github.com/m4hmvd/G20_P07_BinPacking.git
cd G20_P07_BinPacking

# optional but recommended: a virtual environment
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate

pip install -r requirements.txt
```

## 3. Running the application

From the repository folder:

```bash
python src/main.py
```

`main.py` starts Streamlit, which opens the GUI in your browser (normally at http://localhost:8501). You can also start it directly:

```bash
streamlit run src/gui.py
```

To stop the app, press `Ctrl+C` in the terminal.

The full guide to every screen and option is in **UserManual.pdf** (exported from `UserManual.docx`).

### Quick start

1. Leave the sidebar on **Manual** with the example items `4, 3, 5, 4, 1, 2, 4` and capacity `8`.
2. Click **Run and compare**.
3. Look at the **Bin diagrams**, **Comparison table** and **Convergence** tabs; both algorithms find the optimal 3 bins.
4. Download the results as CSV, JSON or PNG from the **Export** section.

## 4. Project structure

```
G20_P07_BinPacking/
├── src/
│   ├── main.py                 entry point: launches the Streamlit GUI
│   ├── gui.py                  the GUI (input, algorithm choice, parameters, results, export, statistics)
│   ├── core/
│   │   ├── instance.py         Instance (the problem) and Result (a solver's answer)
│   │   ├── bounds.py           lower bounds L1 and L2 (Martello and Toth)
│   │   ├── heuristics.py       First Fit and First Fit Decreasing
│   │   ├── loaders.py          read BPPLIB / OR-Library files, make random instances
│   │   ├── validator.py        checks a packing is valid
│   │   └── metrics.py          time and peak-memory measurement, summary statistics
│   ├── algorithms/
│   │   ├── backtracking.py     exact branch-and-bound solver
│   │   ├── genetic.py          grouping genetic algorithm
│   │   ├── memetic.py          memetic algorithm (in progress)
│   │   └── local_search.py     (placeholder, currently empty)
│   └── experiments/
│       ├── run_batch.py        runs every algorithm on every test instance -> CSV
│       ├── plots.py            charts from the batch CSV (time, memory, gap, success)
│       ├── complexity.py       growth of time, nodes and memory with n
│       ├── tune.py             GA parameter grid search -> best_params.json
│       └── stats.py            mean / median / best / worst / std of repeated runs
├── data/
│   ├── README.md               description and sources of the datasets
│   ├── examples/               small hand-made instances (BPPLIB format)
│   └── orlib/                  Falkenauer benchmarks binpack1.txt ... binpack8.txt
├── requirements.txt
├── README.md
└── UserManual.pdf
```

The experiment scripts write their output (CSV files, PNG charts, `best_params.json`) to a `results/` folder at the repository root, which is created on first run.

## 5. Algorithms

All solvers share one interface, so the GUI and the experiments can call any of them the same way:

```python
result = solve(instance, params, time_limit_s, seed=None, on_progress=None)
```

Each returns a `Result` holding the packing (a list of bins, each a list of item indexes), the lower bound, the run time, the number of iterations, a status (`optimal`, `time_limit` or `gen_limit`) and a history of how the best solution improved.

### Shared building blocks (`src/core`)

- **Lower bound**: `max(L1, L2)`. L1 = ceil(total size / capacity). L2 (Martello and Toth, 1990) splits items into big, medium and small around a threshold and counts the bins that the big and medium items force. No packing can beat this bound, so any solver that reaches it knows it is optimal and stops.
- **First Fit (FF)** and **First Fit Decreasing (FFD)**: simple greedy packings, used as a starting point by every algorithm.
- **Validator**: confirms that every item is packed exactly once and no bin is over capacity. Every result in the GUI and in the experiments is checked.

### Backtracking (`algorithms/backtracking.py`)

An exact depth-first branch-and-bound search:

- Items are placed from biggest to smallest. Each item is tried in every open bin that has room, then in a new bin; every choice is undone after it is explored.
- The FFD packing is the first "best so far".
- A branch is **pruned** when even perfectly filling every gap could not beat the best packing found.
- Bins with the same current load give identical subtrees, so only one of them is tried (symmetry breaking).
- The search stops as soon as it reaches the lower bound, or when the time limit runs out.
- If the search finishes before the time limit, the answer is **proven optimal**.

Pruning can be switched off (`{"pruning": False}`) to measure how much it saves; `experiments/complexity.py` compares the two.

### Genetic algorithm (`algorithms/genetic.py`)

A grouping genetic algorithm in which a chromosome is a list of bins, so every chromosome is always a valid packing.

| Part | Choice |
|---|---|
| Initial population | one FFD packing + First Fit packings of random item orders |
| Fitness | `1/bins + fill/bins/100`, where `fill` is the sum of squared bin fill ratios: fewer bins is best, and among equal bin counts fuller bins win |
| Selection | tournament of size 2 |
| Crossover | bin-injection: copy parent 1, then insert about half of parent 2's bins whole, removing their items from their old bins |
| Mutation | empty the least-filled bin and re-insert its items with First Fit (biggest first) |
| Elitism | the best 2 packings are copied unchanged into the next generation |
| Stopping | lower bound reached, generation limit, or time limit |

Default parameters: population 20, 100 generations, crossover rate 0.9, mutation rate 0.3.

### Memetic algorithm (`algorithms/memetic.py`): in progress

The MA is being written by Youssef Adel Harhira. It is planned as the GA above plus a **dominance-based local search** applied to every new packing: `genetic.solve()` already accepts an `improve` function for this, so the MA will be `genetic.solve(..., improve=local_search)`. The GUI already has its parameters (`b`, the local search size, and `i_max`).

Until `memetic.py` defines `solve()`, the GUI shows the MA as disabled and the experiment scripts skip it automatically; nothing else needs to change once it is added.

## 6. Datasets

- `data/examples/brief_example.txt`: the example from the project brief (7 items, capacity 8, optimum 3 bins).
- `data/examples/ffd_trap.txt`: an instance where First Fit Decreasing uses 3 bins but 2 are enough.
- `data/orlib/binpack1.txt` to `binpack8.txt`: the Falkenauer U (uniform) and T (triplet) benchmark sets from OR-Library, 20 instances per file, 60 to 1000 items, with best known solutions.

Two file formats are read automatically: **BPPLIB** (one instance per file) and **OR-Library** (many instances per file). Decimal sizes (the T sets) are scaled by 10 to whole numbers; the number of bins does not change. See `data/README.md` for details and sources.

## 7. Experiments

Run these from the `src` folder:

```bash
cd src

python -m experiments.tune               # GA parameter grid search -> results/best_params.json
python -m experiments.run_batch quick    # small batch, about a minute
python -m experiments.run_batch          # full batch (30+ minutes)
python -m experiments.plots              # charts from results/batch_results.csv
python -m experiments.plots quick        # charts from the quick batch
python -m experiments.complexity         # time / nodes / memory growth with n
```

| Script | What it does | Output in `results/` |
|---|---|---|
| `tune.py` | Tries every combination of population (20, 50), crossover rate (0.6, 0.9) and mutation rate (0.1, 0.3) on a 20-item instance with 2 seeds | `tuning_results.csv`, `best_params.json` |
| `run_batch.py` | Runs every algorithm on the examples, random instances (n = 10 to 500) and OR-Library instances; GA/MA with 10 seeds, backtracking once; time limit 10 s | `batch_results.csv` (or `_quick.csv`) |
| `plots.py` | Mean time, peak memory, gap to lower bound / best known, and success rate against n, one line per algorithm, 300 DPI | `time_vs_n.png`, `memory_vs_n.png`, `gap_vs_n.png`, `success_vs_n.png`, `scalability.png` |
| `complexity.py` | Backtracking nodes with and without pruning (compared with the Bell number B(n)); GA/MA time per generation | `complexity_*.csv`, `complexity_backtracking.png`, `complexity_ga_ma.png` |

`run_batch.py` and the GUI read `best_params.json` when it exists, so run `tune.py` first if you want tuned settings.

## 8. Team

| Name | Student ID | Role |
|---|---|---|
| Mahmoud Samir | 257678 | Team leader |
| Yosef Osama Gad | 255796 | Member |
| Yousef Mohiey Hamed | 248679 | Member (genetic algorithm, parameter tuning) |
| Youssef Adel Harhira | 258270 | Member (memetic algorithm) |

## 9. References

- S. Martello and P. Toth (1990), *Knapsack Problems: Algorithms and Computer Implementations*, Wiley (lower bounds L1 and L2).
- E. Falkenauer (1996), "A hybrid grouping genetic algorithm for bin packing", *Journal of Heuristics* 2, 5 to 30.
- M. Delorme, M. Iori, S. Martello (2018), "BPPLIB: a library for bin packing and cutting stock problems", *Optimization Letters* 12, 235 to 250.
- OR-Library bin packing data: http://people.brunel.ac.uk/~mastjjb/jeb/orlib/binpackinfo.html
