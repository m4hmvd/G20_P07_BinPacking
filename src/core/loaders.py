"""Read bin packing instances from files, and make random instances.

Two file formats are supported.

1. BPPLIB format (one instance per file), also used for data/examples:
       7          <- number of items n
       8          <- bin capacity C
       4          <- then one item size per line ...
       3
       ...
   Some BPPLIB files write "size count" on each line instead (e.g. "4 3" means
   three items of size 4). That is supported too.

2. OR-Library format (many instances in one file, e.g. binpack1.txt):
       20                  <- number of instances P in the file
        u120_00            <- name of the first instance
        150 120 48         <- capacity, number of items, best known number of bins
       42                  <- then one item size per line ...
       ...
        u120_01            <- the next instance starts here
       ...

The Falkenauer T instances use sizes with one decimal place (e.g. 36.6) and
capacity 100.0. Adding up decimals on a computer is not exact
(0.1 + 0.2 = 0.30000000000000004), which could make a perfectly full bin look
over capacity. So we multiply every number by 10 (36.6 -> 366, 100.0 -> 1000)
and keep whole numbers. The answer (number of bins) does not change.
"""

import random
from pathlib import Path

from core.instance import Instance


def is_number(text):
    """Return True if text is a number like "42" or "36.6"."""
    try:
        float(text)
        return True
    except ValueError:
        return False


def count_decimals(text):
    """Return how many digits come after the decimal point, e.g. "36.6" -> 1, "42" -> 0."""
    if "." in text:
        return len(text.split(".")[1])
    return 0


def to_whole_numbers(texts):
    """Turn number texts into whole numbers, scaling by 10, 100, ... if any have decimals.

    Returns (list of ints, scale). Example: ["36.6", "100.0"] -> ([366, 1000], 10).
    "100.0" counts as having one decimal place, so the capacity is scaled with the sizes.
    """
    most_decimals = 0
    for text in texts:
        most_decimals = max(most_decimals, count_decimals(text))
    scale = 10 ** most_decimals
    numbers = [round(float(text) * scale) for text in texts]
    return numbers, scale


def read_lines(path):
    """Return the non-empty lines of a text file, with spaces trimmed off."""
    with open(path) as file:
        lines = [line.strip() for line in file]
    return [line for line in lines if line != ""]


def parse_bpplib(lines, name):
    """Build one Instance from the lines of a BPPLIB-format file."""
    if len(lines) < 3:
        raise ValueError("The file is too short: it needs n, the capacity, and the item sizes.")
    if not is_number(lines[0]) or not is_number(lines[1]):
        raise ValueError("The first two lines must be the number of items and the bin capacity.")

    num_items = int(float(lines[0]))
    capacity_text = lines[1].split()[0]

    # Read the item sizes. A line is either "size" or "size count".
    size_texts = []
    for line_number in range(2, len(lines)):
        parts = lines[line_number].split()
        if not is_number(parts[0]):
            raise ValueError(f"Line {line_number + 1} is not a number: {lines[line_number]!r}")
        if len(parts) == 1:
            size_texts.append(parts[0])
        else:
            count = int(parts[1])
            for _ in range(count):
                size_texts.append(parts[0])

    if len(size_texts) != num_items:
        raise ValueError(f"The file says {num_items} items but lists {len(size_texts)} sizes.")

    numbers, scale = to_whole_numbers([capacity_text] + size_texts)
    instance = Instance(numbers[1:], numbers[0], name)
    instance.scale = scale
    instance.best_known = None
    return instance


def parse_orlib(lines):
    """Build a list of Instances from the lines of an OR-Library file (binpack1.txt ...)."""
    count = int(lines[0])
    instances = []
    position = 1   # the line we are reading now

    for _ in range(count):
        name = lines[position]
        header = lines[position + 1].split()   # capacity, number of items, best known
        capacity_text = header[0]
        num_items = int(header[1])
        best_known = int(header[2]) if len(header) > 2 else None
        size_texts = lines[position + 2: position + 2 + num_items]
        if len(size_texts) != num_items:
            raise ValueError(f"Instance {name} should have {num_items} sizes but the file ended early.")

        numbers, scale = to_whole_numbers([capacity_text] + size_texts)
        instance = Instance(numbers[1:], numbers[0], name)
        instance.scale = scale
        instance.best_known = best_known
        instances.append(instance)
        position = position + 2 + num_items

    return instances


def load_instances(path):
    """Read a file and return a LIST of Instances (one for BPPLIB files, many for OR-Library).

    The format is detected automatically: in OR-Library files the second line
    is an instance name (like "u120_00"), not a number.
    Raises ValueError with a readable message if the file cannot be read.
    """
    path = Path(path)
    lines = read_lines(path)
    if len(lines) < 2:
        raise ValueError(f"{path.name} is empty or too short to be an instance file.")
    if is_number(lines[0]) and not is_number(lines[1].split()[0]):
        return parse_orlib(lines)
    return [parse_bpplib(lines, path.stem)]


def load_instance(path):
    """Read a file and return its FIRST Instance (handy for one-instance files)."""
    return load_instances(path)[0]


def save_bpplib(instance, path):
    """Write an Instance to a file in BPPLIB format (n, capacity, then one size per line)."""
    with open(path, "w") as file:
        file.write(f"{len(instance.sizes)}\n")
        file.write(f"{instance.capacity}\n")
        for size in instance.sizes:
            file.write(f"{size}\n")


def random_instance(n, capacity, seed, min_size=1, max_size=None, name=None):
    """Return an Instance with n random whole-number sizes between min_size and max_size.

    The same seed always gives the same instance, so experiments can be repeated.
    max_size defaults to the capacity.
    The team's experiments use capacity 150 with sizes 20 to 100.
    """
    if max_size is None:
        max_size = capacity
    if n < 1:
        raise ValueError("The number of items must be at least 1.")
    if min_size < 1 or min_size > max_size:
        raise ValueError("The smallest size must be at least 1 and not more than the largest size.")
    if max_size > capacity:
        raise ValueError("The largest size cannot be bigger than the bin capacity.")

    rng = random.Random(seed)
    sizes = [rng.randint(min_size, max_size) for _ in range(n)]
    if name is None:
        name = f"random_n{n}_c{capacity}_s{seed}"
    instance = Instance(sizes, capacity, name)
    instance.scale = 1
    instance.best_known = None
    return instance
