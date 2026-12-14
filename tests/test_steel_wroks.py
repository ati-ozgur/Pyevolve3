"""WRoKS-SMC (Wu et al. 2026): reader, converter, hardness class cost, plant reference and example 14.

No WRoKS-SMC data is in the repository: ``tests/data/wroks_like_fixture.csv`` has the Chinese column names with invented rows (two production days, an order line whose coils differ in grade, a coil without an order line, one without a nominal thickness, invented customer names) and ``tests/data/wroks_like_penalty_table.csv`` an invented penalty table.
The test that downloads the real files runs only with ``PYEVOLVE_NETWORK_TESTS=1``.
"""  # noqa: E501

import csv
import hashlib
import importlib.util
import io
import os
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock, skipIf, skipUnless

from pyevolve.planning.steel import (
    EXTERNAL_DATASETS,
    EXTERNAL_INSTANCES,
    WROKS_COLUMNS,
    SlabCampaignModel,
    SlabOrders,
    campaign_profiles,
    grade_of,
    list_external_instances,
    load_external_orders,
    make_combined_penalty_cost,
    make_hardness_class_cost,
    make_width_penalty_cost,
    order_attributes,
    read_wroks,
    read_wroks_penalty_table,
    wroks_hardness_cost,
    wroks_to_slabs,
)
from pyevolve.planning.steel import comparison, comparison_report

try:
    import openpyxl
except ImportError:  # the external extra is not installed
    openpyxl = None
try:
    import matplotlib

    matplotlib.use("Agg")
except ImportError:  # the graph extra is not installed
    matplotlib = None

DATA = Path(__file__).resolve().parent / "data"
FIXTURE = DATA / "wroks_like_fixture.csv"
PENALTY_TABLE = DATA / "wroks_like_penalty_table.csv"
EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "pyevolve_ex_tsp_14_steel_crossover_comparison.py"
CUSTOMERS = ("Invented Steel Buyer Ltd", "Another Invented Customer")


def md5(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def fixture_cost():
    """The example's transition cost with the hardness points of the invented penalty table."""
    return make_combined_penalty_cost(width=make_width_penalty_cost(outward_factor=1),
                                      hardness=wroks_hardness_cost(path=PENALTY_TABLE))


class WroksReaderTestCase(TestCase):
    def test_columns_and_types(self):
        coils = read_wroks(FIXTURE)
        self.assertEqual(len(coils), 7)
        self.assertEqual(set(coils[0]), set(WROKS_COLUMNS.values()))
        first = coils[0]  # file order: the last coil of the plant comes first in the fixture
        self.assertEqual(first["position"], 16)
        self.assertEqual(first["production_time"], datetime(2022, 3, 2, 0, 20))
        self.assertEqual(first["nominal_width"], 1450)
        self.assertEqual(first["hardness_class"], 3)
        self.assertEqual(first["slab_weight"], 24.0)
        self.assertEqual(first["sales_order_line"], "0000000003/000010")
        self.assertIsNone(first["shipping_time"])
        self.assertIsNone(coils[5]["sales_order_line"])
        self.assertIsNone(coils[5]["nominal_thickness"])

    def test_customer_names_are_hashed_at_once(self):
        coils = read_wroks(FIXTURE)
        self.assertEqual(coils[1]["customer_md5"], md5(CUSTOMERS[0]))
        self.assertEqual(coils[0]["customer_md5"], md5(CUSTOMERS[1]))
        text = repr(coils)
        for name in CUSTOMERS:
            self.assertNotIn(name, text)

    def test_unknown_file(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "other.csv"
            path.write_text("a,b\n1,2\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "not a WRoKS-SMC data file"):
                read_wroks(path)

    @skipIf(openpyxl is None, "needs openpyxl (the external extra)")
    def test_xlsx_gives_the_same_coils(self):
        with open(FIXTURE, newline="", encoding="utf-8") as handle:
            rows = list(csv.reader(handle))
        csv_coils = read_wroks(FIXTURE)
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.append(rows[0])
        for coil, row in zip(csv_coils, rows[1:]):
            # the cells as Excel holds them: numbers and times typed, the customer name in plain text
            sheet.append([coil[WROKS_COLUMNS[column]] if WROKS_COLUMNS[column] != "customer_md5" else cell
                          for column, cell in zip(rows[0], row)])
        with TemporaryDirectory() as directory:
            path = Path(directory) / "tiny.xlsx"
            workbook.save(path)
            self.assertEqual(read_wroks(path), csv_coils)


class WroksConverterTestCase(TestCase):
    def test_plant_order_and_fields(self):
        slabs = wroks_to_slabs(read_wroks(FIXTURE))
        self.assertEqual([slab["plant_position"] for slab in slabs], list(range(7)))
        self.assertEqual([slab["heat_id"] for slab in slabs],
                         ["AA000001", "AA000001", "AA000002", "AA000002", "AA000002", "AA000003", "AA000003"])
        first = slabs[0]
        self.assertEqual(set(first), {"width", "thickness_end", "weight", "grade", "hardness_class", "heat_id",
                                      "plant_position", "customer_md5", "piece_id"})
        self.assertEqual((first["width"], first["thickness_end"], first["weight"]), (1500.0, 3.0, 24.0))
        self.assertEqual((first["grade"], first["hardness_class"]), ("GRADE_A", 2))
        self.assertNotIn("carbon_content", first)

    def test_orders_split_by_attributes(self):
        slabs = wroks_to_slabs(read_wroks(FIXTURE))
        # order line 1 holds GRADE_A and GRADE_B coils (two orders); the coil without an order line is its own order
        self.assertEqual([slab["piece_id"] for slab in slabs], ["1_1", "1_2", "2_1", "3_1", "4_1", "1_3", "5_1"])
        orders = SlabOrders(slabs)
        self.assertTrue(orders.pieces_identical())
        self.assertEqual(order_attributes(slabs), ("width", "thickness_end", "grade", "hardness_class"))
        self.assertEqual(slabs[4]["thickness_end"], 4.0)  # no nominal thickness: the target thickness

    def test_options(self):
        coils = read_wroks(FIXTURE)
        slabs = wroks_to_slabs(coils, weight="coil", width="coil")
        self.assertEqual((slabs[0]["weight"], slabs[0]["width"]), (23.0, 1507.0))
        with self.assertRaises(ValueError):
            wroks_to_slabs(coils, weight="heat")
        with self.assertRaises(ValueError):
            wroks_to_slabs(coils, width="slab")

    def test_day_split(self):
        coils = read_wroks(FIXTURE)
        first = wroks_to_slabs(coils, day="2022-03-01")
        second = wroks_to_slabs(coils, day=date(2022, 3, 2))
        self.assertEqual(len(first) + len(second), 7)
        self.assertEqual([slab["piece_id"] for slab in second], ["1_1", "2_1"])
        self.assertEqual([slab["plant_position"] for slab in second], [0, 1])
        with self.assertRaisesRegex(ValueError, "no coils"):
            wroks_to_slabs(coils, day="2022-03-03")

    def test_customer_names_never_in_the_output(self):
        slabs = wroks_to_slabs(read_wroks(FIXTURE))
        self.assertEqual({slab["customer_md5"] for slab in slabs}, {md5(name) for name in CUSTOMERS})
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=list(slabs[0]))
        writer.writeheader()
        writer.writerows(slabs)
        for name in CUSTOMERS:
            self.assertNotIn(name, buffer.getvalue())

    def test_instances(self):
        names = list_external_instances("wroks2026")
        self.assertEqual(names, ["wroks_roll", "wroks_day"] + [f"wroks_week_d{day}" for day in range(1, 8)])
        self.assertEqual(EXTERNAL_INSTANCES["wroks_week_d3"].day, "2022-02-03")
        self.assertIsNone(EXTERNAL_INSTANCES["wroks_day"].day)
        wroks = EXTERNAL_DATASETS["wroks2026"]
        self.assertEqual(wroks.commit, "327289445fa5b31bd2af34480c0f70932ad95db6")
        self.assertEqual(len(wroks.files), 6)
        self.assertFalse([path for path, _ in wroks.files if path.endswith(".pkl")])  # never fetched


class WroksHardnessTestCase(TestCase):
    def test_penalty_table(self):
        table = read_wroks_penalty_table(PENALTY_TABLE)
        self.assertEqual(len(table), 7)
        self.assertEqual(table["硬度跳跃惩罚"], [0.0, 7.0, 20.0, None])

    def test_class_jumps(self):
        cost = wroks_hardness_cost(path=PENALTY_TABLE)
        slab = {"hardness_class": 4}
        self.assertEqual(cost(slab, {"hardness_class": 4}), 0)
        self.assertEqual(cost(slab, {"hardness_class": 5}), 7)
        self.assertEqual(cost(slab, {"hardness_class": 2}), 20)  # symmetric
        self.assertEqual(cost(slab, {"hardness_class": 7}), 1000)  # an empty cell
        self.assertEqual(cost(slab, {"hardness_class": 10}), 1000)  # beyond the table
        self.assertEqual(make_hardness_class_cost([0, 1], missing=99)(slab, {"hardness_class": 1}), 99)

    def test_model_with_class_hardness(self):
        slabs = wroks_to_slabs(read_wroks(FIXTURE))
        model = SlabCampaignModel(SlabOrders(slabs), transition_cost=fixture_cost(), grade=grade_of)
        result = model.details(list(range(len(slabs))))
        self.assertEqual(result.splits, 1)  # the plant rolled order 1 in two runs
        self.assertEqual(result.carbon_changes, 2)  # GRADE_A -> GRADE_B -> GRADE_A
        profiles = campaign_profiles(model, list(range(len(slabs))))
        self.assertEqual([slab.hardness for slab in profiles[0].slabs], [2, 2, 5, 5, 5, 2, 3])
        without = make_combined_penalty_cost(width=make_width_penalty_cost(outward_factor=1),
                                             weights={"hardness": 0})
        self.assertGreater(result.total, SlabCampaignModel(SlabOrders(slabs), transition_cost=without,
                                                           grade=grade_of).walk(list(range(len(slabs)))))

    @skipIf(matplotlib is None, "needs matplotlib (the graph extra)")
    def test_coffin_hardness_color_uses_the_class(self):
        from pyevolve.planning.steel import draw_campaign

        slabs = wroks_to_slabs(read_wroks(FIXTURE))
        model = SlabCampaignModel(SlabOrders(slabs), transition_cost=fixture_cost(), grade=grade_of)
        profile = campaign_profiles(model, list(range(len(slabs))))[0]
        with TemporaryDirectory() as directory:
            for color_by in ("hardness", "carbon", "grade"):
                draw_campaign(profile, color_by=color_by, filename=os.path.join(directory, f"{color_by}.png"))


@skipUnless(os.environ.get("PYEVOLVE_NETWORK_TESTS") == "1", "downloads from GitHub; set PYEVOLVE_NETWORK_TESTS=1")
class WroksNetworkTestCase(TestCase):
    def test_download_and_statistics(self):
        """The pinned files and the sizes of the instances (orders after the split by attributes)."""
        expected = {"wroks_roll": (115, 32, 34), "wroks_day": (638, 198, 98), "wroks_week_d1": (399, 179, 63),
                    "wroks_week_d2": (430, 111, 79), "wroks_week_d3": (463, 144, 86),
                    "wroks_week_d4": (521, 288, 100), "wroks_week_d5": (534, 251, 113),
                    "wroks_week_d6": (606, 228, 101), "wroks_week_d7": (390, 140, 84)}
        with TemporaryDirectory() as root:
            for name, (coils, orders, heats) in expected.items():
                slab_orders = load_external_orders(name, root)
                with self.subTest(name):
                    self.assertEqual((len(slab_orders.slabs), len(slab_orders),
                                      len({slab["heat_id"] for slab in slab_orders.slabs})), (coils, orders, heats))
                    self.assertTrue(slab_orders.pieces_identical())
            points = read_wroks_penalty_table(Path(root) / "wroks2026" / EXTERNAL_DATASETS["wroks2026"].commit
                                              / "WRoKS-SMC" / "data" / "penalty_func.xls")["硬度跳跃惩罚"]
            self.assertEqual(points[:5], [0, 5, 15, 35, 60])


def load_example():
    spec = importlib.util.spec_from_file_location("steel_comparison_example_wroks", EXAMPLE)
    example = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(example)
    return example


class ExampleWroksTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.example = load_example()

    def setUp(self):
        comparison._MODELS.clear()
        orders = SlabOrders(wroks_to_slabs(read_wroks(FIXTURE)))
        patches = [mock.patch.object(comparison, "load_external_orders", return_value=orders),
                   mock.patch.object(comparison, "wroks_hardness_cost",
                                     side_effect=lambda: wroks_hardness_cost(path=PENALTY_TABLE))]
        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)

    def task(self, setup, mode, crossover, hardness="wroks"):
        return {"dataset": "wroks_roll", "setup": setup, "sorted_share": 0.2, "mode": mode, "crossover": crossover,
                "seed": 1,
                "max_seconds": None, "max_minutes": "none", "plant_rules": dict(comparison.PLANT_RULE_DEFAULTS),
                "costs": dict(comparison.COST_DEFAULTS),
                "ga": comparison.parse_settings("generations=3 population_size=10", comparison.GA_DEFAULTS, "ga"),
                "db_part": None, "db_frequency": 10, "hardness": hardness}

    def test_selection_and_settings(self):
        self.assertEqual(comparison.select_datasets("wroks"), list_external_instances("wroks2026"))
        self.assertEqual(comparison.select_datasets("wroks_week_d2"), ["wroks_week_d2"])
        with self.assertRaisesRegex(SystemExit, "mixes datasets"):
            comparison.select_datasets("wroks_roll torres2024_A")
        self.assertEqual(comparison.default_csv(["wroks_day"]), "steel_crossover_comparison_wroks2026.csv")
        source = comparison.data_source("wroks_roll", "none")
        self.assertIn("hardness none", source)
        self.assertNotEqual(source, comparison.data_source("wroks_roll"))
        self.assertEqual(comparison.hardness_option({"data_source": source}), "none")
        self.assertEqual(comparison.hardness_option({"data_source": comparison.data_source("wroks_roll")}), "wroks")

    def test_runs_and_plant_reference(self):
        rows = []
        for setup in comparison.SETUPS:
            for mode in comparison.MODES:
                for crossover in ("none", "heat", "heatIGX", "PMX"):
                    row = comparison.run_task(self.task(setup, mode, crossover))
                    self.assertEqual(sorted(map(int, row["sequence"].split())), list(range(7)))
                    self.assertIn("hardness wroks", row["data_source"])
                    rows.append(row)
        references = comparison_report.plant_references(rows)
        model = SlabCampaignModel(SlabOrders(wroks_to_slabs(read_wroks(FIXTURE))), transition_cost=fixture_cost(),
                                  grade=grade_of)
        self.assertEqual(references["wroks_roll"].total, model.walk(list(range(7))))
        out = io.StringIO()
        comparison_report.print_report(rows, out)
        report = out.getvalue()
        self.assertIn("### Plant sequence (reference)", report)
        self.assertIn(f"| wroks_roll | {references['wroks_roll'].total:.0f} |", report)
        for name in CUSTOMERS:
            self.assertNotIn(name, report)

    def test_hardness_none_leaves_the_hardness_out(self):
        with_points = comparison.make_model("wroks_roll", comparison.PLANT_RULE_DEFAULTS, comparison.COST_DEFAULTS)
        without = comparison.make_model("wroks_roll", comparison.PLANT_RULE_DEFAULTS, comparison.COST_DEFAULTS, "none")
        sequence = list(range(7))
        self.assertGreater(with_points.walk(sequence), without.walk(sequence))
        row = comparison.run_task(self.task("sorted start", "order", "none", hardness="none"))
        self.assertIn("hardness none", row["data_source"])
