"""Record the children of the authors' GPX2 code for ``tests/data/gpx2_cpp_reference.json``.

The GPX2 of Pyevolve3 (``pyevolve/perturbations/permutation/partition.py``) is written from the paper of Tinós, Whitley and Ochoa (2020).
Their code (<https://github.com/rtinos/gpx2>) is GPL-licensed, so it is not ported, nor part of Pyevolve3: this script compiles a local clone of it with ``driver.cpp`` and only runs its function ``gpx()`` as a black box, on 2-opt local optima and on tours that differ by short reversals.
``tests/test_crossovers_gpx2.py`` checks that the Python sister is as short as the C++ child, except in the cases where they were recorded to differ; there it checks the recorded length of the Python sister.

Usage (needs g++):
    git clone https://github.com/rtinos/gpx2 /path/to/gpx2
    python tools/gpx2_cpp_reference/generate.py /path/to/gpx2

Recorded with the gpx2 commit 73f7f73884bba0ec4065eadc44a785f9b2f04241; it calls ``gpx(blue, red, offspring)`` with mom as blue and dad as red, so its fusion type 1 runs three times (``gpx2_fusions=3``).
"""  # noqa: E501

import argparse
import json
import random
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parent.parent / "tests" / "data" / "gpx2_cpp_reference.json"
SOURCES = ("file_man", "global", "gpx", "util_functions")
# the fusion rounds of the C++ code (three calls of candidate->fusion)
CPP_FUSIONS = 3

# name, cities, seed, kind of parents ("2-opt": two 2-opt local optima from random tours;
# "reversals": a 2-opt tour with k short reversals, for every k of the list), cases
INSTANCES = (
    ("r30", 30, 1, "2-opt", 16),
    ("r60", 60, 2, "2-opt", 12),
    ("r120", 120, 3, "2-opt", 8),
    ("p300", 300, 4, "reversals", (5, 20, 60, 150, 10, 40)),
)


def euc_2d(coords):
    """EUC_2D distances of TSPLIB, ``(int)(sqrt(dx * dx + dy * dy) + 0.5)``."""
    return [[int(((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5 + 0.5) for bx, by in coords] for ax, ay in coords]


def two_opt(tour, matrix):
    """The first improvement 2-opt local optimum from ``tour``."""
    tour = list(tour)
    size = len(tour)
    improved = True
    while improved:
        improved = False
        for i in range(size - 1):
            for j in range(i + 2, size if i else size - 1):
                a, b, c, d = tour[i], tour[i + 1], tour[j], tour[(j + 1) % size]
                if matrix[a][c] + matrix[b][d] < matrix[a][b] + matrix[c][d]:
                    tour[i + 1:j + 1] = reversed(tour[i + 1:j + 1])
                    improved = True
    return tour


def parents(size, matrix, generator, kind, cases):
    """The pairs of parents of an instance."""
    if kind == "2-opt":
        pairs = []
        for _ in range(cases):
            pair = []
            for _ in range(2):
                tour = list(range(size))
                generator.shuffle(tour)
                pair.append(two_opt(tour, matrix))
            pairs.append(tuple(pair))
        return pairs
    base = two_opt(generator.sample(range(size), size), matrix)
    pairs = []
    for count in cases:
        pair = []
        for _ in range(2):
            tour = list(base)
            for _ in range(count):
                start = generator.randrange(size - 12)
                end = start + generator.randrange(3, 12)
                tour[start:end] = reversed(tour[start:end])
            pair.append(tour)
        pairs.append(tuple(pair))
    return pairs


def build(gpx2, workdir):
    """Compile the GPX2 code with the driver into ``workdir/drv``."""
    flags = ["-std=c++11", "-O2", "-w", f"-I{gpx2}"]
    files = [str(HERE / "driver.cpp")] + [str(gpx2 / f"{name}.cpp") for name in SOURCES]
    subprocess.run(["g++", *flags, "-o", str(workdir / "drv"), *files], check=True)
    return workdir / "drv"


def run(drv, matrix, pairs):
    """The C++ children of ``pairs``, ``(length, child)``."""
    lines = [str(len(matrix)), *(" ".join(map(str, row)) for row in matrix), str(len(pairs))]
    for mom, dad in pairs:
        lines.extend((" ".join(map(str, mom)), " ".join(map(str, dad))))
    result = subprocess.run([str(drv)], input="\n".join(lines) + "\n", capture_output=True, text=True, check=True)
    children = []
    for line in result.stdout.splitlines():
        if line.startswith("RESULT "):
            values = [int(value) for value in line.split()[1:]]
            children.append((values[0], values[1:]))
    if len(children) != len(pairs):
        raise RuntimeError(f"expected {len(pairs)} children, got {len(children)}")
    return children


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("gpx2", type=Path, help="a clone of https://github.com/rtinos/gpx2")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    options = parser.parse_args()

    from pyevolve.perturbations.permutation.partition import (  # noqa: PLC0415 - only to record the differences
        GPX2_DEFAULT_SCANS,
        _gpx2,
    )

    instances = []
    equal = total = 0
    with tempfile.TemporaryDirectory() as workdir:
        drv = build(options.gpx2.resolve(), Path(workdir))
        for name, size, seed, kind, cases in INSTANCES:
            generator = random.Random(seed)
            coords = [(generator.randint(0, 1000), generator.randint(0, 1000)) for _ in range(size)]
            matrix = euc_2d(coords)
            pairs = parents(size, matrix, generator, kind, cases)
            records = []
            for (mom, dad), (length, child) in zip(pairs, run(drv, matrix, pairs)):
                record = {"a": mom, "b": dad, "length": length, "child": child}
                sister = (_gpx2(mom, dad, matrix, CPP_FUSIONS, GPX2_DEFAULT_SCANS) or [mom])[0]
                python_length = sum(matrix[sister[i - 1]][sister[i]] for i in range(size))
                if python_length != length:
                    record["python_length"] = python_length
                else:
                    equal += 1
                total += 1
                records.append(record)
            instances.append({"name": name, "coords": coords, "cases": records})
    reference = {"fusions": CPP_FUSIONS, "instances": instances}
    options.output.write_text(json.dumps(reference, separators=(",", ":")) + "\n")
    print(f"{options.output}: {total} cases, the Python sister as short as the C++ child in {equal}")


if __name__ == "__main__":
    main()
