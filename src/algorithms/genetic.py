"""Grouping genetic algorithm (GA) for bin packing.

Written by Yousef Mohiey (248679).

A chromosome is a list of bins and each bin is a list of item positions,
so every chromosome is a valid packing. The GA uses tournament selection,
bin-injection crossover (BPCX), least-filled-bins mutation and elitism. The memetic
algorithm reuses solve() and passes its local search as `improve`.
"""

import random
import time

from core.bounds import lower_bound
from core.heuristics import first_fit, first_fit_decreasing
from core.instance import Result

ELITE = 2   # best packings copied unchanged into the next generation


def fitness(bins, sizes, capacity):
    """Falkenauer's fitness: the mean of (bin load / capacity) squared; 1 only if every bin is full."""
    return sum((sum(sizes[i] for i in b) / capacity) ** 2 for b in bins) / len(bins)


def reinsert(bins, items, sizes, capacity):
    """Put the items back biggest first, each into the first bin with room (FFD)."""
    for item in sorted(items, key=lambda i: sizes[i], reverse=True):
        for b in bins:
            if sum(sizes[i] for i in b) + sizes[item] <= capacity:
                b.append(item)
                break
        else:
            bins.append([item])
    return bins


def random_packing(sizes, capacity, rng):
    """First Fit on a random item order."""
    order = list(range(len(sizes)))
    rng.shuffle(order)
    return first_fit(sizes, capacity, order)


def pick(population, scores, rng):
    """Tournament selection of size 2: the fitter of two random packings."""
    a, b = rng.choice(population), rng.choice(population)
    return a if scores[id(a)] >= scores[id(b)] else b


def crossover(parent1, parent2, rng, sizes, capacity):
    """Inject about half of parent 2's bins into parent 1, delete the parent-1 bins
    that now hold a duplicate item, and put their other items back with FFD."""
    injected = [b[:] for b in parent2 if rng.random() < 0.5]
    taken = {i for b in injected for i in b}
    kept = [b[:] for b in parent1 if taken.isdisjoint(b)]
    freed = [i for b in parent1 if not taken.isdisjoint(b) for i in b if i not in taken]
    return reinsert(kept + injected, freed, sizes, capacity)


def mutate(bins, sizes, capacity, k=2):
    """Empty the k least-filled bins and put their items back with FFD."""
    bins = sorted((b[:] for b in bins), key=lambda b: sum(sizes[i] for i in b))
    if len(bins) <= k:
        return bins
    return reinsert(bins[k:], [i for b in bins[:k] for i in b], sizes, capacity)


def solve(instance, params, time_limit_s, seed=None, on_progress=None, improve=None):
    """Run the GA and return a Result.

    params      -- {"population", "max_generations", "crossover_rate", "mutation_rate"};
                   missing keys use the defaults 20, 100, 0.9, 0.3
    on_progress -- called after each generation with
                   {"generation", "best_bins", "best_fitness", "bins"}
    improve     -- optional local search improve(bins, sizes, capacity) (memetic step)
    """
    params = params or {}
    population_size = int(params.get("population", 20))
    generations = int(params.get("max_generations", 100))
    crossover_rate = float(params.get("crossover_rate", 0.9))
    mutation_rate = float(params.get("mutation_rate", 0.3))

    sizes, capacity = instance.sizes, instance.capacity
    rng = random.Random(seed)
    start = time.perf_counter()
    low = lower_bound(sizes, capacity)

    def score(packing):
        return fitness(packing, sizes, capacity)

    # One FFD packing plus random First Fit packings; the MA improves them all.
    population = [first_fit_decreasing(sizes, capacity)]
    population += [random_packing(sizes, capacity, rng) for _ in range(population_size - 1)]
    if improve is not None:
        population = [improve(p, sizes, capacity) for p in population]
    population.sort(key=score, reverse=True)

    best = population[0]
    history = [(0.0, len(best), score(best))]
    done = 0
    timed_out = False
    for generation in range(1, generations + 1):
        if len(best) == low:                                 # proven optimal
            break
        if time.perf_counter() - start > time_limit_s:
            timed_out = True
            break

        scores = {id(p): score(p) for p in population}       # score each packing once
        next_population = [[b[:] for b in p] for p in population[:ELITE]]
        while len(next_population) < population_size:
            p1, p2 = pick(population, scores, rng), pick(population, scores, rng)
            child = crossover(p1, p2, rng, sizes, capacity) if rng.random() < crossover_rate else [b[:] for b in p1]
            if rng.random() < mutation_rate:
                child = mutate(child, sizes, capacity)
            if improve is not None:
                child = improve(child, sizes, capacity)
            next_population.append(child)

        population = sorted(next_population, key=score, reverse=True)
        best = population[0]
        done = generation
        history.append((time.perf_counter() - start, len(best), score(best)))
        if on_progress is not None:
            on_progress({"generation": done, "best_bins": len(best),
                         "best_fitness": score(best), "bins": best})

    result = Result("GA", [b[:] for b in best], low)
    result.time_s = time.perf_counter() - start
    result.iterations = done
    result.history = history
    result.proven_optimal = len(best) == low
    result.status = "optimal" if result.proven_optimal else ("time_limit" if timed_out else "gen_limit")
    return result
