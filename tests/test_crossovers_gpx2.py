"""Tests of the generalized partition crossover GPX2 (Tinós, Whitley and Ochoa 2020).

``tests/data/gpx2_cpp_reference.json`` holds parents and the child the authors' C++ code made from them (``tools/gpx2_cpp_reference/generate.py``, which runs that GPL code as a black box); the Python sister must be as short, except in the cases recorded as different, where it must have its recorded length.
"""  # noqa: E501

import json
import math
import random
from itertools import product
from pathlib import Path
from unittest import TestCase

from pyevolve.perturbations.permutation import partition
from pyevolve.perturbations.permutation.partition import G1DListCrossoverGPX2
from pyevolve.representations.G1DList import G1DList

REFERENCE_FILE = Path(__file__).parent / "data" / "gpx2_cpp_reference.json"

# the cities of the running example of the docs, 10 times the Euclidean distance, rounded
EXAMPLE_POINTS = {1: (0, 0), 2: (2, 0), 3: (4, 1), 4: (5, 3), 5: (3, 4), 6: (1, 4), 7: (0, 2), 8: (2, 2)}


def _example_matrix():
    matrix = [[0] * 9 for _ in range(9)]
    for a, pa in EXAMPLE_POINTS.items():
        for b, pb in EXAMPLE_POINTS.items():
            matrix[a][b] = round(10 * math.dist(pa, pb))
    return matrix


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


def _cross(mom_list, dad_list, matrix, count=2, **params):
    mom, dad = _parents(mom_list, dad_list, matrix, **params)
    sister, brother = G1DListCrossoverGPX2(None, mom=mom, dad=dad, count=count)
    return sister.genomeList, None if brother is None else brother.genomeList


def _similar_parents(seed, size, reversals):
    """A random instance and two tours that differ from one tour by short reversals (parents that share edges)."""
    generator = random.Random(seed)
    coords = [(generator.randint(0, 1000), generator.randint(0, 1000)) for _ in range(size)]
    base = sorted(range(size), key=lambda city: (coords[city][0] // 100, coords[city][1]))
    tours = []
    for _ in range(2):
        tour = list(base)
        for _ in range(reversals):
            start = generator.randrange(size - 2)
            end = min(size, start + generator.randrange(2, 9))
            tour[start:end] = reversed(tour[start:end])
        tours.append(tour)
    return _euc_2d(coords), tours[0], tours[1]


class GPX2CppReferenceTestCase(TestCase):
    def test_children_of_the_cpp_code(self):
        reference = json.loads(REFERENCE_FILE.read_text())
        equal = 0
        for instance in reference["instances"]:
            matrix = _euc_2d(instance["coords"])
            for number, case in enumerate(instance["cases"]):
                with self.subTest(instance=instance["name"], case=number):
                    sister, _ = _cross(case["a"], case["b"], matrix, gpx2_fusions=reference["fusions"])
                    self.assertEqual(sorted(sister), sorted(case["a"]))
                    self.assertEqual(sorted(case["child"]), sorted(case["a"]))
                    self.assertEqual(_length(case["child"], matrix), case["length"])
                    self.assertEqual(_length(sister, matrix), case.get("python_length", case["length"]))
                    equal += "python_length" not in case
        self.assertEqual(equal, 38)


class GPX2TestCase(TestCase):
    def test_needs_a_distance_matrix(self):
        mom, dad = G1DList(5), G1DList(5)
        mom.genomeList = [0, 1, 2, 3, 4]
        dad.genomeList = [4, 2, 0, 1, 3]
        with self.assertRaises(ValueError):
            G1DListCrossoverGPX2(None, mom=mom, dad=dad, count=2)

    def test_parameters_are_checked(self):
        matrix = _example_matrix()
        for params in ({"gpx2_fusions": -1}, {"gpx2_scans": 1.5}, {"gpx2_fusions": True}, {"gpx2_scans": "9"}):
            with self.subTest(params=params), self.assertRaises(ValueError):
                _cross([1, 2, 3, 4, 5, 6, 7, 8], [3, 7, 5, 1, 6, 8, 2, 4], matrix, **params)

    def test_worked_example(self):
        # The example of the docs page: GPX2 finds two components and keeps the shorter path of each, the optimum.
        matrix = _example_matrix()
        sister, brother = _cross([1, 2, 3, 5, 4, 6, 8, 7], [1, 2, 7, 3, 4, 5, 6, 8], matrix)
        self.assertEqual(sister, [1, 2, 3, 4, 5, 6, 8, 7])
        self.assertEqual(_length(sister, matrix), 168)
        self.assertEqual(brother, [1, 2, 3, 5, 4, 6, 8, 7])

    def test_running_example(self):
        matrix = _example_matrix()
        sister, brother = _cross([1, 2, 3, 4, 5, 6, 7, 8], [3, 7, 5, 1, 6, 8, 2, 4], matrix)
        self.assertEqual(sister, [1, 2, 3, 4, 5, 6, 7, 8])
        self.assertEqual(brother, [1, 2, 3, 4, 5, 7, 8, 6])
        self.assertEqual(_length(brother, matrix), 205)

    def test_parents_with_the_same_edges_give_copies(self):
        matrix = _example_matrix()
        mom_list = [1, 2, 3, 4, 5, 6, 7, 8]
        for dad_list in ([1, 2, 3, 4, 5, 6, 7, 8], [5, 4, 3, 2, 1, 8, 7, 6], [3, 4, 5, 6, 7, 8, 1, 2]):
            with self.subTest(dad=dad_list):
                sister, brother = _cross(mom_list, dad_list, matrix)
                self.assertEqual(sister, mom_list)
                self.assertEqual(brother, dad_list)

    def test_count_one(self):
        matrix = _example_matrix()
        sister, brother = _cross([1, 2, 3, 5, 4, 6, 8, 7], [1, 2, 7, 3, 4, 5, 6, 8], matrix, count=1)
        self.assertEqual(sister, [1, 2, 3, 4, 5, 6, 8, 7])
        self.assertIsNone(brother)

    def test_children_are_built_from_the_parents_edges(self):
        # Respectful and transmitting: every common edge is kept and no other edge than the parents' is made;
        # the sister is never longer than the shorter parent, the brother never shorter than the sister
        for seed in range(60):
            for size, reversals in ((12, 3), (40, 8), (120, 25)):
                with self.subTest(seed=seed, size=size):
                    matrix, mom_list, dad_list = _similar_parents(seed, size, reversals)
                    sister, brother = _cross(mom_list, dad_list, matrix)
                    mom_edges, dad_edges = _edges(mom_list), _edges(dad_list)
                    for child in (sister, brother):
                        self.assertEqual(sorted(child), list(range(size)))
                        self.assertLessEqual(_edges(child), mom_edges | dad_edges)
                        self.assertLessEqual(mom_edges & dad_edges, _edges(child))
                    best = min(_length(mom_list, matrix), _length(dad_list, matrix))
                    self.assertLessEqual(_length(sister, matrix), best)
                    self.assertLessEqual(_length(sister, matrix), _length(brother, matrix))
                    if mom_edges != dad_edges:
                        self.assertNotEqual(_edges(sister), _edges(brother))

    def test_sister_is_the_shortest_combination_of_the_components(self):
        # Every one of the 2^k choices of a parent's path per component is a tour, and the sister is the shortest
        for seed in range(40):
            with self.subTest(seed=seed):
                matrix, mom_list, dad_list = _similar_parents(seed, 30, 6)
                size = len(mom_list)
                local = {city: index for index, city in enumerate(mom_list)}
                graph = partition._Partition(size, [local[city] for city in dad_list])
                if not graph.active:
                    continue
                partition._find_components(graph, partition.GPX2_DEFAULT_FUSIONS, partition.GPX2_DEFAULT_SCANS)
                paths = partition._paths(graph, mom_list, matrix)
                self.assertLessEqual(len(paths), 10)
                common = [(city, (city + 1) % size) for city in range(size) if graph.common_next[city]]
                lengths = []
                for picks in product((0, 1), repeat=len(paths)):
                    edges = list(common)
                    for parts, pick in zip(paths, picks):
                        edges.extend(parts[pick][1])
                    child = [mom_list[city] for city in partition._tour(size, edges)]
                    self.assertEqual(sorted(child), list(range(size)))
                    lengths.append(_length(child, matrix))
                sister, _ = _cross(mom_list, dad_list, matrix)
                self.assertEqual(_length(sister, matrix), min(lengths))

    def test_without_fusion_type_1_fusion_type_2_finds_components(self):
        # With gpx2_fusions=0 the nested fusion (type 2) is the one that fuses candidate components
        fused = 0
        nested = partition._Partition.fusion_nested
        for seed in range(80):
            matrix, mom_list, dad_list = _similar_parents(seed, 30, 6)
            local = {city: index for index, city in enumerate(mom_list)}
            graph = partition._Partition(30, [local[city] for city in dad_list])
            if not graph.active:
                continue
            candidates = graph.test_candidates(graph.assign_cycles(1000), 1000)
            before = len(graph.recombining)
            left = nested(graph, candidates, 1000)
            fused += len(graph.recombining) > before
            self.assertLessEqual(len(left), len(candidates))
            sister, brother = _cross(mom_list, dad_list, matrix, gpx2_fusions=0)
            self.assertEqual(sorted(sister), list(range(30)))
            self.assertEqual(sorted(brother), list(range(30)))
        self.assertGreater(fused, 0)

    def test_closed_runs(self):
        # Components 1 and 2 are visited only between the visits to 0 and 3: {1, 2} has two common edges to the rest.
        runs = partition._closed_runs([0, 1, 2, 1, 2, 3, 0, 3])
        self.assertEqual([run[2] for run in runs], [{1, 2}])
        self.assertEqual(partition._closed_runs([0, 1, 0, 1]), [])

    def test_cities_of_a_larger_matrix(self):
        # Tours over cities 1 to 8 of a 9 x 9 matrix (city 0 unused), as in the docs
        matrix = _example_matrix()
        sister, brother = _cross([2, 3, 5, 4, 6, 8, 7, 1], [8, 1, 2, 7, 3, 4, 5, 6], matrix)
        self.assertEqual(_length(sister, matrix), 168)
        self.assertEqual(sorted(brother), list(range(1, 9)))
