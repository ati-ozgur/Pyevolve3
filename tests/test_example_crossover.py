"""Chapter 7: the crossover lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    mix = importlib.import_module("pyevolve_ex07_1_cut_and_mix")
    cut = importlib.import_module("pyevolve_ex07_2_does_the_cut_matter")
    real = importlib.import_module("pyevolve_ex07_3_real_crossover")
    solutions = importlib.import_module("pyevolve_ex07_solutions")


class CutAndMixTestCase(unittest.TestCase):
    def shares(self, crossover):
        return mix.same_parent(mix.make_children(crossover, 5000))

    def test_one_point_agrees_with_the_computed_chances(self):
        for gene, share in enumerate(self.shares(mix.CROSSOVERS["one-point"]), start=1):
            self.assertAlmostEqual(share, 100 * (12 - gene) / 11, delta=3)  # 4 standard errors

    def test_two_point_never_separates_the_two_ends(self):
        self.assertEqual(self.shares(mix.CROSSOVERS["two-point"])[-1], 100)
        self.assertLess(self.shares(solutions.two_point_of_the_book)[-1], 90)

    def test_uniform_does_not_care_about_the_places(self):
        for share in self.shares(mix.CROSSOVERS["uniform"])[1:]:
            self.assertAlmostEqual(share, 50, delta=3)


class DoesTheCutMatterTestCase(unittest.TestCase):
    def solved(self, crossover, layout):
        with patch.object(cut, "SEEDS", range(1, 6)):
            return cut.average_run(cut.CROSSOVERS[crossover], cut.PLACES[layout])[-1]

    def test_both_layouts_are_the_same_problem(self):
        for places in cut.PLACES.values():
            self.assertEqual(sorted(place for group in places for place in group), list(range(32)))
            self.assertEqual((cut.score([1] * 32, places), cut.score([0] * 32, places)), (32, 24))

    def test_one_point_crossover_needs_neighbours(self):
        near = self.solved("one-point", "neighbours")
        self.assertGreater(near, self.solved("one-point", "scattered") + 2)
        self.assertGreater(near, self.solved("uniform", "neighbours") + 2)
        self.assertGreater(near, self.solved("no crossover", "neighbours") + 1)

    def test_a_single_bit_is_deceived(self):
        self.assertEqual((solutions.average_points(0), solutions.average_points(1)), (1.5, 1.125))


class RealCrossoverTestCase(unittest.TestCase):
    def test_where_the_children_lie(self):
        children = {name: real.make_children(crossover) for name, crossover in real.CROSSOVERS.items()}
        self.assertEqual({tuple(child) for child in children["uniform"]}, {(20, 30), (20, 70), (60, 30), (60, 70)})
        for x, y in children["arithmetic"]:
            self.assertAlmostEqual(y, x + 10)  # the line between the parents
            self.assertTrue(20 <= x <= 60)
        self.assertAlmostEqual(real.share_outside(children["SBX"]), 44, delta=7)

    def test_the_settings_of_sbx(self):
        sbx = real.CROSSOVERS["SBX"]
        self.assertGreater(real.share_outside(real.make_children(sbx, sbx_gene_rate=1.0)), 65)
        start = real.STARTS["goal outside the start"]
        self.assertLess(real.run(1, sbx, start, sbx_eta=2), 2)

    def test_arithmetic_crossover_does_not_reach_a_goal_outside(self):
        start = real.STARTS["goal outside the start"]
        for seed in (1, 2, 3):
            arithmetic, sbx = (real.run(seed, real.CROSSOVERS[name], start) for name in ("arithmetic", "SBX"))
            self.assertGreater(arithmetic, sbx + 20)
