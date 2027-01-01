"""Chapter 8: the mutation lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from pathlib import Path
from statistics import mean
from unittest.mock import patch

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    steps = importlib.import_module("pyevolve_ex08_1_step_size")
    rates = importlib.import_module("pyevolve_ex08_2_mutation_rate")
    solutions = importlib.import_module("pyevolve_ex08_solutions")


class StepSizeTestCase(unittest.TestCase):
    def ends(self, score=steps.distance):
        with patch.object(steps, "SEEDS", range(1, 6)):
            return {name: scores[-1] for name, scores in steps.compare(steps.STEPS, score).items()}

    def test_shrinking_steps_are_the_best_on_a_simple_landscape(self):
        ends = self.ends()
        self.assertEqual(min(ends, key=ends.get), "shrinking (from 20)")
        self.assertLess(ends["medium (10)"], ends["large (50)"])

    def test_small_steps_stay_in_a_valley(self):
        self.assertEqual(solutions.valleys(steps.GOAL), 0)
        ends = self.ends(solutions.valleys)
        self.assertEqual(max(ends, key=ends.get), "small (1)")
        self.assertEqual(min(ends, key=ends.get), "medium (10)")

    def test_the_default_integer_steps_go_upwards(self):
        self.assertAlmostEqual(mean(solutions.integer_steps()), 2, delta=0.3)  # 4 standard errors
        centred = solutions.integer_steps(gauss_mu=0, gauss_sigma=1)
        self.assertAlmostEqual(mean(centred), 0, delta=0.03)
        self.assertAlmostEqual(centred.count(0) / len(centred), 0.683, delta=0.014)


class MutationRateTestCase(unittest.TestCase):
    def average(self, rate, **settings):
        with patch.object(rates, "SEEDS", range(1, 6)):
            return rates.average(lambda ga: ga.setGeneMutationRate(rate), **settings)

    def test_the_best_rate_is_in_the_middle(self):
        low, middle, high = (self.average(rate, crossover=False) for rate in (0.0003, 0.01, 0.5))
        self.assertGreater(middle, low + 8)
        self.assertGreater(middle, high + 8)

    def test_one_mutation_per_child_is_what_the_old_setting_does_here(self):
        for seed in (1, 2):
            self.assertEqual(rates.run(seed, lambda ga: ga.setGenomeMutationCount(1)),
                             rates.run(seed, lambda ga: ga.setMutationRate(0.01)))

    def test_children_without_a_mutation(self):
        self.assertAlmostEqual(solutions.unchanged_children(5000), 100 * 0.99 ** 100, delta=2.8)
