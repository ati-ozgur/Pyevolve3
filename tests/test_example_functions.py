"""Chapter 11: the lessons and their solutions, in short seeded runs."""
import importlib
import random
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    putnam = importlib.import_module("pyevolve_ex11_6_putnam_b1")
    relatives = importlib.import_module("pyevolve_ex11_7_relatives")
    solutions = importlib.import_module("pyevolve_ex11_solutions")


class PutnamTestCase(unittest.TestCase):
    def test_the_algebra(self):
        for x in (0.1, 0.5, 1, 2, 50):
            self.assertAlmostEqual(putnam.putnam_b1([x]), 3 * (x + 1 / x))


class FunctionsTestCase(unittest.TestCase):
    def test_the_minimum_is_0(self):
        for name, (function, _) in relatives.FUNCTIONS.items():
            for size in (2, 5, 10):
                best = [1.0 if name == "Rosenbrock" else 0.0] * size
                self.assertAlmostEqual(function(best), 0, msg=name)
                self.assertGreater(function([0.3] * size), 0.1, name)


class RelativesTestCase(unittest.TestCase):
    def test_every_method_uses_its_budget_and_stays_inside(self):
        for name, method in relatives.METHODS.items():
            points = []

            def function(point, points=points):
                points.append(list(point))
                return sum(gene ** 2 for gene in point)

            random.seed(1)
            with patch.object(relatives, "EVALUATIONS", 2000):
                best = method(function, 3)
            self.assertLessEqual(len(points), 2000, name)
            self.assertGreater(len(points), 1800, name)
            self.assertTrue(all(-3 <= gene <= 3 for point in points for gene in point), name)
            self.assertAlmostEqual(best, min(sum(gene ** 2 for gene in point) for point in points), msg=name)
            self.assertLess(best, 3, name)

    def test_compare_keeps_the_order(self):
        with patch.multiple(relatives, EVALUATIONS=400, SEEDS=range(1, 3)):
            table = relatives.compare(workers=1)
            self.assertEqual(table["particle swarm", "Ackley"][1], relatives.run("particle swarm", "Ackley", 2))
