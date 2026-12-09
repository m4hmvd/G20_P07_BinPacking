"""Lower bounds for bin packing: L1 and L2 (Martello and Toth, 1990).

A lower bound is a number of bins that NO packing can go below.
If a solver finds a packing that uses exactly lower_bound bins, that
packing is optimal and the solver can stop early.

Other files use:   from core.bounds import lower_bound
"""

import math


def l1_bound(sizes, capacity):
    """Return L1 = ceil(total size / capacity).

    Even if every bin were filled to the top, we would need this many bins.
    Example: sizes 4,3,5,4,1,2,4 (total 23) with capacity 8 -> ceil(23 / 8) = 3.
    """
    return math.ceil(sum(sizes) / capacity)


def l2_bound_for_alpha(sizes, capacity, alpha):
    """Return the L2 value for one threshold alpha (0 <= alpha <= capacity / 2).

    The items are split into three groups:
      big    (J1): size > capacity - alpha       -> each needs its own bin, nothing else fits next to it
      medium (J2): capacity / 2 < size <= capacity - alpha
                                                -> each needs its own bin (two never fit together)
      small  (J3): alpha <= size <= capacity / 2
    Items smaller than alpha are ignored (that is why the bound stays valid).

    The small items can use the free space left in the medium bins.
    Whatever does not fit there needs extra bins.
    """
    big_count = 0
    medium_count = 0
    medium_total = 0
    small_total = 0

    for size in sizes:
        if size > capacity - alpha:
            big_count = big_count + 1
        elif size > capacity / 2:
            medium_count = medium_count + 1
            medium_total = medium_total + size
        elif size >= alpha:
            small_total = small_total + size

    # Free space in the bins that hold the medium items.
    free_in_medium_bins = medium_count * capacity - medium_total

    # Small-item size that does not fit in that free space needs new bins.
    overflow = small_total - free_in_medium_bins
    extra_bins = 0
    if overflow > 0:
        extra_bins = math.ceil(overflow / capacity)

    return big_count + medium_count + extra_bins


def l2_bound(sizes, capacity):
    """Return L2 = the best (largest) value of l2_bound_for_alpha over all useful alphas.

    Only alpha = 0 and the item sizes that are <= capacity / 2 can change the
    answer, so we only try those values.
    """
    alphas = [0]
    for size in sizes:
        if size <= capacity / 2 and size not in alphas:
            alphas.append(size)

    best = 0
    for alpha in alphas:
        value = l2_bound_for_alpha(sizes, capacity, alpha)
        if value > best:
            best = value
    return best


def lower_bound(sizes, capacity):
    """Return max(L1, L2): the strongest lower bound we have.

    This is the function the solvers (backtracking, GA, MA) import.
    """
    return max(l1_bound(sizes, capacity), l2_bound(sizes, capacity))
