"""Measure a solver run (time, peak memory) and summarise repeated runs.

time.perf_counter() is a precise clock; tracemalloc records the memory Python
allocates, and its "peak" is the most in use at any moment. tracemalloc slows
Python down a little, so measure memory only when you need it.
"""

import statistics
import time
import tracemalloc


def measure(function, arguments, measure_memory=True):
    """Call function(*arguments); return (its value, seconds, peak memory in MB)."""
    tracing_before = tracemalloc.is_tracing()
    if measure_memory:
        if not tracing_before:
            tracemalloc.start()
        tracemalloc.reset_peak()   # forget anything measured before this call

    start = time.perf_counter()
    try:
        value = function(*arguments)
    finally:
        seconds = time.perf_counter() - start
        peak_mb = 0.0
        if measure_memory:
            peak_mb = tracemalloc.get_traced_memory()[1] / (1024 * 1024)
            if not tracing_before:
                tracemalloc.stop()
    return value, seconds, peak_mb


def run_solver(solve, instance, params, time_limit_s, seed=None, measure_memory=True):
    """Run solve(instance, params, time_limit_s, seed) and fill in time_s and peak_mem_mb.

    The solver's own time_s is kept if it set one (it excludes call overhead).
    """
    result, seconds, peak_mb = measure(solve, [instance, params, time_limit_s, seed], measure_memory)
    if result.time_s == 0.0:
        result.time_s = seconds
    result.peak_mem_mb = peak_mb
    return result


def summary(values):
    """Mean, median, best (min), worst (max) and population std of repeated-run values."""
    return {
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "best": min(values),
        "worst": max(values),
        "std": statistics.pstdev(values),
    }
