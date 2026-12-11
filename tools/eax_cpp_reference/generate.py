"""Record the children of the authors' C++ EAX for ``tests/data/eax_cpp_reference.json``.

The EAX of Pyevolve3 (``pyevolve/perturbations/permutation/assembly.py``) is a port of ``TCross`` in GA-EAX by Yuichi Nagata (<https://github.com/nagata-yuichi/GA-EAX>, MIT licence), the code of Nagata and Kobayashi (2013).
This script compiles GA-EAX with ``driver.cpp``, which runs EAX-Single with the greedy selection (``fFlagC = {1, 1}``) on random or 2-opt parents and records every ``rand()`` value the crossover draws.
``tests/test_crossovers_eax.py`` replays those values through the port's ``rand_randrange`` (``value % k`` for ``rand() % k``) and checks that it gives the same children.

Usage (needs g++):
    git clone https://github.com/nagata-yuichi/GA-EAX /path/to/GA-EAX
    python tools/eax_cpp_reference/generate.py /path/to/GA-EAX

The C++ code draws from the C library's ``rand()``, so another C library records other parents and draws; the file holds the values, so the test does not depend on it.
Recorded with the GA-EAX commit 015dfbe9f267230f78787bd244af393ffc018900 and glibc.
"""  # noqa: E501

import argparse
import json
import random
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parent.parent / "tests" / "data" / "eax_cpp_reference.json"
SOURCES = ("cross", "env", "evaluator", "indi", "rand", "kopt", "sort")

# name, points (clusters of cities: number, cities per cluster, spread, gap), seed of the points, seed of the C++ code,
# then per run: children, 2-opt parents, cases, kept (None: all, "fallback": those that join subtours with the random
# fallback)
INSTANCES = (
    ("r12", (1, 12, 1000, 0), 1, 1, ((30, 0, 6, None), (3, 0, 4, None))),
    ("r60", (1, 60, 1000, 0), 3, 3, ((30, 1, 5, None), (30, 0, 3, None))),
    ("c2x15", (2, 15, 100, 10000), 4, 4, ((30, 1, 5, None),)),
    ("c3x60", (3, 60, 300, 100000), 5, 11, ((30, 1, 60, "fallback"),)),
)


def points(clusters, per_cluster, spread, gap, seed):
    """Integer coordinates: ``clusters`` squares of ``per_cluster`` random cities, ``gap`` apart."""
    generator = random.Random(seed)
    return [
        (c * gap + generator.randint(0, spread), (c % 2) * gap + generator.randint(0, spread))
        for c in range(clusters)
        for _ in range(per_cluster)
    ]


def euc_2d(coords):
    """The C++ code's EUC_2D distances, ``(int)(sqrt(dx * dx + dy * dy) + 0.5)``."""
    return [[int(((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5 + 0.5) for bx, by in coords] for ax, ay in coords]


def build(ga_eax, workdir):
    """Compile GA-EAX's Normal version with the driver into ``workdir/drv``."""
    source = ga_eax / "GA_EAX_1.0" / "Normal"
    flags = ["-O2", "-w", "-include", str(HERE / "myrand.h"), f"-I{source}"]
    objects = []
    for name in SOURCES:
        objects.append(workdir / f"{name}.o")
        subprocess.run(["g++", *flags, "-c", str(source / f"{name}.cpp"), "-o", str(objects[-1])], check=True)
    objects.append(workdir / "driver.o")
    subprocess.run(["g++", *flags, "-c", str(HERE / "driver.cpp"), "-o", str(objects[-1])], check=True)
    objects.append(workdir / "recrand.o")
    subprocess.run(["g++", "-O2", "-c", str(HERE / "recrand.cpp"), "-o", str(objects[-1])], check=True)
    subprocess.run(["g++", "-o", str(workdir / "drv"), *map(str, objects), "-lm"], check=True)
    return workdir / "drv"


def uses_fallback(case, matrix):
    """Whether the port joins a subtour with the random fallback (no other subtour among the 50 nearest cities)."""
    from pyevolve.perturbations.permutation import assembly  # noqa: PLC0415 - only to choose the cases

    inside = [False]
    drawn = [0]
    join = assembly._join_subtours

    def joining(*args):
        inside[0] = True
        try:
            return join(*args)
        finally:
            inside[0] = False

    values = list(case["rand"])

    def draw(k):
        drawn[0] += inside[0]
        return values.pop(0) % k

    near = assembly._near_cities(matrix)
    with patch.object(assembly, "rand_randrange", side_effect=draw), patch.object(assembly, "_join_subtours", joining):
        assembly._eax_child(case["a"], case["b"], matrix, near, case["children"])
    return drawn[0] > 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("ga_eax", type=Path, help="a checkout of https://github.com/nagata-yuichi/GA-EAX")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    options = parser.parse_args()
    instances = []
    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp)
        driver = build(options.ga_eax, workdir)
        for name, (clusters, per_cluster, spread, gap), seed, cpp_seed, runs in INSTANCES:
            coords = points(clusters, per_cluster, spread, gap, seed)
            matrix = euc_2d(coords)
            tsp = workdir / f"{name}.tsp"
            lines = [f"NAME : {name}", f"DIMENSION : {len(coords)}", "EDGE_WEIGHT_TYPE : EUC_2D", "NODE_COORD_SECTION"]
            lines += [f"{i + 1} {x} {y}" for i, (x, y) in enumerate(coords)]
            tsp.write_text("\n".join([*lines, "EOF", ""]))
            cases = []
            for children, two_opt, count, kept in runs:
                result = subprocess.run(
                    [str(driver), str(tsp), str(cpp_seed), str(children), str(two_opt), str(count)],
                    check=True, capture_output=True, text=True,
                )
                output = result.stdout.splitlines()
                assert json.loads(output[-1][len("MATRIX "):]) == matrix, "the C++ distances differ"
                for line in output[:-1]:
                    case = json.loads(line)
                    case["children"] = case.pop("kids")
                    case["two_opt"] = bool(two_opt)
                    if kept is None or uses_fallback(case, matrix):
                        cases.append(case)
            instances.append({"name": name, "coords": coords, "cases": cases})
    commit = subprocess.run(
        ["git", "-C", str(options.ga_eax), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip()
    source = f"https://github.com/nagata-yuichi/GA-EAX commit {commit}, tools/eax_cpp_reference/generate.py"
    options.output.write_text(json.dumps({"source": source, "instances": instances}) + "\n")
    print(f"wrote {sum(len(i['cases']) for i in instances)} cases to {options.output}")


if __name__ == "__main__":
    main()
