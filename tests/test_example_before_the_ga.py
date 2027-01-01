"""Chapter 2: the lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    landscapes = importlib.import_module("pyevolve_ex02_1_four_landscapes")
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
