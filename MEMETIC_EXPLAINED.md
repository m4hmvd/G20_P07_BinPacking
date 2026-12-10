# Memetic algorithm (MA) — viva note

Written by Youssef Adel Harhira (258270). `src/algorithms/memetic.py` only:
the grouping GA in `genetic.py` with a dominance local search as its `improve`
step. Everything below is what the code actually does.

## The idea in 5 steps

1. **Start from valid packings.** A chromosome is a list of bins, each bin a
   list of item indices — so every candidate is always a legal packing.
2. **Run the GA as usual** (`genetic.solve`): tournament selection,
   bin-injection crossover, least-filled-bin mutation, elitism.
3. **Improve every child (and the whole initial population) with
   `local_search` before it joins the population** — that one hook is the
   whole difference between GA and MA.
4. **`local_search` empties the `b` least-filled bins**, then tries to swap
   their freed items into the remaining bins so those bins get *fuller* —
   a fuller bin "dominates" an emptier one, so the emptied bins may not
   need to reopen.
5. **Repack leftovers with FFD and repeat** for up to `i_max` rounds,
   stopping early when a round makes no swap. The search stops at the
   lower bound, the generation budget, or the time limit (the GA's rules).

## `swap_into`: take / give, with numbers

`swap_into(bin_items, free, sizes, capacity)` looks for one swap between a
single bin and the free list that makes **that bin fuller without
overfilling it**: `load < new_load <= capacity`. It tries, in order:

| try | `take` (items out of the bin) | `give` (items in from `free`) |
|-----|-------------------------------|-------------------------------|
| 1   | 2                             | 2                             |
| 2   | 2                             | 1                             |
| 3   | 1                             | 1                             |

### Worked example (2-for-1)

Capacity 10, `sizes = [5, 3, 9, 2]`, `bin_items = [0, 1]` (load `5+3 = 8`),
`free = [2, 3]`.

- **(2, 2) first:** take both bin items out (8), put both free items in
  (`9+2 = 11`): `new_load = 8 - 8 + 11 = 11 > 10` — rejected.
- **(2, 1) next:** take `[0, 1]` out (8), put item `2` (size 9) in:
  `new_load = 8 - 8 + 9 = 9`, and `8 < 9 <= 10` — **accepted**.
- Result: `bin_items = [2]` (load 9), `free = [3, 0, 1]`. Returns `True`;
  both lists are changed in place. `local_search` keeps calling it while
  it returns `True`, so one bin can be improved by several swaps in a row.

A 1-for-1 example: capacity 10, bin load 9 (sizes 6 and 3), free item of
size 4 → `9 - 3 + 4 = 10`, accepted, bin now exactly full.

## GA vs MA

| | GA (`genetic.solve`) | MA (`memetic.solve`) |
|---|---|---|
| `improve` hook | `None` — children enter the population untouched | `partial(local_search, b=…, i_max=…)` — every child is locally improved first |
| Where improvement happens | only by selection/crossover/mutation across generations | the same, **plus** a deterministic local search on every individual |
| Result label | `"GA"` | `"MA"` (`result.algorithm = "MA"` after the run) |
| Everything else | — | identical: same stopping rules, same `Result`, same defaults |

Because the *improved* packing is what enters the population, its
improvements are inherited by later generations — the acquired traits are
passed on (the Lamarckian flavour of a memetic algorithm).

## `b` and `i_max`

Both come from `params` (defaults in parentheses), bound once with
`functools.partial` so the GA's `improve(bins, sizes, capacity)` calls line up.

- **`b` (2)** — bins emptied per round, always the `b` *least-filled*.
  Bigger `b` frees more items to rearrange (more chances to drop a bin),
  but the free list grows and every `swap_into` tries more combinations.
- **`i_max` (3)** — rounds of empty → swap → FFD-repack. A round with no
  swap stops the search early, so `i_max` is a cap, not a quota.
  If `len(bins) <= b` there is nothing to empty, and the search stops.

## Typing

Full annotations, team types only — no `Any`, no behaviour change:

- `swap_into(bin_items: list[int], free: list[int], sizes: list[int], capacity: int) -> bool`
- `local_search(bins: list[list[int]], sizes: list[int], capacity: int, b: int = 2, i_max: int = 3) -> list[list[int]]`
- `solve(instance: Instance, params: dict | None, time_limit_s: float, seed: int | None = None, on_progress: Callable[..., None] | None = None) -> Result`

`Instance`/`Result` come from `core.instance`; `Callable` from
`collections.abc`; `dict | None` and `int | None` say exactly that `None`
is legal (no params / no seed / no progress callback). `partial` is typed
by inference, so `improve` is a `list[list[int]]` in, `list[list[int]]` out
— matching the hook `genetic.solve` calls.

## Three viva questions

**1. Why can `local_search` never use more bins than its input, or break
validity?**
It copies every bin first (`[x[:] for x in bins]`) so the input is never
mutated. Swaps only move items between lists and are accepted only when
`load < new_load <= capacity`, so no bin ever overfills and no item is
lost or duplicated. The emptied bins only reopen if a leftover item fits
nowhere — at most the `b` bins just emptied — so the count can drop or
stay, never grow.

**2. What does the MA gain over the GA, and what does it cost?**
The GA explores globally but its children can be locally sloppy. The MA
polishes every child with a cheap deterministic improvement, so the
population is made of locally-good packings and the search converges in
far fewer generations (on the brief example both reach 3 bins; the MA
gets there without wasting generations undoing fixable mistakes). Cost:
each improvement runs combination swaps, so a generation is slower —
`b`/`i_max` are the knobs that trade that time against quality.

**3. Why try (2,2), then (2,1), then (1,1) — and why only swaps that make
the bin *fuller*?**
Bigger exchanges can rearrange more at once (a 2-for-1 can replace two
small items with one big one and net-fill the bin), so they are tried
first; the smaller exchanges are fallbacks. "Fuller" is the dominance
idea: making a kept bin fuller is what lets the emptied bins stay closed.
A swap that merely shuffles sizes without filling the bin gains nothing
and could loop forever, so it is rejected by `load < new_load`.
