"""Check that a packing is valid."""


def find_errors(sizes, capacity, bins):
    """Return a list of problems with a packing. An empty list means it is valid.

    sizes    -- list of item sizes
    capacity -- how much one bin can hold
    bins     -- list of bins; each bin is a list of item positions
    """
    errors = []
    times_packed = [0] * len(sizes)  # how many times we saw each item

    for b in range(len(bins)):
        load = 0
        for item in bins[b]:
            if item < 0 or item >= len(sizes):
                errors.append(f"Bin {b + 1} has item {item}, which does not exist.")
                continue
            times_packed[item] = times_packed[item] + 1
            load = load + sizes[item]
        if load > capacity:
            errors.append(
                f"Bin {b + 1} holds {load}, more than the capacity {capacity}."
            )

    for item in range(len(sizes)):
        if times_packed[item] == 0:
            errors.append(f"Item {item} is not packed.")
        elif times_packed[item] > 1:
            errors.append(f"Item {item} is packed {times_packed[item]} times.")

    return errors


def is_valid(sizes, capacity, bins):
    """Return True if every item is packed exactly once and no bin is over capacity."""
    return len(find_errors(sizes, capacity, bins)) == 0
