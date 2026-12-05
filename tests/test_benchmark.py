import json
import tempfile
import unittest
from pathlib import Path

from pyevolve.planning import benchmark
from pyevolve.planning.benchmark import (
    BENCHMARK_CROSSOVERS,
    DEFAULT_INSTANCES,
    TSPLIB_OPTIMA,
    Protocol,
    read_runs,
    run_benchmark,
    run_one,
    tour_cost,
    tsplib_distances,
    write_report,
)
from pyevolve.planning.datasets import _resource

TINY = dict(instances=("gr17", "fri26"), crossovers=("PMX", "OX", "IGX"), seeds=(1, 2), generations=5,
            population_size=10)


def _optimal_tour(name):
    text = _resource("tsp", "%s.opt.tour" % name).read_text().split("TOUR_SECTION")[1]
    return [int(token) - 1 for token in text.split() if token.isdigit() and int(token) > 0]


class OptimaTestCase(unittest.TestCase):
    def test_bundled_optimal_tours_have_the_listed_length(self):
        for name in ("pcb442", "gr666"):
            with self.subTest(instance=name):
                tour = _optimal_tour(name)
                self.assertEqual(sorted(tour), list(range(len(tsplib_distances(name)))))
                self.assertEqual(tour_cost(tour, tsplib_distances(name)), TSPLIB_OPTIMA[name])

    def test_default_protocol_is_valid(self):
        protocol = Protocol()
        self.assertEqual(protocol.instances, DEFAULT_INSTANCES)
        self.assertEqual(protocol.crossovers, tuple(BENCHMARK_CROSSOVERS))
        self.assertEqual(len(protocol.tasks()), 10 * 20 * 10)
        for crossover in BENCHMARK_CROSSOVERS:
            Protocol(crossovers=(crossover,))

    def test_unknown_names_are_rejected(self):
        with self.assertRaises(ValueError):
            Protocol(instances=("ftv33",))  # asymmetric, no optimum listed
        with self.assertRaises(ValueError):
            Protocol(crossovers=("NOPE",))


class RunOneTestCase(unittest.TestCase):
    def test_run_is_reproducible_and_scored_with_tsplib_lengths(self):
        first = run_one("gr17", "OX", 3, 5, 10, 1.0, 0.02, 3, True)
        second = run_one("gr17", "OX", 3, 5, 10, 1.0, 0.02, 3, True)
        first.pop("seconds")
        second.pop("seconds")
        self.assertEqual(first, second)
        self.assertEqual(first["optimum"], 2085)
        self.assertGreaterEqual(first["score"], 2085)
        self.assertAlmostEqual(first["gap"], 100.0 * (first["score"] - 2085) / 2085, places=3)

    def test_crossovers_make_a_difference(self):
        # With GRankBestSelector (GSimpleGA's default up to 0.7) both parents are always the best tour, so PMX and
        # OX (two random draws each, identity on equal parents) gave identical runs; the tournament must prevent that.
        pmx = [run_one("fri26", "PMX", seed, 30, 30, 1.0, 0.02, 3, True)["score"] for seed in (1, 2, 3)]
        ox = [run_one("fri26", "OX", seed, 30, 30, 1.0, 0.02, 3, True)["score"] for seed in (1, 2, 3)]
        self.assertNotEqual(pmx, ox)


class RunBenchmarkTestCase(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())

    def test_runs_resume_and_report(self):
        protocol = Protocol(**TINY)
        rows = run_benchmark(protocol, self.directory, workers=1, progress=None)
        self.assertEqual(len(rows), 12)
        self.assertEqual({(row["problem"], row["algorithm"], row["seed"]) for row in rows},
                         {task[:3] for task in protocol.tasks()})

        recorded = json.loads((self.directory / "protocol.json").read_text())
        self.assertEqual(recorded["budget"], protocol.budget())

        # a rerun runs nothing new; one more seed only runs that seed
        lines = []
        run_benchmark(protocol, self.directory, workers=1, progress=lines.append)
        self.assertIn("0 to run", lines[0])
        rows = run_benchmark(Protocol(**dict(TINY, seeds=(1, 2, 3))), self.directory, workers=1, progress=None)
        self.assertEqual(len(rows), 18)
        self.assertEqual(len(read_runs(self.directory)), 18)

        report = write_report(self.directory)
        self.assertIn("| gr17 | 17 | 2085 |", report)
        self.assertIn("Average rank", report)
        self.assertIn("Nemenyi critical difference", report)
        table = (self.directory / "table.tex").read_text()
        self.assertIn(r"\begin{tabular}{lrrrrr}", table)
        self.assertIn("fri26 & 26 & 937 &", table)

    def test_another_budget_is_refused(self):
        run_benchmark(Protocol(**dict(TINY, seeds=(1,))), self.directory, workers=1, progress=None)
        with self.assertRaises(ValueError):
            run_benchmark(Protocol(**dict(TINY, seeds=(1,), generations=6)), self.directory, workers=1,
                          progress=None)

    def test_report_without_runs(self):
        with self.assertRaises(ValueError):
            write_report(self.directory)

    def test_summary_mean_and_std(self):
        rows = [{"problem": "gr17", "algorithm": "OX", "seed": seed, "gap": gap} for seed, gap in ((1, 1.0), (2, 3.0))]
        self.assertEqual(benchmark.summarize(rows), {"gr17": {"OX": (2.0, 2.0 ** 0.5, 2)}})


if __name__ == "__main__":
    unittest.main()
