# Bin Packing Solver (Group 20, Project 7)

A Streamlit application that solves the one-dimensional **bin packing problem** with three algorithms and compares them side by side:

1. **Backtracking** (exact branch-and-bound search)
2. **Genetic algorithm** (GA, a grouping genetic algorithm)
3. **Memetic algorithm** (MA, the GA plus a dominance-based local search)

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

The full guide to every screen and option is in **UserManual.pdf**.

### Quick start

1. Leave the sidebar on **Manual** with the example items `4, 3, 5, 4, 1, 2, 4` and capacity `8`.
2. Click **Run and compare**.
3. Look at the **Bin diagrams**, **Comparison table** and **Convergence** tabs; all three algorithms find the optimal 3 bins.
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
│   │   └── memetic.py          memetic algorithm (GA + local search)
│   └── experiments/
│       ├── run_batch.py        runs every algorithm on every test instance -> CSV
│       ├── plots.py            charts from the batch CSV (time, memory, gap, success)
│       ├── complexity.py       growth of time, nodes and memory with n
│       └── tune.py             GA parameter grid search -> best_params.json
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
| Fitness | Falkenauer's `f = (1/m) * sum((load_j / C)^2)` over the m bins: 1 only when every bin is full, and it rewards a few very full bins plus one nearly empty bin |
| Selection | tournament of size 2 |
| Crossover | bin-injection (BPCX): insert about half of parent 2's bins into parent 1, delete the parent-1 bins that now hold a duplicate item, and reinsert their other items with FFD |
| Mutation | empty the 2 least-filled bins and reinsert their items with FFD |
| Elitism | the best 2 packings are copied unchanged into the next generation |
| Stopping | lower bound reached, generation limit, or time limit |

Default parameters: population 20, 100 generations, crossover rate 0.9, mutation rate 0.3.

### Memetic algorithm (`algorithms/memetic.py`)

The MA is the GA above with a **dominance-based local search** applied to every packing: to each one in the starting population and to every child before it joins the next generation. It reuses `genetic.solve()` through its `improve` argument, so selection, crossover, mutation, elitism and stopping are the same as in the GA.

One local search round works like this:

1. Empty the `b` least-filled bins; their items become *free* items.
2. For every other bin, swap items with the free list (two bin items for two free items, two for one, one for two, or one for one) whenever the swap makes the bin fuller without going over the capacity. A fuller bin *dominates* an emptier one, because it leaves less space to waste.
3. Pack the free items that are left with First Fit Decreasing.

Up to `i_max` rounds are run, stopping early when a round makes no swap. The result never uses more bins than the packing it started from.

| Parameter | Default | Meaning |
|---|---|---|
| `b` | 2 | bins emptied in each round |
| `i_max` | 3 | maximum rounds per packing |
| GA parameters | as GA | population, generations, crossover and mutation rates |

The local search makes each generation slower than a GA generation but usually saves bins. See `results/batch_results.csv` for the measured GA and MA results.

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
python -m experiments.plots              # charts from batch_results.csv + batch_results_seeds5-9.csv
python -m experiments.plots quick        # charts from the quick batch
python -m experiments.complexity         # time / nodes / memory growth with n
```

| Script | What it does | Output in `results/` |
|---|---|---|
| `tune.py` | Tries every combination of population (20, 50), crossover rate (0.6, 0.9) and mutation rate (0.1, 0.3) for the GA on a 20-item instance with 2 seeds | `tuning_results.csv`, `best_params.json` |
| `run_batch.py` | Runs every algorithm on the examples, random instances (n = 10 to 500, 3 per size) and the first 5 instances of `binpack1`, `binpack5` and `binpack6`; GA and MA with 5 seeds, backtracking once; every algorithm gets the same 10 s per run and stops only at the lower bound or the time limit. The full batch was run as two batches of 5 seeds (seeds 0–4 in `batch_results.csv`, 5–9 in `batch_results_seeds5-9.csv`) and the charts use both | `batch_results.csv` (or `_quick.csv`) |
| `plots.py` | Mean time, peak memory, gap to lower bound / best known, and success rate against n, one line per algorithm, 300 DPI | `time_vs_n.png`, `memory_vs_n.png`, `gap_vs_n.png`, `success_vs_n.png`, `scalability.png` |
| `complexity.py` | Backtracking nodes with and without pruning (compared with the Bell number B(n)); GA/MA time per generation | `complexity_*.csv`, `complexity_backtracking.png`, `complexity_ga_ma.png` |

`run_batch.py` and the GUI read `best_params.json` when it exists, so run `tune.py` first if you want tuned settings. `tune.py` tunes the GA; the MA uses the same GA settings plus its own `b` and `i_max`.

## 8. Team

| Name | Student ID | Role |
|---|---|---|
| Mahmoud Samir | 257678 | Team leader |
| Yosef Osama Gad | 255796 | Member |
| Yousef Mohiey Hamed | 248679 | Member: genetic algorithm, parameter tuning |
| Youssef Adel Harhira | 258270 | Member: memetic algorithm |

## 9. References

- S. Martello and P. Toth (1990), *Knapsack Problems: Algorithms and Computer Implementations*, Wiley (lower bounds L1 and L2).
- N. Levine and F. Ducatelle (2004), "Ant colony optimization and local search for bin packing and cutting stock problems", *Journal of the Operational Research Society* 55, 705 to 716 (the dominance-based local search idea).
- E. Falkenauer (1996), "A hybrid grouping genetic algorithm for bin packing", *Journal of Heuristics* 2, 5 to 30.
- M. Delorme, M. Iori, S. Martello (2018), "BPPLIB: a library for bin packing and cutting stock problems", *Optimization Letters* 12, 235 to 250.
- OR-Library bin packing data: http://people.brunel.ac.uk/~mastjjb/jeb/orlib/binpackinfo.html
