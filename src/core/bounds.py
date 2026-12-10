"""Lower bounds for bin packing: L1 and L2 (Martello and Toth, 1990).

No packing can use fewer bins than a lower bound, so a solver that reaches
it knows its packing is optimal and can stop.
"""

import math


def l1_bound(sizes, capacity):
    """L1 = ceil(total size / capacity): bins needed even if every bin were full."""
    return math.ceil(sum(sizes) / capacity)


def l2_bound_for_alpha(sizes, capacity, alpha):
    """L2 for one threshold alpha (0 <= alpha <= capacity / 2).

    big    (J1): size > capacity - alpha             -> one bin each, nothing fits beside it
    medium (J2): capacity / 2 < size <= capacity - alpha -> one bin each
    small  (J3): alpha <= size <= capacity / 2        -> may use the space left in medium bins
    Items smaller than alpha are ignored, which keeps the bound valid.
    """
    big = [s for s in sizes if s > capacity - alpha]
    medium = [s for s in sizes if capacity / 2 < s <= capacity - alpha]
    small_total = sum(s for s in sizes if alpha <= s <= capacity / 2)

    free_in_medium = len(medium) * capacity - sum(medium)
    extra_bins = math.ceil(max(0, small_total - free_in_medium) / capacity)
    return len(big) + len(medium) + extra_bins


def l2_bound(sizes, capacity):
    """L2 = the largest l2_bound_for_alpha; only alpha = 0 and sizes <= capacity/2 matter."""
    alphas = {0} | {s for s in sizes if s <= capacity / 2}
    return max(l2_bound_for_alpha(sizes, capacity, a) for a in alphas)


def lower_bound(sizes, capacity):
    """max(L1, L2): the strongest bound we have. Every solver uses this one."""
    return max(l1_bound(sizes, capacity), l2_bound(sizes, capacity))
