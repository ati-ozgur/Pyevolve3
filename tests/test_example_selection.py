"""Chapter 6: the selection lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from pyevolve.selections.Selectors import GRankBestSelector, SelectorRouletteTournament

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    choice = importlib.import_module("pyevolve_ex06_1_who_gets_chosen")
    takeover = importlib.import_module("pyevolve_ex06_2_takeover_time")
    berlin = importlib.import_module("pyevolve_ex06_3_selectors_compared")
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
        self.assertGreater(choice.count_choices(SelectorRouletteTournament, tournamentPool=2)[0], 60)


class TakeoverTimeTestCase(unittest.TestCase):
    def test_more_pressure_takes_over_earlier(self):
        with patch.object(takeover, "SEEDS", range(1, 6)):
            results = takeover.compare({name: setting for name, setting in takeover.SELECTORS.items()
                                        if name != "roulette"})
        means = [sum(times) / len(times) for times, _, _ in results.values()]
        self.assertEqual(means, sorted(means, reverse=True))
        for _, copies, different in results.values():
            self.assertEqual((copies[0], different[0]), (1, 100))
            self.assertEqual((copies[-1], different[-1]), (100, 1))

    def test_elitism_keeps_the_best_one(self):
        for name, (selector, params) in takeover.SELECTORS.items():
            with self.subTest(selector=name):
                copies, different = takeover.run(1, selector, params)
                self.assertGreaterEqual(min(copies), 1)
                self.assertEqual(different, sorted(different, reverse=True))  # nothing new appears

    def test_the_estimate(self):
        self.assertAlmostEqual(solutions.estimate(2, 100), 8.85, places=2)


class SelectorsComparedTestCase(unittest.TestCase):
    def test_the_middle_beats_both_extremes(self):
        with patch.object(berlin, "GENERATIONS", 200):
            results = berlin.compare(("roulette", "tournament of 3", "always the best"), seeds=(1, 2), workers=1)
        ends = {name: lengths[-1] for name, (lengths, _) in results.items()}
        self.assertLess(ends["tournament of 3"], ends["always the best"])
        self.assertLess(ends["always the best"], ends["roulette"])
        self.assertGreater(ends["tournament of 3"], berlin.OPTIMUM)
        diversity = {name: different[-1] for name, (_, different) in results.items()}
        self.assertGreater(diversity["roulette"], 70)
        self.assertLess(diversity["always the best"], 10)

    def test_the_problem(self):
        self.assertEqual(len(berlin.CITIES), 52)
        self.assertEqual(berlin.DISTANCES[0][1], berlin.DISTANCES[1][0])
