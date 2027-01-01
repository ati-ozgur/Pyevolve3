"""Example 12.4: the coverage of the map and a short seeded run."""
import importlib.util
import random
import unittest
from pathlib import Path
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / "examples" / "pyevolve_ex12_4_sensor_coverage.py"
spec = importlib.util.spec_from_file_location("pyevolve_ex12_4_sensor_coverage", PATH)
example = importlib.util.module_from_spec(spec)
spec.loader.exec_module(example)
SENSORS = sum(count for count, _ in example.SENSOR_TYPES)


class SensorCoverageTestCase(unittest.TestCase):
    def test_coverage_equals_a_test_of_every_pixel(self):
        rng = random.Random(1)
        for sensors in (1, 12, SENSORS):
            genes = [rng.uniform(0, example.MAP_SIZE) for _ in range(2 * sensors)]
            genes[:2] = [0, example.MAP_SIZE]  # a sensor in a corner
            covered = sum(any((x + 0.5 - sx) ** 2 + (y + 0.5 - sy) ** 2 <= radius ** 2
                              for sx, sy, radius in example.sensors_of(genes))
                          for x in range(example.MAP_SIZE) for y in range(example.MAP_SIZE))
            with self.subTest(sensors=sensors):
                self.assertAlmostEqual(example.coverage(genes), 100.0 * covered / example.MAP_SIZE ** 2)

    def test_the_run_improves_the_random_start(self):
        genes, start, _ = example.place_sensors(generations=15)
        self.assertEqual(len(genes), 2 * SENSORS)
        self.assertTrue(all(0 <= gene <= example.MAP_SIZE for gene in genes))
        self.assertGreater(example.coverage(genes), start)

    def test_every_operator_runs(self):
        for crossover in [*example.CROSSOVERS, *("matched " + name for name in example.WITH_MATCHING)]:
            with self.subTest(crossover=crossover):
                example.place_sensors(crossover=crossover, generations=2)
        for mutator in example.MUTATORS:
            with self.subTest(mutator=mutator):
                genes, _, _ = example.place_sensors(mutator=mutator, generations=2)
                self.assertTrue(all(0 <= gene <= example.MAP_SIZE for gene in genes))

    def test_every_problem_runs(self):
        for problem, sensor_types in example.PROBLEMS.items():
            with self.subTest(problem=problem):
                genes, start, _ = example.place_sensors(problem=problem, generations=2)
                self.assertEqual(len(genes), 2 * sum(count for count, _ in sensor_types))
                self.assertGreaterEqual(example.coverage(genes, sensor_types), start)

    def test_compare_problems(self):
        with patch.object(example, "PROBLEMS", {name: example.PROBLEMS[name] for name in ("37x10", "8x16 12x10")}):
            result = example.compare_problems(seeds=[1], generations=2, workers=1)
        self.assertEqual(set(result.average_ranks), {*example.CD_SETUPS, example.GREEDY})
        self.assertEqual(len(result.problems), 2)

    @patch.object(example, "GREEDY_STEP", 5)  # a coarse grid, for speed
    def test_greedy_placement(self):
        for problem, sensor_types in example.PROBLEMS.items():
            with self.subTest(problem=problem):
                genes, _ = example.greedy_placement(problem)
                self.assertEqual(len(genes), 2 * sum(count for count, _ in sensor_types))
                self.assertTrue(all(0 <= gene <= example.MAP_SIZE for gene in genes))
                self.assertGreater(example.coverage(genes, sensor_types), 80)

    def test_greedy_keeps_the_order_of_the_types(self):
        # one small sensor listed before a large one: the large one is still placed first, where it is not cut off
        with patch.object(example, "PROBLEMS", {"small first": [(1, 5), (1, 20)]}):
            genes, _ = example.greedy_placement("small first")
        x, y = genes[2:]
        self.assertTrue(20 <= x <= 80 and 20 <= y <= 80)
        self.assertAlmostEqual(example.coverage(genes, [(1, 5), (1, 20)]), 13.4, delta=0.3)

    @patch.object(example, "GREEDY_STEP", 5)
    def test_greedy_start(self):
        greedy, _ = example.greedy_placement()
        genes, start, _ = example.place_sensors(greedy_start=True, generations=2)
        self.assertAlmostEqual(start, example.coverage(greedy))  # it is in the evaluated initial population
        self.assertGreaterEqual(example.coverage(genes), start)
        self.assertEqual(greedy, example.greedy_placement()[0])  # the run does not change it

    def test_only_the_first_individual_is_given(self):
        initialize = example.first_individual([1.0, 2.0])
        genomes = [example.G1DList(2) for _ in range(3)]
        for genome in genomes:
            genome.setParams(rangemin=10, rangemax=20)
            initialize(genome)
        self.assertEqual(genomes[0].genomeList, [1.0, 2.0])
        self.assertTrue(all(10 <= gene <= 20 for genome in genomes[1:] for gene in genome.genomeList))

    def test_greedy_row(self):
        row = {"name": "a", "reference": True, "mean": 1.0, "stdev": 0.0, "worst": 1.0, "best": 1.0, "p": None,
               "seconds": 1.0}
        rows = example.with_greedy([row], example.greedy_placement())
        self.assertEqual([row["name"] for row in rows], [example.GREEDY, "a"])
        self.assertAlmostEqual(rows[0]["mean"], 94.63)
        with patch("builtins.print") as output:
            example.print_table("setup", rows)
        lines = [call.args[0] for call in output.call_args_list]
        self.assertTrue(lines[2].startswith("| greedy (no GA) | 94.63 |  |  |  |  |"))
        self.assertTrue(lines[3].startswith("| **a** |"))

    def test_summarize(self):
        spread = [gene for i in range(SENSORS) for gene in (10 + 15 * (i % 6), 10 + 15 * (i // 6))]
        runs = {"a": [([50, 50], 0.0, 1.0)] * 2, "b": [(spread, 0.0, 3.0)] * 2}
        rows = example.summarize(["a", "b"], runs, "a")
        self.assertEqual([row["name"] for row in rows], ["b", "a"])
        self.assertGreater(rows[0]["mean"], rows[1]["mean"])
        self.assertIsNone(rows[1]["p"])
        self.assertTrue(0 < rows[0]["p"] <= 1)


if __name__ == "__main__":
    unittest.main()
