"""Memetic algorithm (MA): the grouping GA plus a dominance-based local search.

Written by Youssef Adel Harhira (258270).

Every packing the GA makes is improved by local_search() before it joins the
population. The local search empties the b least-filled bins, then tries to
swap their free items into the other bins so those bins get fuller (a fuller
bin "dominates" an emptier one). The free items left over are packed again
with First Fit Decreasing. This repeats up to i_max times.
"""

from collections.abc import Callable
from functools import partial
from itertools import combinations

from algorithms import genetic
from core.instance import Instance, Result


def swap_into(
    bin_items: list[int], free: list[int], sizes: list[int], capacity: int
) -> bool:
    """Swap 2-for-2, 2-for-1 or 1-for-1 items between a bin and the free list if the bin gets fuller.

    Returns True if a swap was made (bin_items and free are changed in place).
    """
    load = sum(sizes[i] for i in bin_items)
    for take, give in [
        (2, 2),
        (2, 1),
        (1, 1),
    ]:  # take = items out of the bin, give = free items in
        for out in combinations(bin_items, take):
            for into in combinations(free, give):
                new_load = (
                    load - sum(sizes[i] for i in out) + sum(sizes[i] for i in into)
                )
                if load < new_load <= capacity:
                    for i in out:
                        bin_items.remove(i)
                        free.append(i)
                    for i in into:
                        free.remove(i)
                        bin_items.append(i)
                    return True
    return False


def local_search(
    bins: list[list[int]], sizes: list[int], capacity: int, b: int = 2, i_max: int = 3
) -> list[list[int]]:
    """Improve a packing; the result never uses more bins than the input."""
    bins = [x[:] for x in bins]
    for _ in range(i_max):
        if len(bins) <= b:
            break
        bins.sort(key=lambda x: sum(sizes[i] for i in x))
        free = [i for x in bins[:b] for i in x]  # empty the b least-filled bins
        bins = bins[b:]
        improved = False
        for x in bins:
            while swap_into(
                x, free, sizes, capacity
            ):  # keep swapping while this bin gets fuller
                improved = True
        for item in sorted(
            free, key=lambda i: sizes[i], reverse=True
        ):  # FFD for the leftovers
            for x in bins:
                if sum(sizes[i] for i in x) + sizes[item] <= capacity:
                    x.append(item)
                    break
            else:
                bins.append([item])
        if not improved:
            break
    return bins


def solve(
    instance: Instance,
    params: dict | None,
    time_limit_s: float,
    seed: int | None = None,
    on_progress: Callable[..., None] | None = None,
) -> Result:
    """Run the GA with local_search as its improve step and return a Result.

    params -- the GA settings plus "b" (bins emptied, default 2) and "i_max" (rounds, default 3)
    """
    params = params or {}
    improve = partial(
        local_search, b=int(params.get("b", 2)), i_max=int(params.get("i_max", 3))
    )
    result = genetic.solve(
        instance, params, time_limit_s, seed, on_progress, improve=improve
    )
    result.algorithm = "MA"
    return result
