"""Measure how long a function takes and how much memory it uses at its peak.

We use two tools from Python's standard library:
  time.perf_counter()  a precise clock, good for timing short pieces of code
  tracemalloc          records the memory Python allocates; its "peak" is the
                       most memory that was in use at any moment

Note: tracemalloc slows Python code down a little while it is on, so times
measured with measure_memory=True are a bit higher than without it.
"""

import time
import tracemalloc

BYTES_PER_MB = 1024 * 1024


class Timer:
    """A simple stopwatch.

    Example:
        timer = Timer()
        timer.start()
        ... do some work ...
        seconds = timer.stop()
    """

    def __init__(self):
        """Create a stopwatch that has not started yet."""
        self.start_time = None
        self.seconds = 0.0

    def start(self):
        """Start (or restart) the stopwatch."""
        self.start_time = time.perf_counter()

    def stop(self):
        """Stop the stopwatch and return the seconds since start()."""
        if self.start_time is None:
            raise RuntimeError("Call start() before stop().")
        self.seconds = time.perf_counter() - self.start_time
        return self.seconds


def measure(function, arguments, measure_memory=True):
    """Call function(*arguments) and return (its return value, seconds, peak memory in MB).

    function       -- the function to run, e.g. genetic.solve
    arguments      -- a list of the arguments to pass, e.g. [instance, params, 10]
    measure_memory -- False skips tracemalloc; the memory is then reported as 0.0
    """
    already_tracing = tracemalloc.is_tracing()
    if measure_memory and not already_tracing:
        tracemalloc.start()
    if measure_memory:
        tracemalloc.reset_peak()   # forget anything measured before this call

    timer = Timer()
    timer.start()
    try:
        value = function(*arguments)   # the * unpacks the list into separate arguments
    finally:
        seconds = timer.stop()
        peak_mb = 0.0
        if measure_memory:
            peak_bytes = tracemalloc.get_traced_memory()[1]   # [current, peak]
            peak_mb = peak_bytes / BYTES_PER_MB
            if not already_tracing:
                tracemalloc.stop()

    return value, seconds, peak_mb


def run_solver(solve, instance, params, time_limit_s, seed=None, measure_memory=True):
    """Run one solver and return its Result with time_s and peak_mem_mb filled in.

    solve -- a solver function with the shared signature
             solve(instance, params, time_limit_s, seed=None, on_progress=None)
    The solver measures its own time_s; we keep that value if it set one,
    because it does not include the time Python takes to call the function.
    """
    result, seconds, peak_mb = measure(solve, [instance, params, time_limit_s, seed], measure_memory)
    if result.time_s == 0.0:
        result.time_s = seconds
    result.peak_mem_mb = peak_mb
    return result
