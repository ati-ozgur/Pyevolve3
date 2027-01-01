"""Chapter 6: the selection lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from pyevolve.selections.Selectors import GRankBestSelector, GTournamentSelector

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    choice = importlib.import_module("pyevolve_ex06_1_who_gets_chosen")
    solutions = importlib.import_module("pyevolve_ex06_solutions")


class WhoGetsChosenTestCase(unittest.TestCase):
    def test_the_counts_agree_with_the_computed_chances(self):
        for scores in (choice.SCORES, [1000, 5, 4, 3, 2]):
            for name, (counted, computed) in choice.compare(scores).items():
                with self.subTest(selector=name, scores=scores):
                    self.assertAlmostEqual(sum(computed), 100)
                    for a, b in zip(counted, computed):
                        self.assertAlmostEqual(a, b, delta=2)  # 4 standard errors of 10,000 draws

    def test_only_the_roulette_wheel_looks_at_the_size_of_the_score(self):
        small, large = (choice.compare([best] + choice.SCORES[1:]) for best in (9.5, 1000))
        for name in small:
            with self.subTest(selector=name):
                if name == "roulette":
                    self.assertGreater(large[name][0][0], small[name][0][0] + 70)
                else:
                    self.assertEqual(small[name], large[name])

    def test_the_selectors_of_the_solutions(self):
        self.assertEqual(choice.count_choices(GRankBestSelector, draws=100)[0], 100)
        self.assertGreater(choice.count_choices(GTournamentSelector, tournamentPool=2)[0], 60)
