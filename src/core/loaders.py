"""Read bin packing instances from files or text, and make random instances.

Two formats are read (detected automatically):

1. BPPLIB, one instance per file (also data/examples):
       7      <- number of items
       8      <- bin capacity
       4      <- one item size per line, or "size count" (e.g. "4 3" = three items of size 4)

2. OR-Library, many instances per file (binpack1.txt ... binpack8.txt):
       20             <- number of instances
       u120_00        <- instance name
       150 120 48     <- capacity, number of items, best known number of bins
       42             <- one item size per line, then the next instance

The Falkenauer T sizes have one decimal (36.6, capacity 100.0). Adding decimals
is not exact on a computer, so every number is multiplied by 10 (366, 1000).
The number of bins does not change.
"""

import random
from pathlib import Path

from core.instance import Instance


def is_number(text):
    """True if text is a number like "42" or "36.6"."""
    try:
        float(text)
        return True
    except ValueError:
        return False


def to_whole_numbers(texts):
    """Turn number texts into ints, scaling by 10, 100, ... if any have decimals.

    Example: ["100.0", "36.6"] -> ([1000, 366], 10).
    """
    decimals = max(len(t.split(".")[1]) if "." in t else 0 for t in texts)
    scale = 10 ** decimals
    return [round(float(t) * scale) for t in texts], scale


def make_instance(capacity_text, size_texts, name, best_known=None):
    """Build an Instance from number texts, scaling decimals to whole numbers."""
    numbers, scale = to_whole_numbers([capacity_text] + size_texts)
    instance = Instance(numbers[1:], numbers[0], name, best_known)
    instance.scale = scale
    return instance


def parse_bpplib(lines, name):
    """One Instance from the lines of a BPPLIB file."""
    if len(lines) < 3 or not is_number(lines[0]) or not is_number(lines[1].split()[0]):
        raise ValueError("Expected: number of items, capacity, then one item size per line.")

    size_texts = []
    for number, line in enumerate(lines[2:], start=3):
        parts = line.split()
        if not is_number(parts[0]):
            raise ValueError(f"Line {number} is not a number: {line!r}")
        count = int(parts[1]) if len(parts) > 1 else 1
        size_texts += [parts[0]] * count

    expected = int(float(lines[0]))
    if len(size_texts) != expected:
        raise ValueError(f"The file says {expected} items but lists {len(size_texts)} sizes.")
    return make_instance(lines[1].split()[0], size_texts, name)


def parse_orlib(lines):
    """A list of Instances from the lines of an OR-Library file."""
    instances = []
    position = 1
    for _ in range(int(lines[0])):
        name = lines[position]
        header = lines[position + 1].split()          # capacity, items, best known
        n = int(header[1])
        best_known = int(header[2]) if len(header) > 2 else None
        size_texts = lines[position + 2: position + 2 + n]
        if len(size_texts) != n:
            raise ValueError(f"Instance {name} should have {n} sizes but the file ended early.")
        instances.append(make_instance(header[0], size_texts, name, best_known))
        position += 2 + n
    return instances


def parse_text(text, name="uploaded"):
    """A list of Instances from the text of an instance file (either format)."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) < 2:
        raise ValueError("The file is empty or too short to be an instance.")
    # In OR-Library files the second line is a name like "u120_00", not a number.
    if is_number(lines[0]) and not is_number(lines[1].split()[0]):
        return parse_orlib(lines)
    return [parse_bpplib(lines, name)]


def load_instances(path):
    """A list of Instances from a file (one for BPPLIB, many for OR-Library)."""
    path = Path(path)
    return parse_text(path.read_text(), path.stem)


def load_instance(path):
    """The first Instance in a file."""
    return load_instances(path)[0]


def save_bpplib(instance, path):
    """Write an Instance in BPPLIB format."""
    lines = [len(instance.sizes), instance.capacity] + instance.sizes
    Path(path).write_text("".join(f"{x}\n" for x in lines))


def random_instance(n, capacity, seed, min_size=1, max_size=None, name=None):
    """n random sizes in [min_size, max_size] (default max = capacity). Same seed, same instance."""
    max_size = capacity if max_size is None else max_size
    if n < 1:
        raise ValueError("The number of items must be at least 1.")
    if not 1 <= min_size <= max_size <= capacity:
        raise ValueError("Need 1 <= min size <= max size <= capacity.")
    rng = random.Random(seed)
    sizes = [rng.randint(min_size, max_size) for _ in range(n)]
    instance = Instance(sizes, capacity, name or f"random_n{n}_c{capacity}_s{seed}")
    instance.scale = 1
    return instance
