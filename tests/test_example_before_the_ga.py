"""Chapter 2: the lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    landscapes = importlib.import_module("pyevolve_ex02_1_four_landscapes")
    setting = importlib.import_module("pyevolve_ex02_2_one_setting")
    annealing = importlib.import_module("pyevolve_ex02_3_simulated_annealing")
    solutions = importlib.import_module("pyevolve_ex02_solutions")


class FourLandscapesTestCase(unittest.TestCase):
    def test_every_landscape_goes_up_to_100(self):
        for name, height in landscapes.LANDSCAPES.items():
            heights = [height(place) for place in range(landscapes.PLACES)]
            self.assertEqual(max(heights), 100, name)
            self.assertGreaterEqual(min(heights), 0, name)

    def test_every_search_uses_its_budget(self):
        for search in landscapes.SEARCHES.values():
            looks = []
            search(lambda place: looks.append(place) or 0)
            self.assertEqual(len(looks), landscapes.EVALUATIONS)
            self.assertTrue(all(0 <= place < landscapes.PLACES for place in looks))

    def test_every_search_has_its_landscape(self):
        with patch.object(landscapes, "RUNS", 300):
            table = landscapes.compare()
        for name, winner in (("one hill", "hill climbing"), ("many hills", "hill climbing with restarts"),
                             ("needle", "random search")):
            shares = {search: table[search, name][1] for search in landscapes.SEARCHES}
            self.assertEqual(max(shares, key=shares.get), winner)


class OneSettingTestCase(unittest.TestCase):
    def test_a_restart_after_every_evaluation_is_random_search(self):
        with patch.object(setting, "RUNS", 300):
            restart = setting.share_of_tops("restart", 1, "one hill")
        landscapes.random.seed(1)
        height = landscapes.one_hill
        tops = sum(landscapes.random_search(height) >= landscapes.TOP for _ in range(300))
        self.assertAlmostEqual(restart, 100 * tops / 300)

    def test_many_hills_need_a_number_in_the_middle(self):
        with patch.object(setting, "RUNS", 200):
            shares = [setting.share_of_tops("restart", number, "many hills") for number in (1, 50, 200)]
        self.assertEqual(max(shares), shares[1])

    def test_compare_keeps_the_order(self):
        with patch.object(setting, "RUNS", 20):
            table = setting.compare("step", (1, 100), workers=1)
            self.assertEqual(list(table), list(landscapes.LANDSCAPES))
            self.assertEqual(table["needle"][1], setting.share_of_tops("step", 100, "needle"))


class SimulatedAnnealingTestCase(unittest.TestCase):
    def test_temperature(self):
        self.assertEqual(annealing.temperature(0), annealing.HOT)
        self.assertAlmostEqual(annealing.temperature(1), annealing.COLD)
        self.assertAlmostEqual(annealing.temperature(0.5), 30)

    def test_neighbour_is_a_tour(self):
        annealing.random.seed(1)
        tour = list(annealing.CITIES)
        for _ in range(100):
            self.assertEqual(sorted(annealing.neighbour(tour)), tour)

    def test_hill_climbing_never_goes_back(self):
        now = [current for _, current in annealing.search(1, hot=0, evaluations=2000)]
        self.assertEqual(now, sorted(now, reverse=True))

    def test_annealing_goes_back_and_keeps_the_best(self):
        history = annealing.search(1, evaluations=2000)
        now = [current for _, current in history]
        self.assertNotEqual(now, sorted(now, reverse=True))
        best = [length for length, _ in history]
        self.assertEqual(best, sorted(best, reverse=True))
        self.assertTrue(all(length <= current for length, current in history))
