import argparse
import contextlib
import csv
import importlib.util
import io
import os
from pyevolve.planning.steel import comparison, comparison_report
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "pyevolve_ex_tsp_14_steel_crossover_comparison.py"
# a tiny comparison: 2 setups x 2 crossovers x 2 seeds of the 80-order dataset, a few generations, one process
ARGS = ["--dataset", "80", "--mode", "order", "--crossover", "none OX", "--ga", "generations=2 population_size=10",
        "--seeds", "1", "2", "--workers", "1", "--sorted-share", "0.2"]


def load_example():
    spec = importlib.util.spec_from_file_location("steel_comparison_example", EXAMPLE)
    example = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(example)
    return example


def read_rows(path):
    """The rows of a results file by run, without the times (which differ between runs)."""
    times = {"seconds", "crossover_seconds", "cpu_seconds"}
    with open(path, newline="") as csv_file:
        return {row["identify"]: {key: value for key, value in row.items() if key not in times}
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
            path = Path(directory) / comparison.DEFAULT_CSV  # written by default, in the current directory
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
            rows = read_rows(Path(directory) / comparison.DEFAULT_CSV)
            (row,) = rows.values()
            self.assertEqual(row["stop_reason"], "time limit")
            self.assertLess(int(row["generations"]), int(row["target_generations"]))

    def test_other_settings_or_columns_are_refused(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "runs.csv"
            row = dict.fromkeys(comparison.CSV_FIELDS, "x")
            row.update(identify="a", ga="generations=999", plant_rules="", costs="", max_minutes="50")
            with open(path, "w", newline="") as csv_file:
                writer = csv.DictWriter(csv_file, fieldnames=comparison.CSV_FIELDS)
                writer.writeheader()
                writer.writerow(row)
            with self.assertRaisesRegex(SystemExit, "other settings"):
                self.run_example(directory, "--csv", "runs.csv")
            path.write_text("dataset,cost\n80,1\n")  # an old results file
            with self.assertRaisesRegex(SystemExit, "other columns"):
                self.run_example(directory, "--csv", "runs.csv")
            path.write_text("")
            self.assertEqual(comparison.read_finished_rows(str(path)), [])

    def test_heat_igx_direct_and_no_time_limit(self):
        with TemporaryDirectory() as directory:
            self.run_example(directory, "--mode", "direct", "--crossover", "heatIGX", "--seeds", "1",
                             "--setup", "random start", "--max-minutes", "none")
            rows = read_rows(Path(directory) / comparison.DEFAULT_CSV)
            (row,) = rows.values()
            self.assertEqual((row["mode"], row["crossover"], row["max_minutes"], row["stop_reason"]),
                             ("direct", "heatIGX", "none", "generations"))
            self.assertEqual(row["identify"], "random_start_direct_heatIGX@csp_80orders#1")

    def test_heat_variants_in_both_modes(self):
        # heatChain and heatInsert, the ablation of heatIGX, run in direct and order mode with the distances
        self.assertEqual(comparison.HEAT_VARIANTS["heatChain"], ("igx", "carbon"))
        self.assertEqual(comparison.HEAT_VARIANTS["heatInsert"], ("parent", "distance"))
        self.assertLessEqual({"heatIGX", "heatChain", "heatInsert"}, comparison.DISTANCE_CROSSOVERS)
        self.assertNotIn("heat", comparison.DISTANCE_CROSSOVERS)
        with TemporaryDirectory() as directory:
            self.run_example(directory, "--mode", "all", "--crossover", "heatChain heatInsert", "--seeds", "1",
                             "--setup", "random start")
            rows = read_rows(Path(directory) / comparison.DEFAULT_CSV)
            self.assertEqual(sorted((row["mode"], row["crossover"]) for row in rows.values()),
                             [("direct", "heatChain"), ("direct", "heatInsert"),
                              ("order", "heatChain"), ("order", "heatInsert")])

    def test_heat_variants_get_their_options(self):
        model = comparison.make_model(comparison.select_datasets("80")[0], comparison.PLANT_RULE_DEFAULTS,
                                      comparison.COST_DEFAULTS)
        order_matrix = model.distance_matrix()
        built = []

        def recording(name):
            def factory(slab_orders, **arguments):
                built.append((name, arguments))
                return comparison.no_recombination
            return factory

        budget = {"order_matrix": order_matrix, "slab_matrix": "slab matrix"}
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.object(comparison, "make_order_heat_crossover", recording("order")))
            stack.enter_context(patch.object(comparison, "make_heat_crossover", recording("direct")))
            for name in ("heat", "heatIGX", "heatChain", "heatInsert"):
                for mode in ("order", "direct"):
                    genome = comparison.G1DList.G1DList(3)
                    slab_matrix = budget["slab_matrix"] if name != "heat" else None
                    comparison.set_crossover(genome, model, comparison.CROSSOVERS[name], mode,
                                          {**budget, "slab_matrix": slab_matrix})
        options = [(name, arguments["rest_sequence"], arguments["insertion"], arguments["distance_matrix"] is not None)
                   for name, arguments in built]
        self.assertEqual(options, [("order", "parent", "carbon", False), ("direct", "parent", "carbon", False),
                                   ("order", "igx", "distance", True), ("direct", "igx", "distance", True),
                                   ("order", "igx", "carbon", True), ("direct", "igx", "carbon", True),
                                   ("order", "parent", "distance", True), ("direct", "parent", "distance", True)])

    def test_format_duration(self):
        self.assertEqual(comparison.format_duration(12), "12s")
        self.assertEqual(comparison.format_duration(250), "4m10s")
        self.assertEqual(comparison.format_duration(4000), "1h06m")


def fake_rows(datasets, seeds, setups=("sorted start", "random start"), modes=("direct", "order"),
              crossovers=("none", "heat", "PMX")):
    """Result rows without running the GA: the cost grows with the crossover's position, plus a seed jitter."""
    rows = []
    for dataset in datasets:
        for setup in setups:
            for mode in modes:
                for position, crossover in enumerate(crossovers):
                    for seed in seeds:
                        rows.append({"dataset": dataset, "slabs": "100", "setup": setup, "mode": mode,
                                     "crossover": crossover, "seed": str(seed),
                                     "cost": str(1000 * position + 10 * seed + len(dataset)),
                                     "stop_reason": "generations"})
    return rows


class SteelComparisonReportTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.example = load_example()

    def test_cd_problems_are_datasets_not_seeds(self):
        datasets = ["slab_data_a", "slab_data_bb", "slab_data_ccc", "slab_data_dddd"]
        three = comparison_report.cd_comparisons(fake_rows(datasets, [1, 2, 3]))
        ten = comparison_report.cd_comparisons(fake_rows(datasets, range(1, 11)))
        self.assertEqual([comparison.title for comparison in three],
                         ["random start, direct mode", "random start, order mode", "sorted start, direct mode",
                          "sorted start, order mode", "overall (GA setup + mode + crossover)"])
        for few, many in zip(three, ten):
            # more seeds do not change N: one problem per dataset
            self.assertEqual(len(few.result.problems), len(datasets))
            self.assertEqual(len(many.result.problems), len(datasets))
            self.assertEqual(few.result.cd, many.result.cd)
            self.assertEqual((few.seeds, many.seeds), ((3, 3), (10, 10)))
        self.assertEqual(sorted(three[0].result.average_ranks), ["PMX", "heat", "none"])
        # setup x (mode x crossover, none once: its fake costs are the same in both modes)
        self.assertEqual(len(three[-1].result.average_ranks), 2 * (2 * 2 + 1))
        self.assertIn("random start, order heat", three[-1].result.average_ranks)

    def test_cd_aggregate_median_and_left_out(self):
        rows = fake_rows(["slab_data_a", "slab_data_bb"], [1, 2, 3], setups=["sorted start"], modes=["order"])
        rows = [row for row in rows if not (row["crossover"] == "PMX" and row["dataset"] == "slab_data_bb")]
        rows[0]["cost"] = "1e9"  # an outlier: the median ignores it
        (comparison,) = comparison_report.cd_comparisons(rows, aggregate="median")
        self.assertEqual(comparison.left_out, ["PMX"])
        self.assertEqual(comparison.result.average_ranks, {"none": 1.0, "heat": 2.0})
        out = io.StringIO()
        comparison_report.print_cd_comparison(comparison, "median", out=out)
        self.assertIn("N = 2 datasets, k = 2 algorithms", out.getvalue())
        self.assertIn("median over its 3 GA seeds", out.getvalue())

    def test_pairwise_tests(self):
        rows = fake_rows(["slab_data_a", "slab_data_bb"], range(1, 11), setups=["sorted start"])
        tests = comparison_report.pairwise_tests(rows, ["none"])
        # per dataset: direct none and order none against the 5 other algorithms, the pair of both once
        self.assertEqual(len(tests), 2 * (5 + 4))
        test = next(test for test in tests if test["reference"] == "direct none" and test["other"] == "direct heat")
        self.assertEqual((test["a12"], test["magnitude"], test["result"]), (0.0, "large", "better"))
        self.assertAlmostEqual(test["p"], 2 / 184756)  # exact: 10 + 10 values, completely separated
        self.assertTrue(test["exact"])
        self.assertLessEqual(test["p_holm"], 9 * test["p"])
        same = next(test for test in tests if test["reference"] == "direct none" and test["other"] == "order none")
        self.assertEqual((same["a12"], same["result"]), (0.5, "no difference"))
        self.assertEqual(same["p_holm"], 1.0)
        out = io.StringIO()
        comparison_report.print_pairwise_summary(tests, out=out)
        self.assertIn("| sorted start | direct none | direct heat | 2 | 0 | 0 | 2 |", out.getvalue())

    def test_stop_reasons_are_flagged(self):
        rows = fake_rows(["slab_data_a"], [1, 2], setups=["sorted start"], modes=["direct"])
        out = io.StringIO()
        comparison_report.print_stop_reasons(rows, out)
        self.assertIn("All 6 runs reached their generations", out.getvalue())
        rows[0]["stop_reason"] = "time limit"
        out = io.StringIO()
        comparison_report.print_stop_reasons(rows, out)
        self.assertIn("Warning: 1 of 6 runs did not reach their generations", out.getvalue())
        self.assertIn("| direct | none | time limit | 1 |", out.getvalue())

    def test_seeds_minutes_and_shards(self):
        self.assertEqual(comparison.parse_seeds(["1-3", "7,2"]), [1, 2, 3, 7])
        self.assertEqual(comparison.parse_seeds(["1-10"]), list(range(1, 11)))
        with self.assertRaises(SystemExit):
            comparison.parse_seeds(["3-1"])
        self.assertIsNone(comparison.parse_minutes("none"))
        self.assertIsNone(comparison.parse_minutes("0"))
        self.assertEqual(comparison.parse_minutes("15"), 15)
        self.assertEqual(comparison.format_minutes(None), "none")
        self.assertEqual(comparison.parse_shard("3/7"), (3, 7))
        for bad in ("0/3", "4/3", "3"):
            with self.assertRaises(Exception):
                comparison.parse_shard(bad)

        def tasks(shard):
            args = argparse.Namespace(
                dataset="80 200", mode="all", crossover="none heat heatIGX", setup="all", seeds=[1, 2, 3, 4],
                max_minutes=None, plant_rules={}, costs={}, ga={}, db_frequency=10,
                shard=comparison.parse_shard(shard) if shard else None)
            return [comparison.run_key(task) for (task,) in comparison.make_tasks(args)]

        everything = tasks(None)
        self.assertEqual(len(everything), 2 * 4 * 2 * 3 * 4)  # 4 setups: sorted start 20%, 50%, 100%, random start
        parts = [tasks(f"{shard}/5") for shard in range(1, 6)]
        self.assertEqual(sorted(key for part in parts for key in part), sorted(everything))
        self.assertLessEqual(max(map(len, parts)) - min(map(len, parts)), 1)

    def test_article_datasets(self):
        datasets = comparison.select_datasets("article")
        self.assertEqual(len(datasets), 40)
        self.assertIn("slab_data_synthetic_7day_c10_o250-350_seed1", datasets)
        self.assertEqual(sum(name.startswith("slab_data_csp_") for name in datasets), 2)
        self.assertEqual(comparison.select_datasets("80"),
                         ["slab_data_csp_final_number_of_orders_80_piece_count_per_order_10"])
        self.assertEqual(comparison.run_identify("order", "heat", datasets[0], "sorted start 20%", 3),
                         "sorted_start_20pct_order_heat@synthetic_1day_c5_o50-400_seed1#3")


    def test_article_defaults(self):
        crossovers = ["none", "heat", "PMX", "OX", "CutCrossfill", "TPX", "POS", "CX", "OX2", "MPX", "EPMX"]
        self.assertEqual(comparison.ARTICLE_CROSSOVERS, crossovers)
        self.assertEqual(comparison.select_crossovers("article"), crossovers)
        self.assertEqual(comparison.select_crossovers(""), crossovers)
        self.assertIn("heatIGX", comparison.select_crossovers("all"))
        args = argparse.Namespace(dataset="article", mode="all", crossover="article", setup="all",
                                  seeds=comparison.parse_seeds(["1-30"]), max_minutes=None, plant_rules={},
                                  costs={}, ga={}, db_frequency=10, shard=None)
        self.assertEqual(len(comparison.make_tasks(args)), 11 * 4 * 2 * 40 * 30)  # 105,600 runs

    def test_sorted_shares_are_setups(self):
        example = self.example
        self.assertNotIn("sorted_share", comparison.GA_DEFAULTS)
        self.assertEqual(comparison.parse_sorted_shares(["0.2 0.5,1", "0.5"]), [0.2, 0.5, 1.0])
        for bad in (["0"], ["1.5"], ["x"], [""]):
            with self.assertRaises(SystemExit):
                comparison.parse_sorted_shares(bad)
        self.assertEqual(comparison.setup_label("sorted start", 0.2), "sorted start 20%")
        self.assertEqual(comparison.setup_label("sorted start", 1.0), "sorted start 100%")
        self.assertEqual(comparison.setup_label("random start", 0.0), "random start")

        def setups(setup, shares=None):
            args = argparse.Namespace(setup=setup, sorted_share=shares)
            return comparison.selected_setups(args)

        self.assertEqual(setups("all"), [("sorted start 20%", 0.2), ("sorted start 50%", 0.5),
                                         ("sorted start 100%", 1.0), ("random start", 0.0)])
        self.assertEqual(setups("sorted", [0.3]), [("sorted start 30%", 0.3)])
        self.assertEqual(setups("random"), [("random start", 0.0)])
        self.assertEqual(comparison.make_setup("sorted start 50%", comparison.GA_DEFAULTS, 0.5)["sorted_share"], 0.5)
        self.assertEqual(comparison.make_setup("random start", comparison.GA_DEFAULTS, 0.0)["sorted_share"], 0.0)
        with self.assertRaises(SystemExit):
            example.main(["--ga", "sorted_share=0.5", "--report", "x.csv"])

    def test_v4_rows_become_the_20_percent_setup(self):
        ga = "generations=1000 population_size=80 mutation_rate=0.5 sorted_share=0.2 sorted_crossover_rate=0.5"
        sorted_row = comparison.upgrade_row({"setup": "sorted start", "ga": ga})
        random_row = comparison.upgrade_row({"setup": "random start", "ga": ga, "data_source": "x"})
        self.assertEqual((sorted_row["setup"], sorted_row["sorted_share"]), ("sorted start 20%", "0.2"))
        self.assertEqual((random_row["setup"], random_row["sorted_share"]), ("random start", "0"))
        self.assertNotIn("sorted_share", sorted_row["ga"])
        self.assertEqual(sorted_row["ga"], random_row["ga"])
        self.assertEqual((sorted_row["data_source"], random_row["data_source"]), (comparison.BUNDLED_SOURCE, "x"))
        current = {"setup": "sorted start 50%", "sorted_share": "0.5", "ga": "generations=1", "data_source": "x",
                   **dict.fromkeys(comparison.LATER_FIELDS[2:], "1")}
        self.assertIs(comparison.upgrade_row(current), current)

    def test_removed_mutator_keys_are_refused(self):
        for key in ("heat_mutator", "block_move_mutator", "insertion_mutator"):
            self.assertNotIn(key, comparison.GA_DEFAULTS)
            with self.assertRaisesRegex(SystemExit, "is not key=value"):
                comparison.parse_settings(f"{key}=0", comparison.GA_DEFAULTS, "ga")

    def test_report_refuses_mixed_settings(self):
        row = {"plant_rules": "max_weight=2000", "costs": "roll_change_cost=200", "ga": "generations=1000"}
        comparison_report.print_settings([row, dict(row)], io.StringIO())
        with self.assertRaisesRegex(SystemExit, "2 different settings"):
            comparison_report.print_settings([row, {**row, "ga": "generations=500"}], io.StringIO())
