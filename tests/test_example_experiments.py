"""Chapter 10: the lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    fair = importlib.import_module("pyevolve_ex10_1_fair_comparison")
    parameters = importlib.import_module("pyevolve_ex10_4_choosing_parameters")
    solutions = importlib.import_module("pyevolve_ex10_solutions")


class FairComparisonTestCase(unittest.TestCase):
    def test_the_winner_depends_on_the_seed(self):
        with patch.object(fair, "GENERATIONS", 300):
            lengths = fair.compare(("GA with OX", "GA with PMX"), (1, 2), workers=1)
        self.assertEqual(lengths, {"GA with OX": [9753, 8310], "GA with PMX": [8618, 9026]})

    def test_all_methods_use_the_same_budget(self):
        calls = []
        length = fair.length
        with patch.object(fair, "GENERATIONS", 5), patch.object(fair, "EVALUATIONS", 600), \
                patch.object(fair, "length", lambda tour: calls.append(1) or length(tour)):
            for method in ("GA with OX", "random search"):
                calls.clear()
                fair.call(method, 1)
                self.assertEqual(len(calls), 600, method)

    def test_the_sign_of_a12(self):
        results = {"short": [1, 2, 3, 4, 5], "long": [6, 7, 8, 9, 10], "same": [1, 2, 3, 4, 5]}
        (long, p_long, a12_long), (same, p_same, a12_same) = fair.test_against(results, "short")
        self.assertEqual((long, a12_long, same, a12_same), ("long", 1, "same", 0.5))
        self.assertLess(p_long, 0.05)
        self.assertEqual(p_same, 1)

    def test_three_runs_find_nothing(self):
        self.assertEqual(solutions.found([1, 2, 3, 4], [11, 12, 13, 14], 3, trials=50), 0)
        self.assertEqual(solutions.found([1, 2, 3, 4], [11, 12, 13, 14], 4, trials=50), 100)


class ChoosingParametersTestCase(unittest.TestCase):
    def test_the_schedule(self):
        step = parameters.shrinking(10, 0.1)
        self.assertEqual([round(step(progress), 6) for progress in (0, 0.5, 1)], [10, 1, 0.1])

    def test_small_populations_need_a_good_step_size(self):
        seeds = range(1, 5)
        good, bad = (parameters.average(seeds, 10, parameters.fixed(step)) for step in (3, 0.3))
        self.assertLess(good, 10)
        self.assertGreater(bad, 40)
        safe = [parameters.average(seeds, 100, parameters.fixed(step)) for step in (3, 0.3)]
        self.assertLess(max(safe), 30)

    def test_the_setting_of_the_bowl_fails_in_the_valleys(self):
        seeds = range(1, 5)
        step = parameters.fixed(1)
        self.assertLess(parameters.average(seeds, 10, step, parameters.bowl), 0.01)
        self.assertGreater(parameters.average(seeds, 10, step), 40)
