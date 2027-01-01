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
