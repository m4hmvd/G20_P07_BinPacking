"""Check that a packing is valid: every item packed exactly once, no bin over capacity."""


def find_errors(sizes, capacity, bins):
    """Return readable problems with a packing (an empty list means it is valid)."""
    errors = []
    count = [0] * len(sizes)
    for b, contents in enumerate(bins, start=1):
        errors += [f"Bin {b} has item {i}, which does not exist." for i in contents if not 0 <= i < len(sizes)]
        contents = [i for i in contents if 0 <= i < len(sizes)]
        for item in contents:
            count[item] += 1
        load = sum(sizes[item] for item in contents)
        if load > capacity:
            errors.append(f"Bin {b} holds {load}, more than the capacity {capacity}.")
    for i, c in enumerate(count):
        if c != 1:
            errors.append(f"Item {i} is not packed." if c == 0 else f"Item {i} is packed {c} times.")
    return errors


def is_valid(sizes, capacity, bins):
    """True if the packing has no errors."""
    return not find_errors(sizes, capacity, bins)
