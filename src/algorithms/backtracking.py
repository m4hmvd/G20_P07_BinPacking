"""Exact backtracking (branch-and-bound) solver: Algorithm 1 of our Phase 1 report.

Items are placed biggest first, each into every open bin with room and then a
new bin; every choice is undone after it is explored. FFD gives the first
best packing. A branch is pruned when it cannot beat the best packing, and the
search stops at the lower bound max(L1, L2) or at the time limit.
"""

import math
import sys
import time

from core.bounds import lower_bound as compute_lower_bound
from core.heuristics import first_fit_decreasing
from core.instance import Result


def solve(instance, params, time_limit_s, seed=None, on_progress=None):
    """Return the Result with the fewest bins found.

    params      -- {"pruning": False} turns pruning off (to measure what it saves)
    seed        -- unused (no randomness); kept so every solver is called the same way
    on_progress -- called every 1000 nodes with {"nodes", "best_bins", "bins"}
    """
    sizes, capacity = instance.sizes, instance.capacity
    pruning = (params or {}).get("pruning", True)
    start = time.perf_counter()

    order = sorted(range(len(sizes)), key=lambda i: sizes[i], reverse=True)
    bound = compute_lower_bound(sizes, capacity)
    remaining = [sum(sizes[i] for i in order[k:]) for k in range(len(order) + 1)]  # size still to place

    bins, loads = [], []                     # the packing being built
    best = first_fit_decreasing(sizes, capacity)
    history = [(0.0, len(best))]             # (seconds, best bins) at each improvement
    nodes, timed_out = 0, False

    def search(k, used):
        """Place item order[k] in every possible way; `used` = total size already placed."""
        nonlocal best, nodes, timed_out
        nodes += 1
        if on_progress and nodes % 1000 == 0:
            on_progress({"nodes": nodes, "best_bins": len(best), "bins": best})
        if time.perf_counter() - start > time_limit_s:
            timed_out = True
            return
        if pruning and len(best) == bound:   # optimum already found
            return
        if k == len(order):                  # all items placed
            if len(bins) < len(best):
                best = [b[:] for b in bins]
                history.append((time.perf_counter() - start, len(best)))
            return
        # Prune: even filling every gap cannot beat the best packing.
        extra = math.ceil(max(0, remaining[k] - (len(bins) * capacity - used)) / capacity)
        if pruning and len(bins) + extra >= len(best):
            return

        item, size = order[k], sizes[order[k]]
        tried = set()                        # bins with equal loads give the same subtree
        for b in range(len(bins)):
            if loads[b] + size <= capacity and loads[b] not in tried:
                if pruning:
                    tried.add(loads[b])
                bins[b].append(item)
                loads[b] += size
                search(k + 1, used + size)
                bins[b].pop()
                loads[b] -= size             # undo
                if timed_out:
                    return
        if not pruning or len(bins) + 1 < len(best):   # open a new bin only if it can still win
            bins.append([item])
            loads.append(size)
            search(k + 1, used + size)
            bins.pop()
            loads.pop()                      # undo

    old_limit = sys.getrecursionlimit()      # one recursion level per item
    sys.setrecursionlimit(max(old_limit, len(order) + 100))
    try:
        search(0, 0)
    finally:
        sys.setrecursionlimit(old_limit)

    result = Result("Backtracking", best, bound)
    result.time_s = time.perf_counter() - start
    result.iterations = nodes
    result.history = history
    result.proven_optimal = not timed_out    # finished search = nothing better exists
    result.status = "time_limit" if timed_out else "optimal"
    return result
