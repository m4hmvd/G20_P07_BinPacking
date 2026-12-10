"""Summary statistics for repeated runs (used for the GA and MA, 10+ runs each)."""

import statistics


def summary(values):
    """Return mean, median, best (min), worst (max) and population standard deviation."""
    return {
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "best": min(values),
        "worst": max(values),
        "std": statistics.pstdev(values),
    }
