"""Chapter 8: the mutation lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from pathlib import Path
from statistics import mean
from unittest.mock import patch

from pyevolve.perturbations.MutatorG1DList import G1DListMutatorIntegerRange

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    steps = importlib.import_module("pyevolve_ex08_1_step_size")
    rates = importlib.import_module("pyevolve_ex08_2_mutation_rate")
    operators = importlib.import_module("pyevolve_ex08_3_what_each_operator_does")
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

    def test_the_default_integer_steps_go_up_as_often_as_down(self):
        self.assertAlmostEqual(mean(solutions.integer_steps()), 0, delta=0.3)  # 4 standard errors
        self.assertAlmostEqual(mean(solutions.integer_steps(gauss_mu=2)), 2, delta=0.3)
        centred = solutions.integer_steps(gauss_sigma=1)
        self.assertAlmostEqual(mean(centred), 0, delta=0.03)
        self.assertAlmostEqual(centred.count(0) / len(centred), 0.383, delta=0.014)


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


class WhatEachOperatorDoesTestCase(unittest.TestCase):
    def test_every_operator_has_its_job(self):
        with patch.object(operators, "SEEDS", range(1, 6)):
            results = {name: operators.average_run(*setup) for name, setup in operators.SETUPS.items()}
        ends = {name: ones[-1] for name, (ones, _) in results.items()}
        different = {name: counts[-1] for name, (_, counts) in results.items()}
        self.assertEqual(ends["both"], 100)
        self.assertEqual(ends["only selection"], results["only selection"][0][0])  # nothing new
        self.assertLess(ends["only crossover"], 100)
        self.assertLess(ends["only mutation"], ends["only crossover"])
        self.assertEqual(different["only crossover"], 1)
        self.assertGreater(different["only mutation"], 35)

    def test_the_default_mutator_makes_no_new_number(self):
        for seed in (1, 2):
            swap_error, swap_new = solutions.run_own_goals(seed)
            range_error, range_new = solutions.run_own_goals(seed, G1DListMutatorIntegerRange)
            self.assertEqual(swap_new, 0)
            self.assertGreater(range_new, 0)
            self.assertGreater(swap_error, range_error)
