"""Chapter 9: the lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from pathlib import Path
from statistics import mean
from unittest.mock import patch

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    start = importlib.import_module("pyevolve_ex09_1_initial_population")
    elitism = importlib.import_module("pyevolve_ex09_2_elitism")
    sizes = importlib.import_module("pyevolve_ex09_3_population_size")
    solutions = importlib.import_module("pyevolve_ex09_solutions")


class InitialPopulationTestCase(unittest.TestCase):
    def test_different_good_tours_are_the_best_start(self):
        with patch.object(start, "SEEDS", (1, 2, 3)), patch.object(start, "GENERATIONS", 100):
            results = start.compare(workers=1)
        ends = {name: mean(lengths[-1] for lengths in runs) for name, runs in results.items()}
        self.assertEqual(min(ends, key=ends.get), "52 greedy tours")
        self.assertEqual(max(ends, key=ends.get), "random")
        self.assertEqual(results["100 copies"][0][0], start.length(start.greedy_tour(0)))

    def test_the_greedy_tour_takes_over(self):
        shares = solutions.relatives(seeds=(1, 2))
        self.assertLess(shares[0], 5)
        self.assertGreater(shares[-1], 95)


class ElitismTestCase(unittest.TestCase):
    def test_one_elite_prevents_setbacks(self):
        for seed in (1, 2, 3):
            self.assertEqual(elitism.setbacks(elitism.run(seed, 1)), 0)
            self.assertGreater(elitism.setbacks(elitism.run(seed, 0)), 20)

    def test_elites_are_evaluated_again_only_on_request(self):
        again, once = (solutions.run_traps(1, 45, reevaluation) for reevaluation in (True, False))
        self.assertEqual(again[0], once[0])
        self.assertEqual((again[1], once[1]), (50 * 120 + 45 * 119, 50 * 120))


class PopulationSizeTestCase(unittest.TestCase):
    def average(self, problem, size, **settings):
        return sum(sizes.run(seed, problem, size, **settings) for seed in range(1, 7)) / 6

    def test_the_problems(self):
        self.assertEqual((sizes.traps([1] * 40), sizes.traps([0] * 40), sizes.traps([1, 1, 1, 0] * 10)), (40, 30, 0))

    def test_the_best_size_depends_on_the_problem(self):
        self.assertEqual(self.average(sizes.one_max, 10), 100)
        small, middle, large = (self.average(sizes.traps, size) for size in (10, 100, 1000))
        self.assertGreater(middle, small)
        self.assertGreater(middle, large)

    def test_small_populations_need_mutation(self):
        self.assertLess(self.average(sizes.one_max, 10, rate=0), 85)
