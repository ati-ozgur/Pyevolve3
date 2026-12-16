"""Example 15 (the literature comparison over mixed sources) and the report parts it added: comparisons with a control and crossover times."""  # noqa: E501

import contextlib
import csv
import importlib.util
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from pyevolve.planning.steel import SlabOrders, comparison, comparison_report, torres_to_slabs
from pyevolve.selections.Selectors import GTournamentSelectorAlternative

from .test_steel_comparison_resume import fake_rows
from .test_steel_external import FIXTURE

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
EXAMPLE = EXAMPLES / "pyevolve_ex_tsp_15_steel_literature_crossover_comparison.py"


def load_example():
    spec = importlib.util.spec_from_file_location("steel_literature_example", EXAMPLE)
    example = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(example)
    return example


def timed_rows(rows):
    """``fake_rows`` with timing columns: the crossover time grows with the crossover's position, plus a jitter."""
    timed = []
    for row in rows:
        position = ["none", "heat", "PMX"].index(row["crossover"])
        timed.append({**row, "crossover_seconds": str(0.5 * position + 0.01 * int(row["seed"])),
                      "crossover_calls": "100", "cpu_seconds": "10", "cpu_model": "test CPU", "code_version": "test"})
    return timed


class LiteratureDatasetsTestCase(TestCase):
    def test_balanced_datasets(self):
        datasets = comparison.literature_datasets()
        self.assertEqual(len(datasets), 27)
        self.assertEqual(len(set(datasets)), 27)
        generated = [name for name in datasets if "synthetic" in name]
        self.assertEqual(len(generated), 12)
        self.assertTrue(all(name.endswith("_seed1") and "_7day_" not in name for name in generated))
        self.assertEqual(sum("csp" in name for name in datasets), 2)
        self.assertEqual([name for name in datasets if name.startswith("torres")],
                         [f"torres2024_{letter}" for letter in "ABCD"])
        self.assertEqual(sum(name.startswith("wroks") for name in datasets), 9)
        self.assertEqual(comparison.select_datasets("article-2026-12-14", mixed=True), datasets)
        self.assertEqual(comparison.select_crossovers("article-2026-12-14"), comparison.ARTICLE_CROSSOVERS)
        with self.assertRaisesRegex(SystemExit, "mixes datasets"):
            comparison.select_datasets("article-2026-12-14")

    def test_plant_rules_per_heat_size(self):
        rules = comparison.LITERATURE_PLANT_RULES
        self.assertEqual(sorted(rules), [150, 200, 250])
        self.assertEqual(rules[150]["max_weight"], 1950)
        self.assertEqual(rules[150]["max_weight"] % 150, 0)
        self.assertEqual({rules[size]["max_weight"] for size in (200, 250)}, {2000})
        self.assertEqual({rule["warmup_length"] for rule in rules.values()}, {5})


class GASettingsTestCase(TestCase):
    """The GA setups differ only in the start unless ``selection=split`` (the v4 and article-2026-12-14 runs)."""

    SETUPS = [("sorted start 20%", 0.2), ("sorted start 50%", 0.5), ("sorted start 100%", 1.0), ("random start", 0.0)]

    def setups(self, text=""):
        ga = comparison.parse_settings(text, comparison.GA_DEFAULTS, "ga")
        return {name: comparison.make_setup(name, ga, share) for name, share in self.SETUPS}

    def test_default_is_the_same_for_every_setup(self):
        setups = self.setups()
        for name, share in self.SETUPS:
            setup = setups[name]
            self.assertEqual(setup["sorted_share"], share)
            self.assertEqual((setup["selector"], setup["tournament_pool"], setup["crossover_rate"]),
                             (GTournamentSelectorAlternative, 3, 0.9), name)

    def test_ranking_for_every_setup(self):
        for setup in self.setups("selection=ranking crossover_rate=0.8").values():
            self.assertEqual((setup["selector"], setup["tournament_pool"], setup["crossover_rate"]), (None, None, 0.8))

    def test_split_is_the_old_setting(self):
        setups = self.setups(comparison.SPLIT_GA)
        for name in ("sorted start 20%", "sorted start 50%", "sorted start 100%"):
            self.assertEqual((setups[name]["selector"], setups[name]["tournament_pool"],
                              setups[name]["crossover_rate"]), (None, None, 0.5))
        self.assertEqual((setups["random start"]["selector"], setups["random start"]["tournament_pool"],
                          setups["random start"]["crossover_rate"]), (GTournamentSelectorAlternative, 3, 0.9))

    def test_bad_and_removed_keys(self):
        with self.assertRaisesRegex(SystemExit, "is not one of"):
            comparison.parse_settings("selection=roulette", comparison.GA_DEFAULTS, "ga")
        with TemporaryDirectory() as directory, self.assertRaises(SystemExit), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            load_example().main(["--ga", "random_crossover_rate=0.9", "--csv", str(Path(directory) / "x.csv")])
        self.assertIn(comparison.SPLIT_GA, err.getvalue())

    def test_old_ga_column_is_upgraded(self):
        old = ("generations=1000 population_size=80 mutation_rate=0.5 sorted_crossover_rate=0.5 "
               "random_crossover_rate=0.9 tournament_pool=3 carbon_aware_distances=1")
        split = comparison.format_settings(comparison.parse_settings(comparison.SPLIT_GA, comparison.GA_DEFAULTS,
                                                                     "ga"))
        self.assertEqual(comparison.upgrade_ga(old), split)
        self.assertEqual(comparison.upgrade_ga(split), split)
        row = comparison.upgrade_row({"setup": "random start", "sorted_share": "0", "ga": old, "data_source": "x"})
        self.assertEqual((row["ga"], row["initial_cost"]), (split, ""))


class ControlAndTimingReportTestCase(TestCase):
    datasets = ["slab_data_a", "slab_data_bb", "slab_data_ccc", "slab_data_dddd"]

    def test_control_comparisons(self):
        rows = fake_rows(self.datasets, [1, 2, 3])
        comparisons = comparison_report.control_comparisons(rows, ["heat", "none"])
        # 2 setups x 2 modes x 2 controls
        self.assertEqual(len(comparisons), 8)
        first = comparisons[0]
        self.assertEqual((first.title, first.control), ("random start, direct mode", "heat"))
        self.assertEqual(first.name, "random_start_direct_vs_heat")
        # none is always best (rank 1), PMX worst (rank 3): heat is in the middle
        ranks = first.result.average_ranks
        self.assertEqual(ranks, {"none": 1.0, "heat": 2.0, "PMX": 3.0})
        self.assertEqual([test.algorithm for test in first.result.tests], ["none", "PMX"])
        out = io.StringIO()
        comparison_report.print_control_comparison(first, out=out)
        self.assertIn("### heat against every crossover: random start, direct mode", out.getvalue())
        self.assertIn("Bonferroni-Dunn critical difference", out.getvalue())
        rows_out = comparison_report.control_rows(comparisons)
        self.assertEqual(len(rows_out), 8 * 2)
        self.assertEqual({row["mode"] for row in rows_out}, {"direct", "order"})
        self.assertEqual(set(rows_out[0]), set(comparison_report.CONTROL_FIELDS))
        missing = comparison_report.control_comparisons(rows, ["CX"])
        self.assertTrue(all(item.result is None for item in missing))

    def test_none_once_in_the_overall_comparison(self):
        datasets = ["slab_data_a", "slab_data_bb", "slab_data_ccc"]
        rows = fake_rows(datasets, [1, 2, 3])  # none: the same cost in both modes
        self.assertTrue(comparison_report.mode_free(rows))
        overall = comparison_report.cd_comparisons(rows)[-1].result.average_ranks
        self.assertIn("random start, none", overall)
        self.assertNotIn("random start, direct none", overall)
        changed = [{**row, "cost": str(float(row["cost"]) + 1)}
                   if (row["crossover"], row["mode"], row["seed"]) == ("none", "order", "2") else row for row in rows]
        self.assertFalse(comparison_report.mode_free(changed))
        overall = comparison_report.cd_comparisons(changed)[-1].result.average_ranks
        self.assertIn("random start, direct none", overall)
        self.assertIn("random start, order none", overall)

    def test_timing_table_and_time_comparisons(self):
        rows = timed_rows(fake_rows(self.datasets, [1, 2]))
        out = io.StringIO()
        comparison_report.print_timing_table(rows, out)
        self.assertIn("| order | PMX | 16 | 10.", out.getvalue())
        time_cd = comparison_report.cd_comparisons(rows, value="crossover_seconds")
        self.assertEqual(time_cd[0].title, "random start, direct mode (time in the crossover)")
        self.assertEqual(time_cd[0].name, "time_random_start_direct")
        self.assertEqual(time_cd[0].result.average_ranks["none"], 1.0)
        out = io.StringIO()
        comparison_report.print_timing_table(fake_rows(self.datasets, [1]), out)
        self.assertIn("No run recorded its crossover time", out.getvalue())

    def test_report_with_controls_and_timing(self):
        rows = [{**row, "violations": "0", "splits": "0", "generations": "5", "target_generations": "5",
                 "seconds": "1", "plant_rules": "p", "costs": "c", "ga": "g"}
                for row in timed_rows(fake_rows(self.datasets, [1, 2]))]
        rows = [{**row, "data_source": "source A" if row["dataset"] == "slab_data_a" else "source B"} for row in rows]
        out = io.StringIO()
        with TemporaryDirectory() as directory:
            path = os.path.join(directory, "control.csv")
            comparison_report.print_report(rows, out, mixed=True, controls=["heat", "none"], control_csv=path,
                                           timing=True)
            with open(path, newline="") as csv_file:
                tests = list(csv.DictReader(csv_file))
        report = out.getvalue()
        self.assertIn("### Data sources", report)
        self.assertIn("| source A | 1 | a |", report)
        self.assertIn("**CPU models:** `test CPU`", report)
        self.assertIn("### Time in the crossovers", report)
        self.assertIn("### none against every crossover: sorted start, order mode (time in the crossover)", report)
        self.assertEqual({row["value"] for row in tests}, {"cost", "crossover_seconds"})
        self.assertEqual(len(tests), 2 * 4 * 2 * 2)  # values x (setup, mode) x controls x other crossovers
        with self.assertRaisesRegex(SystemExit, "different settings"):
            comparison_report.print_report(rows, io.StringIO())  # without mixed, two sources are refused


class LiteratureExampleTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.example = load_example()

    def setUp(self):
        comparison._MODELS.clear()

    def run_example(self, directory, *arguments):
        out = io.StringIO()
        orders = SlabOrders(torres_to_slabs(FIXTURE))
        cwd = os.getcwd()
        os.chdir(directory)
        try:
            with contextlib.ExitStack() as stack:
                stack.enter_context(mock.patch.object(comparison, "load_external_orders", return_value=orders))
                stack.enter_context(mock.patch.object(comparison, "download_datasets"))
                stack.enter_context(contextlib.redirect_stdout(out))
                self.example.main(list(arguments))
        finally:
            os.chdir(cwd)
        return out.getvalue()

    def test_mixed_run_records_sources_timing_and_version(self):
        arguments = ["--heat-size", "150", "--dataset", "80 torres2024_A", "--mode", "order", "--crossover",
                     "none heat PMX", "--ga", "generations=2 population_size=10", "--seeds", "1", "2",
                     "--sorted-share", "0.5", "--workers", "1"]
        with TemporaryDirectory() as directory:
            out = self.run_example(directory, *arguments)
            path = Path(directory) / "steel_literature_comparison_150t.csv"
            with open(path, newline="") as csv_file:
                rows = list(csv.DictReader(csv_file))
            again = self.run_example(directory, *arguments)  # resumes: nothing left to run
        self.assertEqual(len(rows), 2 * 2 * 3 * 2)  # datasets x setups x crossovers x seeds
        self.assertIn("24 runs selected, 24 already in", again)
        self.assertEqual({row["plant_rules"] for row in rows}, {"max_weight=1950 heat_size=150 warmup_length=5"})
        self.assertEqual(len({row["data_source"] for row in rows}), 2)
        self.assertEqual({row["setup"] for row in rows}, {"sorted start 50%", "random start"})
        for row in rows:
            self.assertGreaterEqual(float(row["crossover_seconds"]), 0)
            self.assertGreater(int(row["crossover_calls"]), 0)
            self.assertGreaterEqual(float(row["cpu_seconds"]), 0)  # a tiny run may take under a millisecond
            self.assertTrue(row["cpu_model"])
            self.assertTrue(row["code_version"].startswith("pyevolve "))
            # the best start, before any generation; elitism keeps the best, so the GA ends at or below it
            self.assertGreaterEqual(float(row["initial_cost"]), float(row["cost"]))
        self.assertEqual({row["ga"] for row in rows},
                         {"generations=2 population_size=10 mutation_rate=0.5 selection=tournament tournament_pool=3 "
                          "crossover_rate=0.9 sorted_crossover_rate=none carbon_aware_distances=1"})
        self.assertIn("### Data sources", out)
        self.assertIn("### heat against every crossover: random start, order mode", out)
        self.assertIn("### none against every crossover", out)
        self.assertIn("### Time in the crossovers", out)

    def test_plant_rules_are_set_by_the_heat_size(self):
        with TemporaryDirectory() as directory, self.assertRaises(SystemExit), \
                contextlib.redirect_stderr(io.StringIO()):
            self.run_example(directory, "--plant-rules", "heat_size=100")
