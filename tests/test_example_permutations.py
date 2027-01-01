"""Chapter 13: the lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    tours = importlib.import_module("pyevolve_ex13_1_why_tours_break")
    hybrid = importlib.import_module("pyevolve_ex13_11_hybrid_ga")
    solutions = importlib.import_module("pyevolve_ex13_solutions")


class WhyToursBreakTestCase(unittest.TestCase):
    def test_repair(self):
        self.assertEqual(tours.repaired([0, 1, 2, 0, 2, 4]), [0, 1, 2, 3, 5, 4])
        self.assertEqual(tours.repaired([2, 0, 1]), [2, 0, 1])

    def test_legal_children(self):
        share, missing = tours.legal_children(4, 5000)
        self.assertAlmostEqual(share, (1 / 4 + 1 / 6 + 1 / 4) / 3, delta=0.02)
        self.assertGreater(missing, 0.5)

    def test_every_crossover_makes_tours(self):
        genome = tours.G1DList(52)
        for crossover in tours.CROSSOVERS.values():
            mom, dad = genome.clone(), genome.clone()
            tours.random_tour(mom)
            tours.random_tour(dad)
            for child in crossover(None, mom=mom, dad=dad, count=2):
                self.assertEqual(sorted(child), list(range(52)))
            self.assertIsNone(crossover(None, mom=mom, dad=dad, count=1)[1])

    def test_edge_crossover_keeps_more_steps_than_cycle_crossover(self):
        shares = [tours.inherited_steps(tours.CROSSOVERS[name], 50)[0] for name in ("CX", "OX", "ERX")]
        self.assertEqual(shares, sorted(shares))

    def test_random_keys(self):
        self.assertEqual(solutions.tour_of_keys([0.5, 0.1, 0.9, 0.3]), [1, 3, 0, 2])


class HybridGATestCase(unittest.TestCase):
    def test_two_opt_ends_in_a_tour_that_no_change_improves(self):
        hybrid.random.seed(1)
        counter = hybrid.Counter()
        tour = hybrid.random_tour()
        before = counter.length(tour)
        hybrid.two_opt(tour, counter)
        after = counter.length(tour)
        self.assertEqual(sorted(tour), list(range(101)))
        self.assertLess(after, before / 3)
        for first in range(len(tour)):
            for last in range(first + 1, len(tour)):
                other = tour[:first] + tour[first:last + 1][::-1] + tour[last + 1:]
                self.assertGreaterEqual(counter.length(other), after)

    def test_the_budget_ends_every_method(self):
        with patch.object(hybrid, "BUDGET", 1_000_000):
            histories = {name: hybrid.call(name, 1) for name in hybrid.METHODS}
        ends = {name: history[-1][1] for name, history in histories.items()}
        self.assertGreater(ends["GA"], ends["GA with 2-opt"])
        for history in histories.values():
            self.assertLess(history[-1][0], 3_000_000)
            self.assertEqual([length for _, length in history], sorted((length for _, length in history), reverse=True))

    def test_best_after(self):
        history = [(10, 9), (20, 7), (30, 5)]
        self.assertEqual([hybrid.best_after(history, used) for used in (5, 10, 25, 99)], [9, 9, 7, 5])
