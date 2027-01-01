"""Chapter 12: the lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    warehouse = importlib.import_module("pyevolve_ex12_2_thief_in_the_warehouse")
    solutions = importlib.import_module("pyevolve_ex12_solutions")


class ThiefInTheWarehouseTestCase(unittest.TestCase):
    def test_the_ways_on_a_small_warehouse(self):
        goods = [(5, 6), (4, 9), (3, 3), (2, 5)]
        with patch.multiple(warehouse, GOODS=goods, ITEMS=4, TOTAL=14, LIMIT=7, PENALTY=5):
            self.assertEqual(warehouse.optimum(), 14)
            self.assertEqual(warehouse.greedy(), 14)
            self.assertEqual([warehouse.zero([1, 1, 0, 0]), warehouse.zero([0, 1, 1, 0])], [0, 12])
            self.assertEqual(warehouse.penalty([1, 1, 0, 0]), 15 - 5 * 2 + 5 * 7)
            self.assertEqual(warehouse.decode([1, 1, 0, 1]), [1, 0, 0, 1])
            load = [1, 1, 1, 1]
            self.assertEqual(warehouse.repair(load), 14)
            self.assertEqual(load, [0, 1, 0, 1])

    def test_the_greedy_load_is_good_and_the_optimum_better(self):
        self.assertEqual((warehouse.greedy(), warehouse.optimum()), (1647, 1660))

    def test_score_0_has_no_direction(self):
        with patch.object(warehouse, "SEEDS", (1, 2)):
            results = warehouse.compare(workers=1)
        ends = {way: values[-1] for way, values in results.items()}
        self.assertEqual(ends["score 0"], 0)
        self.assertGreater(ends["penalty"], 1500)
        self.assertGreater(ends["decoder"], ends["penalty"])
        self.assertEqual(ends["repair"], 1660)
