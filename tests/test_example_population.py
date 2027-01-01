"""Chapter 9: the lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from itertools import product
from pathlib import Path
from statistics import mean
from unittest.mock import patch

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    start = importlib.import_module("pyevolve_ex09_1_initial_population")
    elitism = importlib.import_module("pyevolve_ex09_2_elitism")
    sizes = importlib.import_module("pyevolve_ex09_3_population_size")
    early = importlib.import_module("pyevolve_ex09_4_early_convergence")
    theory = importlib.import_module("pyevolve_ex09_6_why_a_ga_works")
    solutions = importlib.import_module("pyevolve_ex09_solutions")


class InitialPopulationTestCase(unittest.TestCase):
    def test_different_good_tours_are_the_best_start(self):
        with patch.object(start, "SEEDS", (1, 2, 3)):
            results = start.compare(generations=100, workers=1)
        self.assertEqual(len(results["random"][0]), 100)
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


class EarlyConvergenceTestCase(unittest.TestCase):
    def test_diversity(self):
        self.assertEqual(early.diversity([[0] * 60] * 4), 0)
        self.assertEqual(early.diversity([[0] * 60, [1] * 60]), 100)

    def test_a_larger_population_stays_different_and_finds_more(self):
        with patch.object(early, "SEEDS", (1, 2, 3, 4)):
            stuck, large = early.average_run(), early.average_run(size=300)
        self.assertGreater(large[1][-1], stuck[1][-1] + 2)
        self.assertLess(stuck[2][20], 5)  # after 1,260 evaluations
        self.assertGreater(large[2][3], 40)  # after 1,200 evaluations

    def test_restarts_share_the_evaluations(self):
        history = early.run(1, runs=5)
        # the callback sees every generation but the last one
        self.assertEqual(history[-1][0], early.EVALUATIONS - early.USUAL["size"])
        self.assertEqual([step[1] for step in history], sorted(step[1] for step in history))


class WhyAGAWorksTestCase(unittest.TestCase):
    def test_the_theorem_is_a_lower_limit(self):
        with patch.object(theory, "SEEDS", range(1, 31)):
            results = theory.average_run(generations=4)
        for shares, predicted in results.values():
            self.assertGreater(shares[1], predicted[0])
        self.assertGreater(results["short"][0][-1], results["long"][0][-1])
        self.assertLess(results["bad"][0][-1], results["bad"][0][0])

    def test_no_free_lunch(self):
        landscapes = list(product(range(4), repeat=5))
        for evaluations in (1, 2, 3, 4):
            in_order, climbing = (sum(solutions.search(choose, heights, evaluations) for heights in landscapes)
                                  for choose in (solutions.left_to_right, solutions.climb))
            self.assertEqual(in_order, climbing)
