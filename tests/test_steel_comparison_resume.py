import contextlib
import csv
import importlib.util
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "pyevolve_ex_tsp_14_steel_crossover_comparison.py"
# a tiny comparison: 2 setups x 2 crossovers x 2 seeds of the 80-order dataset, a few generations, one process
ARGS = ["--dataset", "80", "--mode", "order", "--crossover", "none OX", "--ga", "generations=2 population_size=10",
        "--seeds", "1", "2", "--workers", "1"]


def load_example():
    spec = importlib.util.spec_from_file_location("steel_comparison_example", EXAMPLE)
    example = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(example)
    return example


def read_rows(path):
    """The rows of a results file by run, without the run time (which differs between runs)."""
    with open(path, newline="") as csv_file:
        return {row["identify"]: {key: value for key, value in row.items() if key != "seconds"}
                for row in csv.DictReader(csv_file)}


class SteelComparisonResumeTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.example = load_example()

    def run_example(self, directory, *extra):
        out = io.StringIO()
        cwd = os.getcwd()
        os.chdir(directory)
        try:
            with contextlib.redirect_stdout(out):
                self.example.main([*ARGS, *extra])
        finally:
            os.chdir(cwd)
        return out.getvalue()

    def test_resume_runs_only_the_missing_runs_and_gives_the_same_rows(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / self.example.DEFAULT_CSV  # written by default, in the current directory
            out = self.run_example(directory)
            self.assertIn("8 runs selected, 0 already in", out)
            self.assertIn("[8/8]", out)
            self.assertIn("left", out)
            complete = read_rows(path)
            self.assertEqual(len(complete), 8)
            self.assertEqual({row["stop_reason"] for row in complete.values()}, {"generations"})

            lines = path.read_text().splitlines(keepends=True)
            path.write_text("".join(lines[:4]) + lines[4][:40])  # 3 runs, then a line cut off by an interruption
            out = self.run_example(directory)
            self.assertIn("8 runs selected, 3 already in", out)
            self.assertIn("[4/8]", out)
            self.assertEqual(read_rows(path), complete)

            out = self.run_example(directory)
            self.assertIn("8 runs selected, 8 already in", out)
            self.assertEqual(read_rows(path), complete)

            out = self.run_example(directory, "--fresh")
            self.assertIn("0 already in", out)

    def test_time_limit_is_recorded(self):
        with TemporaryDirectory() as directory:
            out = self.run_example(directory, "--max-minutes", "0.00001", "--crossover", "OX",
                                   "--setup", "random start", "--seeds", "1")
            self.assertIn("stopped by the time limit", out)
            rows = read_rows(Path(directory) / self.example.DEFAULT_CSV)
            (row,) = rows.values()
            self.assertEqual(row["stop_reason"], "time limit")
            self.assertLess(int(row["generations"]), int(row["target_generations"]))

    def test_other_settings_or_columns_are_refused(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "runs.csv"
            row = dict.fromkeys(self.example.CSV_FIELDS, "x")
            row.update(identify="a", ga="generations=999", plant_rules="", costs="", max_minutes="50")
            with open(path, "w", newline="") as csv_file:
                writer = csv.DictWriter(csv_file, fieldnames=self.example.CSV_FIELDS)
                writer.writeheader()
                writer.writerow(row)
            with self.assertRaisesRegex(SystemExit, "other settings"):
                self.run_example(directory, "--csv", "runs.csv")
            path.write_text("dataset,cost\n80,1\n")  # an old results file
            with self.assertRaisesRegex(SystemExit, "other columns"):
                self.run_example(directory, "--csv", "runs.csv")
            path.write_text("")
            self.assertEqual(self.example.read_finished_rows(str(path)), [])

    def test_format_duration(self):
        self.assertEqual(self.example.format_duration(12), "12s")
        self.assertEqual(self.example.format_duration(250), "4m10s")
        self.assertEqual(self.example.format_duration(4000), "1h06m")
