import csv
import os
import sqlite3
import tempfile
from unittest import TestCase

from pyevolve import Consts
from pyevolve import cd_diagram

# Scores of four algorithms on 14 problems (higher is better), made up
# so that the average ranks are those of the worked example in Demšar (2006), Section 3.2.4:
# 3.143, 2.000, 2.893, 1.964 (rank sums 44, 28, 40.5, 27.5)
DEMSAR_ALGORITHMS = ("C4.5", "C4.5+m", "C4.5+cf", "C4.5+m+cf")
DEMSAR_AUC = {
    "p01": (0.763, 0.768, 0.771, 0.798),
    "p02": (0.599, 0.591, 0.590, 0.569),
    "p03": (0.954, 0.971, 0.968, 0.967),
    "p04": (0.628, 0.661, 0.654, 0.657),
    "p05": (0.882, 0.888, 0.886, 0.898),
    "p06": (0.936, 0.931, 0.916, 0.931),
    "p07": (0.661, 0.668, 0.609, 0.685),
    "p08": (0.583, 0.583, 0.563, 0.625),
    "p09": (0.775, 0.838, 0.866, 0.875),
    "p10": (1.000, 1.000, 1.000, 1.000),
    "p11": (0.940, 0.962, 0.965, 0.962),
    "p12": (0.619, 0.666, 0.614, 0.669),
    "p13": (0.972, 0.981, 0.976, 0.975),
    "p14": (0.957, 0.978, 0.946, 0.970),
}
DEMSAR_AVERAGE_RANKS = {"C4.5": 44 / 14, "C4.5+m": 28 / 14, "C4.5+cf": 40.5 / 14, "C4.5+m+cf": 27.5 / 14}


def demsar_table():
    return {problem: dict(zip(DEMSAR_ALGORITHMS, scores)) for problem, scores in DEMSAR_AUC.items()}


def stats_row(raw_max, raw_min):
    """Statistics values in ``Statistics.asTuple()`` order."""
    return (raw_max, raw_min, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)


# identify -> [(generation, rawMax, rawMin)]
RUNS = {
    "A@p1#1": [(0, 9.0, 5.0), (10, 9.0, 1.0)],
    "A@p1#2": [(0, 9.0, 5.0), (10, 9.0, 3.0)],
    "B@p1": [(0, 9.0, 6.0), (10, 9.0, 4.0)],
    "A@p2": [(0, 9.0, 7.0), (10, 9.0, 6.0)],
    "B@p2": [(0, 9.0, 8.0), (10, 9.0, 2.0)],
    "no_separator": [(0, 9.0, 1.0)],
}


class RankingTestCase(TestCase):
    def test_rank_values_ties_get_average_rank(self):
        self.assertEqual(cd_diagram.rank_values([10, 30, 20, 20]), [1.0, 4.0, 2.5, 2.5])
        self.assertEqual(cd_diagram.rank_values([10, 30, 20, 20], minimize=False), [4.0, 1.0, 2.5, 2.5])
        self.assertEqual(cd_diagram.rank_values([5, 5, 5]), [2.0, 2.0, 2.0])

    def test_average_ranks_demsar_example(self):
        result = cd_diagram.average_ranks(demsar_table(), minimize=False)
        for algorithm, rank in DEMSAR_AVERAGE_RANKS.items():
            self.assertAlmostEqual(result.average_ranks[algorithm], rank)
        self.assertAlmostEqual(result.average_ranks["C4.5+cf"], 2.893, places=3)
        self.assertEqual(len(result.problems), 14)
        self.assertEqual(result.dropped_problems, {})

    def test_average_ranks_drops_incomplete_problems(self):
        table = {"p1": {"A": 1, "B": 2}, "p2": {"A": 2, "B": 1}, "p3": {"A": 1}}
        result = cd_diagram.average_ranks(table)
        self.assertEqual(result.problems, ["p1", "p2"])
        self.assertEqual(result.dropped_problems, {"p3": ["B"]})
        self.assertEqual(result.average_ranks, {"A": 1.5, "B": 1.5})

    def test_average_ranks_needs_two_algorithms_and_problems(self):
        with self.assertRaises(ValueError):
            cd_diagram.average_ranks({"p1": {"A": 1}, "p2": {"A": 2}})
        with self.assertRaises(ValueError):
            cd_diagram.average_ranks({"p1": {"A": 1, "B": 2}})


class StatisticsTestCase(TestCase):
    def test_friedman_demsar_example(self):
        friedman = cd_diagram.friedman_test(DEMSAR_AVERAGE_RANKS.values(), 14)
        self.assertAlmostEqual(friedman.chi2, 9.28, places=2)
        self.assertAlmostEqual(friedman.f_statistic, 3.69, places=2)
        # F(3, 39) critical value at 0.05 is 2.85, so the null hypothesis is rejected
        self.assertLess(friedman.f_pvalue, 0.05)
        self.assertLess(friedman.chi2_pvalue, 0.05)

    def test_nemenyi_q_alpha_matches_demsar_table(self):
        table = {
            0.05: (1.960, 2.343, 2.569, 2.728, 2.850, 2.949, 3.031, 3.102, 3.164),
            0.10: (1.645, 2.052, 2.291, 2.459, 2.589, 2.693, 2.780, 2.855, 2.920),
        }
        for alpha, values in table.items():
            for k, value in enumerate(values, start=2):
                with self.subTest(alpha=alpha, k=k):
                    self.assertAlmostEqual(cd_diagram.nemenyi_q_alpha(k, alpha), value, delta=0.0011)

    def test_critical_difference_demsar_example(self):
        self.assertAlmostEqual(cd_diagram.critical_difference(4, 14, 0.05), 1.25, places=2)
        self.assertAlmostEqual(cd_diagram.critical_difference(4, 14, 0.10), 1.12, places=2)

    def test_chi2_and_f_survival_functions(self):
        # chi2 with 2 degrees of freedom: sf(x) = exp(-x / 2)
        self.assertAlmostEqual(cd_diagram.chi2_sf(3.0, 2), 0.22313016, places=7)
        self.assertAlmostEqual(cd_diagram.chi2_sf(0.0, 3), 1.0)
        # F(2, 10): sf(x) = (1 + 2x / 10) ** -5
        self.assertAlmostEqual(cd_diagram.f_sf(10.0, 2, 10), 3.0 ** -5, places=10)
        self.assertEqual(cd_diagram.f_sf(float("inf"), 3, 39), 0.0)

    def test_cliques(self):
        ranks = {"A": 1.0, "B": 1.5, "C": 2.4, "D": 3.9}
        self.assertEqual(cd_diagram.cliques(ranks, 1.6), [["A", "B", "C"], ["C", "D"]])
        # a difference equal to the CD is significant
        self.assertEqual(cd_diagram.cliques(ranks, 1.5), [["A", "B", "C"]])
        self.assertEqual(cd_diagram.cliques(ranks, 0.1), [])
        self.assertEqual(cd_diagram.cliques(ranks, 10), [["A", "B", "C", "D"]])

    def test_compute_cd_demsar_example(self):
        # alpha = 0.05: the largest difference, 3.143 - 1.964 = 1.179, is below CD = 1.25
        result = cd_diagram.compute_cd(demsar_table(), minimize=False)
        self.assertAlmostEqual(result.cd, 1.25, places=2)
        self.assertEqual(result.cliques, [["C4.5+m+cf", "C4.5+m", "C4.5+cf", "C4.5"]])
        self.assertIn("CD = 1.2536", cd_diagram.format_cd_report(result))
        # alpha = 0.10: CD = 1.12, so C4.5 is worse than C4.5+m and C4.5+m+cf
        result = cd_diagram.compute_cd(demsar_table(), minimize=False, alpha=0.10)
        self.assertEqual(result.cliques, [["C4.5+m+cf", "C4.5+m", "C4.5+cf"], ["C4.5+cf", "C4.5"]])


class LoadingTestCase(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def path(self, name):
        return os.path.join(self.tmp.name, name)

    def write_sqlite(self):
        dbfile = self.path("pyevolve.db")
        conn = sqlite3.connect(dbfile)
        conn.execute("create table %s(identify text, generation integer, rawMax real, rawMin real, rawAve real, "
                     "rawDev real, rawVar real, fitMax real, fitMin real, fitAve real)" % Consts.CDefSQLiteDBTable)
        for identify, rows in RUNS.items():
            for generation, raw_max, raw_min in rows:
                conn.execute("insert into %s values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)" % Consts.CDefSQLiteDBTable,
                             (identify, generation) + stats_row(raw_max, raw_min))
        conn.commit()
        conn.close()
        return dbfile

    def write_db_csv(self):
        filename = self.path("pyevolve.csv")
        with open(filename, "w", newline="") as file:
            writer = csv.writer(file, delimiter=";")
            for identify, rows in RUNS.items():
                for generation, raw_max, raw_min in rows:
                    writer.writerow((identify, generation) + stats_row(raw_max, raw_min))
        return filename

    def test_parse_identify(self):
        self.assertEqual(cd_diagram.parse_identify("PMX@berlin52#3"), ("PMX", "berlin52"))
        self.assertEqual(cd_diagram.parse_identify("PMX@berlin52"), ("PMX", "berlin52"))
        self.assertEqual(cd_diagram.parse_identify("PMX|eil51", "|"), ("PMX", "eil51"))
        self.assertIsNone(cd_diagram.parse_identify("PMX_berlin52"))
        self.assertIsNone(cd_diagram.parse_identify("@berlin52"))

    def check_db_records(self, records):
        self.assertEqual(sorted(records), sorted([
            cd_diagram.ScoreRecord("p1", "A", 1.0), cd_diagram.ScoreRecord("p1", "A", 3.0),
            cd_diagram.ScoreRecord("p1", "B", 4.0), cd_diagram.ScoreRecord("p2", "A", 6.0),
            cd_diagram.ScoreRecord("p2", "B", 2.0),
        ]))

    def test_load_sqlite_uses_last_generation(self):
        self.check_db_records(cd_diagram.load_scores(self.write_sqlite(), minimize=True))

    def test_load_db_csv_uses_last_generation(self):
        self.check_db_records(cd_diagram.load_scores(self.write_db_csv(), minimize=True))

    def test_load_db_formats_score_column_and_patterns(self):
        for filename in (self.write_sqlite(), self.write_db_csv()):
            with self.subTest(filename=filename):
                records = cd_diagram.load_scores(filename, patterns=["*@p2"])
                self.assertEqual(sorted(records), [cd_diagram.ScoreRecord("p2", "A", 9.0),
                                                   cd_diagram.ScoreRecord("p2", "B", 9.0)])
                with self.assertRaises(ValueError):
                    cd_diagram.load_scores(filename, score_column="nope")

    def test_load_long_csv(self):
        filename = self.path("results.csv")
        with open(filename, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["problem", "algorithm", "crossover_method", "score"])
            writer.writerow(["eil51", "PMX+Swap", "PMX", "430.5"])
            writer.writerow(["eil51", "OX+Swap", "OX", "440"])
        self.assertEqual(cd_diagram.load_scores(filename), [
            cd_diagram.ScoreRecord("eil51", "PMX+Swap", 430.5), cd_diagram.ScoreRecord("eil51", "OX+Swap", 440.0),
        ])
        self.assertEqual(cd_diagram.load_scores(filename, algorithm_column="crossover_method", patterns=["O*"]),
                         [cd_diagram.ScoreRecord("eil51", "OX", 440.0)])
        with self.assertRaises(ValueError):
            cd_diagram.load_scores(filename, algorithm_column="mutation_method")

    def test_build_score_table_aggregates_runs(self):
        records = cd_diagram.load_scores(self.write_sqlite(), minimize=True)
        self.assertEqual(cd_diagram.build_score_table(records), {"p1": {"A": 2.0, "B": 4.0},
                                                                 "p2": {"A": 6.0, "B": 2.0}})
        records.append(cd_diagram.ScoreRecord("p1", "A", 10.0))
        self.assertEqual(cd_diagram.build_score_table(records, "median")["p1"]["A"], 3.0)
        with self.assertRaises(ValueError):
            cd_diagram.build_score_table(records, "max")


class GraphTestCase(TestCase):
    def setUp(self):
        try:
            import matplotlib
        except ImportError:
            self.skipTest("matplotlib is not installed")
        matplotlib.use("Agg")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_graph_cd_diagram_writes_file(self):
        from pyevolve.graph import graph_cd_diagram
        result = cd_diagram.compute_cd(demsar_table(), minimize=False)
        filename = os.path.join(self.tmp.name, "cd.png")
        graph_cd_diagram(result.average_ranks, result.cd, result.cliques, note="note", filesave=filename)
        self.assertGreater(os.path.getsize(filename), 0)

    def test_main_cd_from_long_csv(self):
        from pyevolve.graph import main
        filename = os.path.join(self.tmp.name, "results.csv")
        with open(filename, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["problem", "algorithm", "score"])
            for problem, scores in DEMSAR_AUC.items():
                for algorithm, score in zip(DEMSAR_ALGORITHMS, scores):
                    writer.writerow([problem, algorithm, score])
        outfile = os.path.join(self.tmp.name, "cd")
        main(["--cd", "-f", filename, "-o", outfile, "-e", "svg"])
        self.assertTrue(os.path.exists(outfile + ".svg"))


class PairwiseTestCase(TestCase):
    def test_mann_whitney_exact_matches_scipy(self):
        # reference values from scipy.stats.mannwhitneyu(..., method="exact")
        result = cd_diagram.mann_whitney_u([1, 2, 3], [4, 5, 6])
        self.assertEqual((result.u, result.exact), (0.0, True))
        self.assertAlmostEqual(result.pvalue, 0.1)  # the smallest p-value with 3 runs each
        result = cd_diagram.mann_whitney_u([1.1, 2.2, 3.5, 4, 8, 9], [5, 6, 7, 10, 11, 12])
        self.assertEqual(result.u, 6.0)
        self.assertAlmostEqual(result.pvalue, 0.06493506493506493)
        result = cd_diagram.mann_whitney_u(list(range(30)), [x + 10.5 for x in range(30)])
        self.assertTrue(result.exact)
        self.assertAlmostEqual(result.pvalue, 7.215017756201367e-05, places=12)

    def test_mann_whitney_normal_approximation_matches_scipy(self):
        # scipy.stats.mannwhitneyu(..., method="asymptotic") (continuity and tie correction)
        result = cd_diagram.mann_whitney_u(list(range(30)), [x + 10.5 for x in range(30)], exact_limit=0)
        self.assertFalse(result.exact)
        self.assertAlmostEqual(result.pvalue, 0.00012477053789099933, places=12)
        result = cd_diagram.mann_whitney_u([1, 1, 2], [2, 3, 3])  # ties: always the approximation
        self.assertFalse(result.exact)
        self.assertAlmostEqual(result.pvalue, 0.11014892418594699, places=12)
        self.assertEqual(cd_diagram.mann_whitney_u([5, 5], [5, 5]).pvalue, 1.0)
        with self.assertRaises(ValueError):
            cd_diagram.mann_whitney_u([], [1])

    def test_vargha_delaney_a12(self):
        self.assertAlmostEqual(cd_diagram.vargha_delaney_a12([1, 2, 3], [2, 3, 4]), 2 / 9)
        self.assertEqual(cd_diagram.vargha_delaney_a12([1, 2], [1, 2]), 0.5)
        self.assertEqual(cd_diagram.a12_magnitude(0.52), "negligible")
        self.assertEqual(cd_diagram.a12_magnitude(0.4), "small")
        self.assertEqual(cd_diagram.a12_magnitude(0.67), "medium")
        self.assertEqual(cd_diagram.a12_magnitude(0.0), "large")

    def test_holm(self):
        self.assertEqual(cd_diagram.holm([0.01, 0.04, 0.03, 0.005]), [0.03, 0.06, 0.06, 0.02])
        self.assertEqual(cd_diagram.holm([0.5, 0.9]), [1.0, 1.0])
        self.assertEqual(cd_diagram.holm([]), [])
