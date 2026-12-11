"""Golden-output tests for the TSP permutation crossovers.

``tests/data/tsp_crossover_golden.json`` holds the children the crossovers produced for seeded random parents (5-30 cities): the first 12 crossovers before they were rewritten for speed (ERX re-recorded when its edge table and choice rule were fixed, OX2 and POS when their positions became one coin per position, GX when it took a random city where both next cities were placed, EPMX's count=1 cases when it stopped returning a brother for them), the other 7 as recorded in version 0.8 (CSOX re-recorded when its cut points were made to follow the paper, OX6 and TPX when their segment could include the last position, MPX when its segment length was made to follow the paper, SRX when it was rewritten to follow the paper, PropMC when it was made to follow the paper), and CX1, CSRX, ICX, CX2, UPMX, PPX, UPPX, PBX, DPX, GSX, UHX, EAX and GPX2 as added later.
Every case reseeds ``random`` before the call, so a faster implementation must give exactly the same children with exactly the same random draws.
"""  # noqa: E501

import json
import random
from pathlib import Path
from unittest import TestCase

from pyevolve.planning.tsp_helper import PERMUTATION_CROSSOVERS
from pyevolve.representations.G1DList import G1DList

GOLDEN_FILE = Path(__file__).parent / "data" / "tsp_crossover_golden.json"


def distance_matrix(size):
    """A seeded random Euclidean distance matrix for ``size`` cities."""
    generator = random.Random(size)
    points = [(generator.random(), generator.random()) for _ in range(size)]
    return [[((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5 for bx, by in points] for ax, ay in points]


def run_case(name, size, seed, count):
    """Run one crossover on seeded parents; return ``[sister list or None, brother list or None]``."""
    generator = random.Random(seed)
    matrix = distance_matrix(size)
    mom, dad = G1DList(size), G1DList(size)
    mom.setInternalList(generator.sample(range(size), size))
    dad.setInternalList(generator.sample(range(size), size))
    mom.setParams(distance_matrix_list=matrix)
    dad.setParams(distance_matrix_list=matrix)
    random.seed(seed)
    children = PERMUTATION_CROSSOVERS[name](None, mom=mom, dad=dad, count=count)
    return [None if child is None else list(child.getInternalList()) for child in children]


def golden_cases():
    """The cases of the golden file: every crossover, 5-30 cities, count 2 (and count 1 except for SCX)."""
    cases = []
    for name in PERMUTATION_CROSSOVERS:
        for index in range(16):
            size = 5 + (index * 7) % 26
            count = 1 if index % 5 == 4 and name != "SCX" else 2  # SCX needs count 2
            cases.append({"name": name, "size": size, "seed": 1000 + index, "count": count})
    return cases


class TspCrossoverGoldenTestCase(TestCase):
    def test_children_match_golden_outputs(self):
        cases = json.loads(GOLDEN_FILE.read_text())
        self.assertEqual(len(cases), len(golden_cases()))
        for case in cases:
            with self.subTest(name=case["name"], size=case["size"], seed=case["seed"], count=case["count"]):
                self.assertEqual(run_case(case["name"], case["size"], case["seed"], case["count"]), case["children"])
