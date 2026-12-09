"""Exact backtracking (branch-and-bound) solver for bin packing."""

import math
import time

from core import bounds
from core.heuristics import first_fit_decreasing
from core.instance import Result


def solve(instance, params, time_limit_s, seed=None, on_progress=None):
    """Find the packing with the fewest bins by trying every placement and undoing it.

    params -- optional settings: {"pruning": False} turns off all pruning, so it tries every packing
              (only used to measure how much pruning helps, for the report).
    seed is not used (backtracking has no randomness) but is kept so every
    solver is called the same way.
    on_progress, if given, is called every 1000 nodes with {"nodes", "best_bins"}.
    """
    sizes = instance.sizes
    capacity = instance.capacity
    start = time.perf_counter()

    # Biggest items first: they are the hardest to place, so dead ends appear early.
    order = list(range(len(sizes)))
    order.sort(key=lambda item: sizes[item], reverse=True)

    # Lower bound max(L1, L2) from core/bounds.py: no packing can use fewer bins.
    lower_bound = bounds.lower_bound(sizes, capacity)

    # remaining[k] = total size of the items still to place from position k onwards.
    remaining = [0] * (len(order) + 1)
    for k in range(len(order) - 1, -1, -1):
        remaining[k] = remaining[k + 1] + sizes[order[k]]

    use_pruning = True
    if params and params.get("pruning") is False:
        use_pruning = False

    bins = []    # the packing being built: item positions in each open bin
    loads = []   # total size in each open bin
    state = {
        "best": first_fit_decreasing(sizes, capacity),  # best packing so far (starts as FFD)
        "nodes": 0,                                     # how many search steps we made
        "stopped": False,                               # True if the time limit was hit
    }
    # history: (seconds since start, bins in the best packing) each time it improves
    history = [(time.perf_counter() - start, len(state["best"]))]

    def search(k):
        """Try every way to place item order[k], then go on to the next item."""
        state["nodes"] = state["nodes"] + 1
        if on_progress is not None and state["nodes"] % 1000 == 0:
            on_progress({"nodes": state["nodes"], "best_bins": len(state["best"])})

        # Stop if we ran out of time or already reached the lower bound.
        if time.perf_counter() - start > time_limit_s:
            state["stopped"] = True
            return
        if use_pruning and len(state["best"]) == lower_bound:
            return

        # All items placed: keep this packing if it uses fewer bins.
        if k == len(order):
            if len(bins) < len(state["best"]):
                state["best"] = [list(b) for b in bins]   # copy, because bins keeps changing
                history.append((time.perf_counter() - start, len(bins)))
            return

        # Prune: even in the best case this branch cannot beat the best packing.
        free_space = len(bins) * capacity - sum(loads)
        extra_bins = math.ceil(max(0, remaining[k] - free_space) / capacity)
        if use_pruning and len(bins) + extra_bins >= len(state["best"]):
            return

        item = order[k]
        size = sizes[item]

        # Option 1: put the item into an open bin that has room.
        tried_loads = []   # two bins with the same load give the same result, so try one
        for b in range(len(bins)):
            if loads[b] + size <= capacity and loads[b] not in tried_loads:
                if use_pruning:
                    tried_loads.append(loads[b])
                bins[b].append(item)
                loads[b] = loads[b] + size
                search(k + 1)
                bins[b].pop()               # undo
                loads[b] = loads[b] - size  # undo
                if state["stopped"]:
                    return

        # Option 2: open one new bin for the item, if that can still beat the best.
        if not use_pruning or len(bins) + 1 < len(state["best"]):
            bins.append([item])
            loads.append(size)
            search(k + 1)
            bins.pop()    # undo
            loads.pop()   # undo

    search(0)

    result = Result("Backtracking", state["best"], lower_bound)
    result.time_s = time.perf_counter() - start
    result.iterations = state["nodes"]
    result.history = history
    if state["stopped"]:
        result.status = "time_limit"
    else:
        # The search finished, so no better packing exists.
        result.status = "optimal"
        result.proven_optimal = True
    return result
