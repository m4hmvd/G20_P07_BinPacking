"""First Fit (FF) and First Fit Decreasing (FFD) packing rules."""


def first_fit(sizes, capacity, order):
    """Pack items in `order`, each into the first bin with room. Returns bins of item positions."""
    bins, loads = [], []
    for item in order:
        for b, load in enumerate(loads):
            if load + sizes[item] <= capacity:
                bins[b].append(item)
                loads[b] += sizes[item]
                break
        else:   # no bin had room: open a new one
            bins.append([item])
            loads.append(sizes[item])
    return bins


def first_fit_decreasing(sizes, capacity):
    """First Fit with the items sorted from biggest to smallest."""
    return first_fit(sizes, capacity, sorted(range(len(sizes)), key=lambda i: sizes[i], reverse=True))
