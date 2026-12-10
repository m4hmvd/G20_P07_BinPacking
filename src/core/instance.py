"""The shared data types: a problem (Instance) and a solver's answer (Result)."""


class Instance:
    """A bin packing problem: whole-number item sizes and a bin capacity."""

    def __init__(self, sizes, capacity, name="unnamed", best_known=None):
        """Store the problem; raise ValueError if it is not a valid instance."""
        if not isinstance(capacity, int) or capacity <= 0:
            raise ValueError(f"Bin capacity must be a positive whole number, not {capacity!r}.")
        if not sizes:
            raise ValueError("Enter at least one item.")
        for size in sizes:
            if not isinstance(size, int) or size <= 0:
                raise ValueError(f"Item size {size!r} is not a positive whole number.")
            if size > capacity:
                raise ValueError(f"Item size {size} is bigger than the bin capacity {capacity}.")
        self.sizes = list(sizes)
        self.capacity = capacity
        self.name = name
        self.best_known = best_known   # best known bins from a benchmark file, or None


class Result:
    """A packing (list of bins, each a list of item positions) plus run statistics."""

    def __init__(self, algorithm, bins, lower_bound):
        """Create a result; the solver fills in the run numbers."""
        self.algorithm = algorithm
        self.bins = bins
        self.lower_bound = lower_bound
        self.time_s = 0.0             # seconds
        self.peak_mem_mb = 0.0        # filled in by core/metrics.py
        self.iterations = 0           # search nodes (backtracking) or generations (GA/MA)
        self.proven_optimal = False
        self.status = "time_limit"    # "optimal", "time_limit" or "gen_limit"
        self.history = []             # how the best solution improved during the run

    def num_bins(self):
        """Number of bins used."""
        return len(self.bins)

    def gap(self):
        """Bins above the lower bound (0 = optimal)."""
        return len(self.bins) - self.lower_bound
