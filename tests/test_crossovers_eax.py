"""Tests of the edge assembly crossover EAX, a port of the authors' C++ code (GA-EAX, Nagata and Kobayashi 2013).

``tests/data/eax_cpp_reference.json`` holds parents, the ``rand()`` values the C++ ``TCross`` drew and the child it made (``tools/eax_cpp_reference/generate.py``); the port must give the same child from the same draws.
"""  # noqa: E501

import json
import random
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from pyevolve.perturbations.permutation import assembly
from pyevolve.perturbations.permutation.assembly import G1DListCrossoverEAX
from pyevolve.representations.G1DList import G1DList

REFERENCE_FILE = Path(__file__).parent / "data" / "eax_cpp_reference.json"


def _euc_2d(coords):
    return [[int(((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5 + 0.5) for bx, by in coords] for ax, ay in coords]


def _edges(tour):
    return {frozenset((tour[i - 1], tour[i])) for i in range(len(tour))}


def _length(tour, matrix):
    return sum(matrix[tour[i - 1]][tour[i]] for i in range(len(tour)))


def _parents(mom_list, dad_list, matrix, **params):
    parents = []
    for tour in (mom_list, dad_list):
        genome = G1DList(len(tour))
        genome.genomeList = list(tour)
        genome.setParams(distance_matrix_list=matrix, **params)
        parents.append(genome)
    return parents


def _random_instance(seed, size):
    generator = random.Random(seed)
    coords = [(generator.randint(0, 1000), generator.randint(0, 1000)) for _ in range(size)]
    return _euc_2d(coords), generator.sample(range(size), size), generator.sample(range(size), size)


class EAXCppReferenceTestCase(TestCase):
    def test_children_of_the_cpp_code(self):
        reference = json.loads(REFERENCE_FILE.read_text())
        count = 0
        for instance in reference["instances"]:
            matrix = _euc_2d(instance["coords"])
            near = assembly._near_cities(matrix)
            for number, case in enumerate(instance["cases"]):
                with self.subTest(instance=instance["name"], case=number):
                    values = list(case["rand"])
                    with patch.object(assembly, "rand_randrange", side_effect=lambda k: values.pop(0) % k):
                        child = assembly._eax_child(case["a"], case["b"], matrix, near, case["children"])
                    self.assertEqual(_edges(child), _edges(case["child"]))
                    self.assertEqual(_length(child, matrix), case["length"])
                    self.assertEqual(values, [], "the port drew fewer random numbers than the C++ code")
                    count += 1
        self.assertGreaterEqual(count, 20)


class EAXTestCase(TestCase):
    def test_needs_a_distance_matrix(self):
        mom, dad = G1DList(5), G1DList(5)
        mom.genomeList, dad.genomeList = [0, 1, 2, 3, 4], [4, 2, 0, 3, 1]
        with self.assertRaises(ValueError):
            G1DListCrossoverEAX(None, mom=mom, dad=dad, count=2)

    def test_tours_over_other_cities_are_relabelled(self):
        # cities 2, 5, 6, ... of a larger matrix give the children of the cities 0 to n - 1 of their own matrix
        matrix, mom_list, dad_list = _random_instance(1, 30)
        cities = sorted(random.Random(1).sample(range(30), 12))
        small = [[matrix[a][b] for b in cities] for a in cities]
        small_mom, small_dad = random.Random(2).sample(range(12), 12), random.Random(3).sample(range(12), 12)
        mom, dad = _parents([cities[i] for i in small_mom], [cities[i] for i in small_dad], matrix)
        random.seed(4)
        sister, brother = G1DListCrossoverEAX(None, mom=mom, dad=dad, count=2)
        mom, dad = _parents(small_mom, small_dad, small)
        random.seed(4)
        small_sister, small_brother = G1DListCrossoverEAX(None, mom=mom, dad=dad, count=2)
        self.assertEqual(sister.genomeList, [cities[i] for i in small_sister.genomeList])
        self.assertEqual(brother.genomeList, [cities[i] for i in small_brother.genomeList])

    def test_eax_children_must_be_positive(self):
        matrix, mom_list, dad_list = _random_instance(1, 8)
        for children in (0, -1, 2.5, "3"):
            with self.subTest(children=children):
                mom, dad = _parents(mom_list, dad_list, matrix, eax_children=children)
                with self.assertRaises(ValueError):
                    G1DListCrossoverEAX(None, mom=mom, dad=dad, count=2)

    def test_parents_with_the_same_edges_give_copies(self):
        matrix, mom_list, _ = _random_instance(2, 12)
        dad_list = list(reversed(mom_list[3:] + mom_list[:3]))
        mom, dad = _parents(mom_list, dad_list, matrix)
        # the walk still draws its random numbers, as in the C++ code, but finds only cycles of two cities
        random.seed(2)
        sister, brother = G1DListCrossoverEAX(None, mom=mom, dad=dad, count=2)
        self.assertEqual(sister.genomeList, mom_list)
        self.assertEqual(brother.genomeList, dad_list)

    def test_child_is_never_longer_than_its_first_parent(self):
        # the greedy selection keeps a child only if it is shorter than A (mom for the sister, dad for the brother)
        improved = 0
        for seed in range(40):
            matrix, mom_list, dad_list = _random_instance(seed, 5 + seed % 30)
            mom, dad = _parents(mom_list, dad_list, matrix)
            random.seed(seed)
            sister, brother = G1DListCrossoverEAX(None, mom=mom, dad=dad, count=2)
            with self.subTest(seed=seed):
                self.assertLessEqual(_length(sister.genomeList, matrix), _length(mom_list, matrix))
                self.assertLessEqual(_length(brother.genomeList, matrix), _length(dad_list, matrix))
                self.assertEqual(sister.genomeList[0], mom_list[0])
                self.assertEqual(brother.genomeList[0], dad_list[0])
            improved += sister.genomeList != mom_list
        self.assertGreater(improved, 30)

    def test_more_children_give_a_shorter_or_equal_child_on_the_same_cycles(self):
        # with one child, the child is A with the first AB-cycle tried; with more, the best of more children
        matrix, mom_list, dad_list = _random_instance(7, 40)
        lengths = []
        for children in (1, 30):
            mom, dad = _parents(mom_list, dad_list, matrix, eax_children=children)
            random.seed(3)
            sister, _ = G1DListCrossoverEAX(None, mom=mom, dad=dad, count=1)
            lengths.append(_length(sister.genomeList, matrix))
        self.assertLessEqual(lengths[1], lengths[0])

    def test_near_cities_prefer_the_higher_number_on_ties(self):
        # TEvaluator::SetInstance keeps the last of the cities at the same distance it scans, the highest number
        matrix = [[0, 1, 1, 2], [1, 0, 2, 2], [1, 2, 0, 1], [2, 2, 1, 0]]
        self.assertEqual(assembly._near_cities(matrix), [[2, 1, 3], [0, 3, 2], [3, 0, 1], [2, 1, 0]])


class EAXRunningExampleTestCase(TestCase):
    """EAX on the running example of the docs (docs/source/crossovers/eax.qmd), cities 1 to 8 of a 9 x 9 matrix."""

    COORDINATES = {1: (0, 0), 2: (2, 0), 3: (4, 1), 4: (5, 3), 5: (3, 4), 6: (1, 4), 7: (0, 2), 8: (2, 2)}

    def test_running_example(self):
        matrix = [[0] * 9 for _ in range(9)]
        for a, (xa, ya) in self.COORDINATES.items():
            for b, (xb, yb) in self.COORDINATES.items():
                matrix[a][b] = round(10 * ((xa - xb) ** 2 + (ya - yb) ** 2) ** 0.5)
        mom, dad = _parents([1, 2, 3, 4, 5, 6, 7, 8], [3, 7, 5, 1, 6, 8, 2, 4], matrix)
        random.seed(1)
        sister, brother = G1DListCrossoverEAX(None, mom=mom, dad=dad, count=2)
        # sister: AB-cycle 6 5 1 8, subtours 1 5 4 3 2 and 8 7 6 joined by 6-5 and 7-1, the shortest tour (168)
        self.assertEqual(sister.genomeList, [1, 2, 3, 4, 5, 6, 8, 7])
        self.assertEqual(_length(sister.genomeList, matrix), 168)
        # brother: the better of two AB-cycles, 7 5 6 1 2 4 3 7 8 6, subtours 1 5 6 7 8 2 and 3 4 (187)
        self.assertEqual(brother.genomeList, [3, 4, 5, 6, 7, 8, 2, 1])
        self.assertEqual(_length(brother.genomeList, matrix), 187)
