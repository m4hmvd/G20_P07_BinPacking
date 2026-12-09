"""Grouping genetic algorithm for the bin packing problem.

Written by Yousef Mohiey (248679).

A chromosome is a list of bins, and each bin is a list of item positions.
Every chromosome is therefore a valid packing. The GA uses tournament
selection, bin-injection crossover, least-filled-bin mutation and elitism.
The memetic algorithm reuses this module through the ``improve`` parameter.
"""

import random
import time

from core.heuristics import first_fit, first_fit_decreasing
from core.instance import Result


def lower_bound(sizes, capacity):
    """Return the simple lower bound: ceil(total size / capacity)."""
    return (sum(sizes) + capacity - 1) // capacity


def fitness(bins, sizes, capacity):
    """Fewer bins is best; fuller bins win ties."""
    # The first term makes fewer bins win; the second rewards full bins.
    total = 0.0
    for b in bins:
        load = 0
        for item in b:
            load += sizes[item]
        total += (load / capacity) ** 2
    return 1 / len(bins) + total / len(bins) / 100


def random_packing(sizes, capacity, rng):
    """Shuffle the items and use first fit."""
    order = list(range(len(sizes)))
    rng.shuffle(order)
    return first_fit(sizes, capacity, order)


def pick(population, sizes, capacity, rng):
    """Tournament selection of size 2."""
    a = rng.choice(population)
    b = rng.choice(population)
    if fitness(a, sizes, capacity) >= fitness(b, sizes, capacity):
        return a
    return b


def crossover(parent1, parent2, rng):
    """Copy parent 1 and inject whole bins from parent 2."""
    child = [b[:] for b in parent1]
    for b in parent2:
        if rng.random() < 0.5:
            # Inject a whole bin and remove duplicate items from old bins.
            for item in b:
                for cb in child:
                    if item in cb:
                        cb.remove(item)
                        break
            child.append(b[:])
    return [b for b in child if b]


def mutate(bins, sizes, capacity):
    """Empty the least-filled bin and reinsert with first fit."""
    bins = [b[:] for b in bins]
    if len(bins) <= 1:
        return bins
    smallest = min(bins, key=lambda b: sum(sizes[i] for i in b))
    bins.remove(smallest)
    for item in sorted(smallest, key=lambda i: sizes[i], reverse=True):
        placed = False
        for b in bins:
            if sum(sizes[i] for i in b) + sizes[item] <= capacity:
                b.append(item)
                placed = True
                break
        if not placed:
            bins.append([item])
    return bins


def solve(sizes, capacity, population_size=20, generations=100,
          time_limit=None, seed=None, on_progress=None, improve=None,
          crossover_rate=0.9, mutation_rate=0.3):
    """Run the genetic algorithm and return a Result object."""
    rng = random.Random(seed)
    start = time.perf_counter()
    low = lower_bound(sizes, capacity)
    # One FFD packing plus random first-fit packings.
    population = [first_fit_decreasing(sizes, capacity)]
    for _ in range(population_size - 1):
        population.append(random_packing(sizes, capacity, rng))
    # The MA improves every starting packing with local search.
    if improve is not None:
        population = [improve(p, sizes, capacity) for p in population]

    def score(packing):
        return fitness(packing, sizes, capacity)

    population.sort(key=score, reverse=True)
    best = [b[:] for b in population[0]]
    history = [(0.0, len(best), score(best))]
    done = 0
    stopped = False
    for gen in range(generations):
        # Stop at the lower bound or the time limit.
        if time_limit is not None and time.perf_counter() - start > time_limit:
            stopped = True
            break
        if len(best) == low:
            break
        # Elitism: keep the two best packings unchanged.
        new_population = [b[:] for b in population[:2]]
        while len(new_population) < population_size:
            p1 = pick(population, sizes, capacity, rng)
            p2 = pick(population, sizes, capacity, rng)
            if rng.random() < crossover_rate:
                child = crossover(p1, p2, rng)
            else:
                child = [b[:] for b in p1]
            if rng.random() < mutation_rate:
                child = mutate(child, sizes, capacity)
            if improve is not None:
                child = improve(child, sizes, capacity)
            new_population.append(child)
        population = new_population
        population.sort(key=score, reverse=True)
        best = [b[:] for b in population[0]]
        history.append((time.perf_counter() - start, len(best), score(best)))
        done = gen + 1
        if on_progress is not None:
            on_progress({"generation": done, "best_bins": len(best),
                         "best_fitness": score(best), "bins": best})

    result = Result("GA", best, low)
    result.time_s = time.perf_counter() - start
    result.iterations = done
    result.proven_optimal = len(best) == low
    if result.proven_optimal:
        result.status = "optimal"
    elif stopped:
        result.status = "time_limit"
    else:
        result.status = "gen_limit"
    result.history = history
    return result
