"""External steel datasets (Torres et al. 2024): converter, downloader, grade heat key and example 14.

No Torres data is in the repository: ``tests/data/torres_like_fixture.csv`` has the Torres columns with invented values.
The download tests serve that fixture through a patched ``urlopen``; the one test that downloads the real files runs only with ``PYEVOLVE_NETWORK_TESTS=1``.
"""  # noqa: E501

import hashlib
import importlib.util
import io
import os
import random
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock, skipIf, skipUnless
from urllib.error import URLError

from pyevolve.planning.steel import (
    EXTERNAL_DATASETS,
    MM_PER_INCH,
    CampaignRules,
    ExternalDataError,
    ExternalDataset,
    OrderCampaignModel,
    SlabCampaignModel,
    SlabOrders,
    brinell_hardness,
    campaign_profiles,
    carbon_content_of,
    download_external_dataset,
    external_cache_dir,
    external_file,
    grade_of,
    list_external_instances,
    list_steel_datasets,
    load_steel_orders,
    make_combined_penalty_cost,
    make_heat_crossover,
    make_order_heat_crossover,
    make_sorted_initializator,
    make_width_penalty_cost,
    order_attributes,
    read_torres_coils,
    read_torres_grade_change_costs,
    torres_to_slabs,
)
from pyevolve.planning.steel import external as external_module
from pyevolve.representations import G1DList
from pyevolve.planning.steel import comparison, comparison_report

try:
    import matplotlib

    matplotlib.use("Agg")
except ImportError:  # the graph extra is not installed
    matplotlib = None

FIXTURE = Path(__file__).resolve().parent / "data" / "torres_like_fixture.csv"
EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "pyevolve_ex_tsp_14_steel_crossover_comparison.py"
NO_HARDNESS = make_combined_penalty_cost(width=make_width_penalty_cost(outward_factor=1), weights={"hardness": 0})


def fake_dataset(files):
    """An external dataset ``fake`` whose files are ``{path: bytes}``."""
    return ExternalDataset(name="fake", repository="owner/fake", commit="0" * 40,
                           files=tuple((path, hashlib.sha256(data).hexdigest()) for path, data in files.items()),
                           citation="Fake (2026).", doi="10.0/fake", licence="none")


class FakeServer:
    """Stands in for ``urlopen``: serves ``{url: bytes}``, records the URLs asked for, raises URLError for others."""

    def __init__(self, contents):
        self.contents = contents
        self.requests = []

    def __call__(self, url, timeout=None):
        self.requests.append(url)
        if url not in self.contents:
            raise URLError("network is unreachable")
        return io.BytesIO(self.contents[url])


class TorresConverterTestCase(TestCase):
    def test_read_coils_keeps_every_column(self):
        coils = read_torres_coils(FIXTURE)
        self.assertEqual(len(coils), 6)
        first = coils[0]
        self.assertEqual(first["Grade"], "Grade_X")
        self.assertEqual(first["Gauge"], 0.1)
        self.assertEqual(first["CastWidth"], 52.0)
        self.assertEqual(first["Caster"], 1)
        self.assertEqual(coils[3]["MustCast, OrderBook, Stock"], 2)
        self.assertEqual(coils[5]["EdgeCode"], "HRB")

    def test_read_coils_requires_the_columns(self):
        with self.assertRaisesRegex(ValueError, "missing columns"):
            read_torres_coils(io.StringIO("Grade,Gauge\nGrade_X,0.1\n"))

    def test_units_and_dropped_columns(self):
        slabs = torres_to_slabs(FIXTURE)
        first = slabs[0]
        self.assertEqual(set(first), {"width", "thickness_end", "weight", "grade", "piece_id"})
        self.assertAlmostEqual(first["width"], 50.0 * 25.4)
        self.assertAlmostEqual(first["thickness_end"], 0.1 * 25.4)
        self.assertAlmostEqual(first["weight"], 20.0, places=6)  # 44092.4524 lb
        self.assertAlmostEqual(slabs[1]["weight"], 25.0, places=6)
        self.assertEqual(first["grade"], "Grade_X")
        self.assertNotIn("carbon_content", first)

    def test_orders_are_grade_gauge_width_groups_in_file_order(self):
        slabs = torres_to_slabs(FIXTURE)
        self.assertEqual([slab["piece_id"] for slab in slabs], ["1_1", "2_1", "1_2", "3_1", "2_2", "4_1"])
        orders = SlabOrders(slabs)
        self.assertEqual(orders.orders, [[0, 2], [1, 4], [3], [5]])
        self.assertTrue(orders.pieces_identical())
        self.assertAlmostEqual(orders.weights[0], 30.0, places=6)

    def test_cast_width(self):
        slabs = torres_to_slabs(FIXTURE, width="cast")
        self.assertAlmostEqual(slabs[0]["width"], 52.0 * MM_PER_INCH)
        self.assertEqual([slab["piece_id"] for slab in slabs], ["1_1", "2_1", "1_2", "3_1", "2_2", "4_1"])
        self.assertFalse(SlabOrders(slabs).pieces_identical())  # the cast widths of order 1 differ
        with self.assertRaisesRegex(ValueError, "pieces of an order differ"):
            SlabCampaignModel(SlabOrders(slabs), transition_cost=NO_HARDNESS, grade=grade_of)
        with self.assertRaises(ValueError):
            torres_to_slabs(FIXTURE, width="coil")

    def test_rows_and_file_objects(self):
        expected = torres_to_slabs(FIXTURE)
        self.assertEqual(torres_to_slabs(read_torres_coils(FIXTURE)), expected)
        with open(FIXTURE, newline="") as handle:
            self.assertEqual(torres_to_slabs(handle), expected)

    def test_grade_change_costs(self):
        costs = read_torres_grade_change_costs(io.StringIO(",G1,G2\nG1,0,12.5\nG2,,0\n"))
        self.assertEqual(costs, {"G1": {"G1": 0.0, "G2": 12.5}, "G2": {"G1": None, "G2": 0.0}})

    def test_instance_names(self):
        names = list_external_instances("torres2024")
        self.assertEqual(names[:4], ["torres2024_A", "torres2024_B", "torres2024_C", "torres2024_D"])
        self.assertEqual(len(names), 13)
        self.assertFalse(set(names) & set(list_steel_datasets()))  # list_steel_datasets lists only bundled files

    def test_registry(self):
        torres = EXTERNAL_DATASETS["torres2024"]
        self.assertEqual(torres.commit, "9f6efb358f2607f3c11d7685a88f9f86381f8344")
        self.assertEqual(len(torres.files), 14)
        self.assertTrue(all(len(sha) == 64 for _, sha in torres.files))
        self.assertEqual(torres.url("Instances/instanceA.csv"),
                         "https://raw.githubusercontent.com/borelian/TorresEtAl2023/"
                         "9f6efb358f2607f3c11d7685a88f9f86381f8344/Instances/instanceA.csv")


class DownloaderTestCase(TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.data = FIXTURE.read_bytes()
        self.dataset = fake_dataset({"Instances/one.csv": self.data, "Instances/two.csv": b"x,y\n1,2\n"})
        self.server = FakeServer({self.dataset.url(path): content for path, content in
                                  {"Instances/one.csv": self.data, "Instances/two.csv": b"x,y\n1,2\n"}.items()})
        patches = [mock.patch.dict(EXTERNAL_DATASETS, {"fake": self.dataset}),
                   mock.patch.object(external_module, "urlopen", self.server)]
        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(self.temporary.cleanup)

    def folder(self):
        return self.root / "fake" / ("0" * 40)

    def test_download_and_cache(self):
        folder = download_external_dataset("fake", self.root)
        self.assertEqual(folder, self.folder().resolve())
        self.assertEqual((folder / "Instances" / "one.csv").read_bytes(), self.data)
        self.assertEqual(len(self.server.requests), 2)
        self.assertIn("*", (folder.parent / ".gitignore").read_text())
        download_external_dataset("fake", self.root)  # cached and checked: no new request
        self.assertEqual(len(self.server.requests), 2)
        download_external_dataset("fake", self.root, force=True)
        self.assertEqual(len(self.server.requests), 4)
        self.assertEqual([entry.name for entry in (folder / "Instances").iterdir() if entry.name.startswith(".")], [])

    def test_changed_cached_file_is_downloaded_again(self):
        folder = download_external_dataset("fake", self.root)
        (folder / "Instances" / "two.csv").write_bytes(b"changed\n")
        download_external_dataset("fake", self.root)
        self.assertEqual(self.server.requests[-1], self.dataset.url("Instances/two.csv"))
        self.assertEqual((folder / "Instances" / "two.csv").read_bytes(), b"x,y\n1,2\n")

    def test_checksum_mismatch_raises_and_keeps_nothing(self):
        self.server.contents[self.dataset.url("Instances/two.csv")] = b"tampered\n"
        with self.assertRaisesRegex(ExternalDataError, "checksum mismatch"):
            download_external_dataset("fake", self.root)
        instances = self.folder() / "Instances"
        self.assertEqual(sorted(entry.name for entry in instances.iterdir()), ["one.csv"])

    def test_offline_error_names_urls_and_paths(self):
        self.server.contents.clear()
        with self.assertRaises(ExternalDataError) as raised:
            download_external_dataset("fake", self.root)
        message = str(raised.exception)
        self.assertIn(self.dataset.url("Instances/one.csv"), message)
        self.assertIn(str(self.folder().resolve() / "Instances" / "two.csv"), message)
        self.assertIn("Without network access", message)

    def test_external_file(self):
        with self.assertRaises(ExternalDataError):
            external_file("fake", "Instances/one.csv", self.root, download=False)
        path = external_file("fake", "Instances/one.csv", self.root)
        self.assertEqual(path.read_bytes(), self.data)
        self.assertEqual(external_file("fake", "Instances/one.csv", self.root, download=False), path)
        with self.assertRaises(ValueError):
            external_file("fake", "Instances/three.csv", self.root)

    def test_cache_folder_choice(self):
        with mock.patch.dict(os.environ, {"PYEVOLVE_DATA_DIR": str(self.root / "env")}):
            self.assertEqual(external_cache_dir("fake"), (self.root / "env" / "fake" / ("0" * 40)).resolve())
            self.assertEqual(external_cache_dir("fake", self.root / "arg"),
                             (self.root / "arg" / "fake" / ("0" * 40)).resolve())
        environment = {key: value for key, value in os.environ.items() if key != "PYEVOLVE_DATA_DIR"}
        environment["XDG_CACHE_HOME"] = str(self.root / "xdg")
        with mock.patch.dict(os.environ, environment, clear=True):
            if os.name != "nt":
                self.assertEqual(external_cache_dir("fake"),
                                 (self.root / "xdg" / "pyevolve" / "external" / "fake" / ("0" * 40)).resolve())
        package = Path(external_module.__file__).resolve().parents[2]
        with self.assertRaisesRegex(ValueError, "inside the pyevolve package"):
            external_cache_dir("fake", package / "planning" / "data")
        with self.assertRaises(ValueError):
            external_cache_dir("nothing", self.root)

    def test_command_line(self):
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            external_module.main(["fake", "--cache-dir", str(self.root)])
        self.assertIn("2 files checked", out.getvalue())
        self.assertIn("Licence: none", out.getvalue())
        self.server.contents.clear()
        with self.assertRaises(SystemExit), mock.patch("sys.stdout", io.StringIO()):
            external_module.main(["fake", "--cache-dir", str(self.root), "--force"])


@skipUnless(os.environ.get("PYEVOLVE_NETWORK_TESTS") == "1", "downloads from GitHub; set PYEVOLVE_NETWORK_TESTS=1")
class TorresNetworkTestCase(TestCase):
    def test_download_pinned_files(self):
        with TemporaryDirectory() as root:
            folder = download_external_dataset("torres2024", root)
            for path, sha in EXTERNAL_DATASETS["torres2024"].files:
                self.assertEqual(hashlib.sha256((folder / path).read_bytes()).hexdigest(), sha)
            orders = external_module.load_external_orders("torres2024_A", root, download=False)
            self.assertEqual((len(orders.slabs), len(orders)), (134, 49))


def dataset_80():
    return next(name for name in list_steel_datasets() if "orders_80_" in name)


def grade_only(slab_orders):
    """The slabs with a ``grade`` label in place of ``carbon_content`` (one label per carbon content)."""
    return SlabOrders([{**{key: value for key, value in slab.items() if key != "carbon_content"},
                        "grade": f"C{slab['carbon_content']}"} for slab in slab_orders.slabs])


class GradeKeyTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.carbon_orders = load_steel_orders(dataset_80())
        cls.grade_orders = grade_only(cls.carbon_orders)

    def test_order_attributes(self):
        self.assertEqual(order_attributes(self.carbon_orders.slabs), ("width", "thickness_end", "carbon_content"))
        self.assertEqual(order_attributes(self.grade_orders.slabs), ("width", "thickness_end", "grade"))
        self.assertEqual(order_attributes(self.grade_orders.slabs, grade_of)[-1], grade_of)
        self.assertTrue(self.grade_orders.pieces_identical())

    def test_grade_key_matches_carbon_key(self):
        rules = CampaignRules()
        for model_class in (SlabCampaignModel, OrderCampaignModel):
            carbon = model_class(self.carbon_orders, rules, transition_cost=NO_HARDNESS)
            grade = model_class(self.grade_orders, rules, transition_cost=NO_HARDNESS, grade=grade_of)
            self.assertIs(carbon.grade, carbon_content_of)
            self.assertIs(grade.grade, grade_of)
            self.assertEqual(carbon.distance_matrix(), grade.distance_matrix())
            size = len(self.carbon_orders.slabs) if model_class is SlabCampaignModel else len(self.carbon_orders)
            for seed in range(5):
                sequence = random.Random(seed).sample(range(size), size)
                expected, actual = carbon.details(sequence), grade.details(sequence)
                self.assertEqual(actual.total, expected.total)
                self.assertEqual((actual.heats, actual.carbon_changes, actual.heat_waste),
                                 (expected.heats, expected.carbon_changes, expected.heat_waste))

    def test_hardness_needs_carbon(self):
        slab = self.grade_orders.slabs[0]
        with self.assertRaisesRegex(ValueError, "no carbon_content"):
            brinell_hardness(slab)
        with self.assertRaisesRegex(ValueError, "hardness"):
            SlabCampaignModel(self.grade_orders, grade=grade_of)  # the default cost has the hardness part
        model = SlabCampaignModel(self.grade_orders, transition_cost=NO_HARDNESS, grade=grade_of)
        self.assertGreater(model.walk(list(range(len(self.grade_orders.slabs)))), 0)

    def test_profiles_without_carbon(self):
        model = SlabCampaignModel(self.grade_orders, transition_cost=NO_HARDNESS, grade=grade_of)
        profiles = campaign_profiles(model, list(range(len(self.grade_orders.slabs))))
        slab = profiles[0].slabs[0]
        self.assertIsNone(slab.carbon_content)
        self.assertIsNone(slab.hardness)
        self.assertEqual(slab.grade, self.grade_orders.slabs[slab.slab]["grade"])
        carbon_model = SlabCampaignModel(self.carbon_orders)
        carbon_slab = campaign_profiles(carbon_model, list(range(len(self.carbon_orders.slabs))))[0].slabs[0]
        self.assertEqual(carbon_slab.grade, carbon_slab.carbon_content)

    def test_heat_operators_with_the_grade_key(self):
        """Same random draws, same children: the grade key cuts the heats the carbon key cuts."""
        carbon, grade = self.carbon_orders, self.grade_orders
        size = len(carbon.slabs)
        for build in (lambda orders, key: make_heat_crossover(orders, grade=key, max_weight=2000),
                      lambda orders, key: make_order_heat_crossover(orders, grade=key)):
            children = []
            for orders, heat_key in ((carbon, carbon_content_of), (grade, grade_of)):
                crossover = build(orders, heat_key)
                random.seed(3)
                mom, dad = G1DList.G1DList(size), G1DList.G1DList(size)
                mom.setInternalList(random.sample(range(size), size))
                dad.setInternalList(random.sample(range(size), size))
                sister, brother = crossover(mom, mom=mom, dad=dad, count=2)
                children.append((sister.getInternalList(), brother.getInternalList()))
                for child in (sister, brother):
                    self.assertEqual(sorted(child.getInternalList()), list(range(size)))
            self.assertEqual(children[0], children[1])

    def test_sorted_initializator_groups_by_grade(self):
        initializator = make_sorted_initializator(self.grade_orders, sorted_share=1.0, unit="order", group=grade_of)
        genome = G1DList.G1DList(len(self.grade_orders))
        random.seed(1)
        initializator(genome)
        grades = [self.grade_orders.heads[order]["grade"] for order in genome.getInternalList()]
        changes = sum(a != b for a, b in zip(grades, grades[1:]))
        self.assertEqual(changes, len(set(grades)) - 1)

    @skipIf(matplotlib is None, "needs matplotlib (the graph extra)")
    def test_coffin_carbon_color_falls_back_to_grade(self):
        from pyevolve.planning.steel import draw_campaign, draw_schedule

        model = SlabCampaignModel(self.grade_orders, transition_cost=NO_HARDNESS, grade=grade_of)
        sequence = list(range(len(self.grade_orders.slabs)))
        profile = campaign_profiles(model, sequence)[0]
        with TemporaryDirectory() as directory:
            for color_by in ("carbon", "grade"):
                draw_campaign(profile, color_by=color_by, filename=os.path.join(directory, f"{color_by}.png"))
            draw_schedule(model, sequence, filename=os.path.join(directory, "schedule.png"), max_campaigns=2)
            with self.assertRaisesRegex(ValueError, "carbon content"):
                draw_campaign(profile, color_by="hardness", filename=os.path.join(directory, "hardness.png"))


def load_example():
    spec = importlib.util.spec_from_file_location("steel_comparison_example_external", EXAMPLE)
    example = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(example)
    return example


#: Example 14 on the 80-order dataset, seed 1, generations=3 population_size=10, recorded before the grade key existed
#: (the v4 code): cost, heats, carbon changes and the first 16 hex digits of the SHA-256 of the best slab sequence.
V4_REFERENCE = {
    "sorted start|direct|none": (29498.22503158169, 136, 5, "e70852ee5d440237"),
    "sorted start|direct|heat": (29569.22503158169, 136, 5, "cc03b7fb402e3b9d"),
    "sorted start|direct|heatIGX": (27849.22503158169, 134, 5, "b9b8a9523c68bff0"),
    "sorted start|direct|PMX": (29562.22503158169, 135, 6, "aef76dd9127aee78"),
    "sorted start|direct|GX": (29569.22503158169, 136, 5, "cc03b7fb402e3b9d"),
    "sorted start|order|none": (29498.22503158169, 136, 5, "e70852ee5d440237"),
    "sorted start|order|heat": (29414.22503158169, 136, 5, "63d098205f386ed6"),
    "sorted start|order|heatIGX": (28050.22503158169, 135, 5, "53d08c0047717e1c"),
    "sorted start|order|PMX": (28259.22503158169, 134, 6, "df6ff28e34224ae5"),
    "sorted start|order|GX": (29569.22503158169, 136, 5, "cc03b7fb402e3b9d"),
    "random start|direct|none": (107972.2250315817, 158, 57, "7870016e13ee9ea9"),
    "random start|direct|heat": (103264.2250315817, 157, 54, "ab8f5c5e89b54565"),
    "random start|direct|heatIGX": (42556.22503158169, 140, 14, "01d60fa9758abe2e"),
    "random start|direct|PMX": (109873.2250315817, 159, 58, "b6bdd2a978bfa338"),
    "random start|direct|GX": (109873.2250315817, 159, 58, "b6bdd2a978bfa338"),
    "random start|order|none": (107972.2250315817, 158, 57, "7870016e13ee9ea9"),
    "random start|order|heat": (99610.2250315817, 157, 51, "af6e227fe7afe27e"),
    "random start|order|heatIGX": (45170.22503158169, 142, 14, "681501c8e96c679f"),
    "random start|order|PMX": (105229.2250315817, 156, 56, "80385a98d4ccaacd"),
    "random start|order|GX": (94940.2250315817, 154, 49, "7d4310117adc57f6"),
}


def example_task(example, dataset, setup, mode, crossover, generations=3):  # noqa: PLR0913
    return {"dataset": dataset, "setup": setup, "sorted_share": comparison.V4_SORTED_SHARE, "mode": mode,
            "crossover": crossover, "seed": 1, "max_seconds": None,
            "max_minutes": "none", "plant_rules": dict(comparison.PLANT_RULE_DEFAULTS),
            "costs": dict(comparison.COST_DEFAULTS),
            "ga": comparison.parse_settings(f"generations={generations} population_size=10 {comparison.SPLIT_GA}",
                                            comparison.GA_DEFAULTS, "ga"),
            "db_part": None, "db_frequency": 10}


class ExampleExternalTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.example = load_example()

    def setUp(self):
        comparison._MODELS.clear()

    def test_v4_runs_unchanged(self):
        """The grade key must leave the v4 article runs (carbon content) identical, bit for bit."""
        for key, (cost, heats, changes, digest) in V4_REFERENCE.items():
            setup, mode, crossover = key.split("|")
            row = comparison.run_task(example_task(self.example, dataset_80(), setup, mode, crossover))
            with self.subTest(key):
                self.assertAlmostEqual(row["cost"], cost, places=6)
                self.assertEqual((row["heats"], row["carbon_changes"]), (heats, changes))
                self.assertEqual(hashlib.sha256(row["sequence"].encode()).hexdigest()[:16], digest)
                self.assertEqual(row["data_source"], comparison.BUNDLED_SOURCE)

    def test_dataset_selection(self):
        self.assertEqual(comparison.select_datasets("torres2024"), [f"torres2024_{letter}" for letter in "ABCD"])
        self.assertEqual(comparison.select_datasets("torres2024_small"),
                         [f"torres2024_small{number}" for number in range(1, 10)])
        self.assertEqual(comparison.select_datasets("torres2024_C,torres2024_small3"),
                         ["torres2024_C", "torres2024_small3"])
        self.assertNotIn("torres2024_A", comparison.select_datasets("all"))
        with self.assertRaisesRegex(SystemExit, "mixes datasets"):
            comparison.select_datasets("torres2024 80")
        self.assertEqual(comparison.default_csv(["torres2024_A"]), "steel_crossover_comparison_torres2024.csv")
        self.assertEqual(comparison.default_csv([dataset_80()]), comparison.DEFAULT_CSV)

    def test_external_run_uses_grade_key(self):
        """A tiny run on the fixture as torres2024_A: grade heat key, no hardness, its data source recorded."""
        example = self.example
        orders = SlabOrders(torres_to_slabs(FIXTURE))
        with mock.patch.object(comparison, "load_external_orders", return_value=orders):
            model = comparison.make_model("torres2024_A", comparison.PLANT_RULE_DEFAULTS, comparison.COST_DEFAULTS)
            self.assertIs(model.grade, grade_of)
            for setup in comparison.SETUPS:
                for mode in comparison.MODES:
                    for crossover in ("none", "heat", "heatIGX", "PMX", "GX"):
                        row = comparison.run_task(example_task(example, "torres2024_A", setup, mode, crossover))
                        self.assertEqual(sorted(map(int, row["sequence"].split())), list(range(6)))
                        self.assertIn("heat key grade", row["data_source"])
                        self.assertIn(EXTERNAL_DATASETS["torres2024"].commit, row["data_source"])
        out = io.StringIO()
        comparison_report.print_settings([row], out)
        self.assertIn("**Data:**", out.getvalue())
        with self.assertRaisesRegex(SystemExit, "different settings"):
            comparison_report.print_settings([row, {**row, "data_source": comparison.BUNDLED_SOURCE}], io.StringIO())

    def test_old_results_files_count_as_bundled(self):
        example = self.example
        row = comparison.run_task(example_task(example, dataset_80(), "sorted start", "order", "none", generations=1))
        with TemporaryDirectory() as directory:
            path = os.path.join(directory, "old.csv")
            with open(path, "w", newline="") as csv_file:
                fields = comparison.CSV_FIELDS[:-1]  # written before the data_source column
                writer = comparison.csv.DictWriter(csv_file, fieldnames=fields, extrasaction="ignore")
                writer.writeheader()
                writer.writerow(row)
            rows = comparison.read_finished_rows(path)
        self.assertEqual(rows[0]["data_source"], comparison.BUNDLED_SOURCE)
        out = io.StringIO()
        comparison_report.print_settings(rows, out)
        self.assertNotIn("**Data:**", out.getvalue())
