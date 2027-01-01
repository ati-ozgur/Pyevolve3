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
