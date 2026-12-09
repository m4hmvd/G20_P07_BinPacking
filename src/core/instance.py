"""The two shared data types: a problem (Instance) and an answer (Result)."""


class Instance:
    """One bin packing problem: the item sizes and the bin capacity."""

    def __init__(self, sizes, capacity, name="unnamed"):
        """Save the problem data and check that it makes sense."""
        if capacity <= 0:
            raise ValueError("Bin capacity must be a positive number.")
        if len(sizes) == 0:
            raise ValueError("Enter at least one item.")
        for size in sizes:
            if size <= 0:
                raise ValueError(f"Item size {size} is not positive.")
            if size > capacity:
                raise ValueError(
                    f"Item size {size} is bigger than the bin capacity {capacity}."
                )
        self.sizes = sizes
        self.capacity = capacity
        self.name = name


class Result:
    """The answer a solver returns, plus numbers that describe the run."""

    def __init__(self, algorithm, bins, lower_bound):
        """Create a result; the solver fills in the other numbers while it runs."""
        self.algorithm = algorithm
        self.bins = bins
        self.lower_bound = lower_bound
        self.time_s = 0.0
        self.peak_mem_mb = 0.0
        self.iterations = 0
        self.proven_optimal = False
        self.status = "time_limit"
        self.history = []

    def num_bins(self):
        """Return how many bins this packing uses."""
        return len(self.bins)
