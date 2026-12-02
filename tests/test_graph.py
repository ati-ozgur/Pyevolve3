import contextlib
import io
import os
import tempfile
from unittest import TestCase

from pyevolve import DBAdapters, GSimpleGA
from pyevolve.representations import G1DList


class GraphCommandTestCase(TestCase):
    """The graph types of the ``pyevolve_graph`` command, on a small database of two evolutions."""

    def setUp(self):
        try:
            import matplotlib
        except ImportError:
            self.skipTest("matplotlib is not installed")
        matplotlib.use("Agg")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old_cwd = os.getcwd()
        os.chdir(tmp.name)
        self.addCleanup(os.chdir, old_cwd)
        for identify in ("a", "b"):
            genome = G1DList.G1DList(5)
            genome.evaluator.set(lambda chromosome: sum(chromosome) + 1)
            ga = GSimpleGA.GSimpleGA(genome)
            ga.setGenerations(5)
            ga.setDBAdapter(DBAdapters.DBSQLite(identify=identify, resetDB=False, commit_freq=1, frequency=1))
            ga.evolve()

    def _main(self, *argv):
        from pyevolve.graph import main
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            main(list(argv))

    def _error(self, *argv):
        with self.assertRaises(SystemExit) as raised:
            self._main(*argv)
        self.assertEqual(raised.exception.code, 2)

    def test_named_graph_types(self):
        # without a display every graph is saved as pyevolve_<option name>.png
        for option in ("--errorbars-raw", "--errorbars-fitness", "--stats-raw", "--stats-fitness", "--diff",
                       "--hm-raw", "--hm-fitness"):
            with self.subTest(option=option):
                self._main("-i", "a", option)
                self.assertTrue(os.path.exists("pyevolve_%s.png" % option[2:].replace("-", "_")))
        self._main("-i", "a,b", "--compare-fitness", "-o", "compare")
        self.assertTrue(os.path.exists("compare.png"))

    def test_all_and_all_files(self):
        names = ["errorbars_raw", "errorbars_fitness", "stats_raw", "stats_fitness", "diff"]
        self._main("-i", "a", "--all")  # no display: saved as pyevolve_<graph>.png
        self.assertEqual(sorted(name for name in os.listdir() if name.endswith(".png")),
                         sorted("pyevolve_%s.png" % name for name in names))
        self._main("-i", "a", "--all-files", "-e", "svg")
        self.assertEqual(sorted(os.listdir("graphs_a")), sorted("a_%s.svg" % name for name in names))

    def test_errors(self):
        self._error("-i", "a", "-1")  # the digit options of version 0.7 are gone
        self._error("-i", "a")  # no graph type
        self._error("-i", "a", "--all", "-o", "out")
        self._error("-i", "a", "--stats-raw", "--diff", "-o", "out")  # the second graph would overwrite the first
        self._error("-i", "a", "--hm-raw", "--hm-fitness", "-o", "out")
        self._main("-i", "a", "--stats-raw", "--diff")  # fine without -o: one file per graph
        self.assertTrue(os.path.exists("pyevolve_stats_raw.png") and os.path.exists("pyevolve_diff.png"))
        self._error("-i", "a", "--stats-raw", "--hm-raw")
        self._error("-i", "a,b", "--diff", "--compare-raw")
        self._error("-i", "a", "--diff", "extra")

    def test_plot_function_names(self):
        from pyevolve import graph
        for name in ("graph_errorbars_raw", "graph_errorbars_fitness", "graph_stats_raw", "graph_stats_fitness",
                     "graph_diff", "graph_compare_raw", "graph_compare_fitness", "graph_hm_raw", "graph_hm_fitness"):
            self.assertTrue(callable(getattr(graph, name)), name)
        for name in ("graph_maxmin_raw", "graph_diff_raw", "graph_pop_heatmap_raw"):  # removed in 0.8
            self.assertFalse(hasattr(graph, name), name)
