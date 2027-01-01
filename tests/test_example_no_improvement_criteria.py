"""Example 17 of the TSP: short seeded runs."""
import importlib.util
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "examples" / "pyevolve_ex_tsp_17_no_improvement_criteria.py"
spec = importlib.util.spec_from_file_location("pyevolve_ex_tsp_17_no_improvement_criteria", PATH)
example = importlib.util.module_from_spec(spec)
spec.loader.exec_module(example)


class NoImprovementExampleTestCase(unittest.TestCase):
    def test_a_stopped_run_is_the_beginning_of_the_full_run(self):
        for selector in example.SELECTORS:
            with self.subTest(selector=selector):
                stopped, last_improvement, best = example.run(selector, patience=5, generations=100)
                self.assertLess(stopped, 100)
                self.assertEqual(stopped, last_improvement + 5)
                full_stop, _, full_best = example.run(selector, patience=100, generations=100)
                self.assertEqual(full_stop, 100)
                self.assertLessEqual(full_best, best)
                self.assertEqual(example.run(selector, patience=100, generations=stopped)[2], best)
