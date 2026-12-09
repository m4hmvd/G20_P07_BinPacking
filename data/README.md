# Data

## examples/

Small hand-made instances in BPPLIB format (first line: number of items, second line: bin capacity, then one item size per line).

| File | Items | Capacity | Optimal bins | Why it is here |
|---|---|---|---|---|
| `brief_example.txt` | 4, 3, 5, 4, 1, 2, 4 | 8 | 3 | The example from the project brief |
| `ffd_trap.txt` | 4, 3, 3, 2, 2, 2 | 8 | 2 | First Fit Decreasing uses 3 bins here, but 2 are enough |

## orlib/ (Falkenauer benchmark sets from OR-Library)

| File | Set | Items per instance | Capacity |
|---|---|---|---|
| `binpack1.txt` | U (uniform sizes 20 to 100) | 120 | 150 |
| `binpack2.txt` | U | 250 | 150 |
| `binpack3.txt` | U | 500 | 150 |
| `binpack4.txt` | U | 1000 | 150 |
| `binpack5.txt` | T (triplets: every bin holds exactly 3 items) | 60 | 100.0 |
| `binpack6.txt` | T | 120 | 100.0 |
| `binpack7.txt` | T | 249 | 100.0 |
| `binpack8.txt` | T | 501 | 100.0 |

Each file holds 20 instances. Each instance starts with its name (e.g. `u120_00`), then a line with the capacity, the number of items and the best known number of bins, then one item size per line.

The T sizes have one decimal place (e.g. 36.6). `core/loaders.py` multiplies them and the capacity by 10 so all numbers are whole (366 and 1000). The number of bins does not change.

Load a file in Python (from the `src` folder):

```python
from core.loaders import load_instances
instances = load_instances("../data/orlib/binpack1.txt")   # a list of 20 instances
print(instances[0].name, len(instances[0].sizes), instances[0].best_known)
```

## Sources

- OR-Library bin packing page (official): http://people.brunel.ac.uk/~mastjjb/jeb/orlib/binpackinfo.html
- The files themselves: http://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/binpack1.txt to `binpack8.txt`
- BPPLIB (a larger library of bin packing instances and its file format): https://site.unibo.it/operations-research/en/research/bpplib-a-bin-packing-problem-library
- Original paper: E. Falkenauer (1996), "A hybrid grouping genetic algorithm for bin packing", Journal of Heuristics 2, 5 to 30.
- BPPLIB paper: M. Delorme, M. Iori, S. Martello (2018), "BPPLIB: a library for bin packing and cutting stock problems", Optimization Letters 12, 235 to 250.

The copies in `orlib/` were downloaded on 9 Dec 2026 from a GitHub mirror of OR-Library, because the Brunel server could not be reached from our build machine. Their headers (names, capacities, item counts, best known values) match the OR-Library description.
