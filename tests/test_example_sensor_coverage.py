"""Example 25: the coverage of the map and a short seeded run."""
import importlib.util
import random
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "examples" / "pyevolve_ex25_sensor_coverage.py"
spec = importlib.util.spec_from_file_location("pyevolve_ex25_sensor_coverage", PATH)
example = importlib.util.module_from_spec(spec)
spec.loader.exec_module(example)


class SensorCoverageTestCase(unittest.TestCase):
    def test_coverage_equals_a_test_of_every_pixel(self):
        rng = random.Random(1)
        for sensors in (1, 5, example.SENSORS):
            genes = [rng.uniform(0, example.MAP_SIZE) for _ in range(2 * sensors)]
            covered = sum(any((x + 0.5 - sx) ** 2 + (y + 0.5 - sy) ** 2 <= example.RADIUS ** 2
                              for sx, sy in example.sensors_of(genes))
                          for x in range(example.MAP_SIZE) for y in range(example.MAP_SIZE))
            with self.subTest(sensors=sensors):
                self.assertAlmostEqual(example.coverage(genes), 100.0 * covered / example.MAP_SIZE ** 2)

    def test_the_run_improves_the_random_start(self):
        genes, start, _ = example.place_sensors(generations=15)
        self.assertEqual(len(genes), 2 * example.SENSORS)
        self.assertTrue(all(0 <= gene <= example.MAP_SIZE for gene in genes))
        self.assertGreater(example.coverage(genes), start)

    def test_every_operator_runs(self):
        for crossover in example.CROSSOVERS:
            with self.subTest(crossover=crossover):
                example.place_sensors(crossover=crossover, generations=2)
        for mutator in example.MUTATORS:
            with self.subTest(mutator=mutator):
                genes, _, _ = example.place_sensors(mutator=mutator, generations=2)
                self.assertTrue(all(0 <= gene <= example.MAP_SIZE for gene in genes))

    def test_summarize(self):
        full = [gene for x in range(5, 100, 10) for y in range(5, 100, 10) for gene in (x, y)]
        runs = {"a": [([50, 50], 0.0, 1.0)] * 2, "b": [(full, 0.0, 3.0)] * 2}
        rows = example.summarize(["a", "b"], runs, "a")
        self.assertEqual([row["name"] for row in rows], ["b", "a"])
        self.assertGreater(rows[0]["mean"], rows[1]["mean"])
        self.assertIsNone(rows[1]["p"])
        self.assertTrue(0 < rows[0]["p"] <= 1)


if __name__ == "__main__":
    unittest.main()
