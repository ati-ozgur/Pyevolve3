import csv
import os
import tempfile
from unittest import TestCase

from pyevolve import cd_diagram, score_loaders, statistical_tests

from .test_statistical_tests import DEMSAR_ALGORITHMS, DEMSAR_AUC, demsar_table


class CDTestCase(TestCase):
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


class ReExportTestCase(TestCase):
    def test_moved_names_are_re_exported(self):
        self.assertIs(cd_diagram.holm, statistical_tests.holm)
        self.assertIs(cd_diagram.compare_with_control, statistical_tests.compare_with_control)
        self.assertIs(cd_diagram.load_scores, score_loaders.load_scores)
        self.assertIs(cd_diagram.ScoreRecord, score_loaders.ScoreRecord)
        for name in cd_diagram.__all__:
            self.assertTrue(hasattr(cd_diagram, name), name)
