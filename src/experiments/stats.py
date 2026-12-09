"""Statistics for repeated GA and MA runs.

Written by Yousef Mohiey (248679).
"""

import statistics


def summary(values):
    """Return mean, median, best, worst and standard deviation."""
    return {
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "best": min(values),
        "worst": max(values),
        "std": statistics.pstdev(values),
    }
