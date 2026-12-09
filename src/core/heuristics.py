"""Simple packing rules: First Fit and First Fit Decreasing (FFD)."""


def first_fit(sizes, capacity, order):
    """Pack the items in the given order, each into the first bin with room.

    sizes    -- list of item sizes
    capacity -- how much one bin can hold
    order    -- item positions in the order to pack them, e.g. [2, 0, 1]
    Returns a list of bins; each bin is a list of item positions.
    """
    bins = []    # bins[b] = item positions in bin b
    loads = []   # loads[b] = total size already in bin b

    for item in order:
        size = sizes[item]
        placed = False

        # Try the open bins from the first one.
        for b in range(len(bins)):
            if loads[b] + size <= capacity:
                bins[b].append(item)
                loads[b] = loads[b] + size
                placed = True
                break

        # No bin had room, so open a new one.
        if not placed:
            bins.append([item])
            loads.append(size)

    return bins


def first_fit_decreasing(sizes, capacity):
    """First Fit after sorting the items from biggest to smallest."""
    order = list(range(len(sizes)))                          # [0, 1, 2, ...]
    order.sort(key=lambda item: sizes[item], reverse=True)   # biggest item first
    return first_fit(sizes, capacity, order)
