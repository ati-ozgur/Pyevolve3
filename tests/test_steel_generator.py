import io
import random
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from pyevolve.planning.steel import (
    ARTICLE_DATASETS,
    SLAB_COLUMNS,
    SYNTHETIC_DATASETS,
    SlabOrders,
    article_dataset_name,
    combined_penalty_transition_cost,
    evenly_spaced_levels,
    generate_slabs,
    list_steel_datasets,
    load_steel_orders,
    load_steel_slabs,
    production_weight,
    read_slabs,
    simple_transition_cost,
    truncated_bimodal_normal,
    write_slabs_csv,
    write_synthetic_datasets,
)
from pyevolve.planning.steel.generator import _splittable, main


class SteelGeneratorTestCase(TestCase):
    def setUp(self):
        self.slabs = generate_slabs(300, seed=7)
        self.orders = SlabOrders(self.slabs)

    def test_shape_and_orders(self):
        self.assertEqual(len(self.orders), 300)
        self.assertEqual(len(self.slabs), sum(self.orders.pieces))
        self.assertTrue(all(5 <= pieces <= 40 for pieces in self.orders.pieces))
        self.assertGreater(len(set(self.orders.pieces)), 25)  # the number of pieces varies
        self.orders.require_identical_pieces()  # all pieces of an order are identical
        self.assertEqual(self.slabs[0]["piece_id"], "1_1")
        first = self.orders.pieces[0]
        self.assertEqual(self.slabs[first]["piece_id"], f"2_{first + 1}")  # pieces numbered across the file
        self.assertEqual(set(self.slabs[0]), set(SLAB_COLUMNS))

    def test_ranges_of_table_1(self):
        widths = [order["width"] for order in self.orders.heads]
        self.assertTrue(all(1000 <= width <= 2000 for width in widths))
        # bimodal: both halves are populated, few values near the middle
        self.assertGreater(sum(width < 1500 for width in widths), 100)
        self.assertGreater(sum(width > 1500 for width in widths), 100)
        self.assertLess(sum(1450 < width < 1550 for width in widths), 30)
        self.assertTrue(all(50 <= weight <= 400 and weight % 10 == 0 for weight in self.orders.weights))
        self.assertEqual({slab["weight"] for slab in self.slabs}, {10})  # every piece weighs 10 t
        self.assertEqual(min(self.orders.weights), 50)
        self.assertEqual(max(self.orders.weights), 400)
        carbons = [order["carbon_content"] for order in self.orders.heads]
        self.assertTrue(all(0.03 <= carbon <= 0.27 and round(carbon, 2) == carbon for carbon in carbons))

    def test_thickness_from_weight_width_and_csp_length(self):
        for order, weight in zip(self.orders.heads, self.orders.weights):
            # weight [t] = 7.9 t/m^3 * volume; implied CSP length must lie in 3.5e6-7.5e6 mm
            length = weight / (7.9e-9 * order["width"] * order["thickness_end"])
            self.assertTrue(3.5e6 - 1e-3 <= length <= 7.5e6 + 1e-3)
        self.assertTrue(all(0.4 < order["thickness_end"] < 15 for order in self.orders.heads))

    def test_seed_rng_and_global_state(self):
        state = random.getstate()
        self.assertEqual(generate_slabs(5, seed=1), generate_slabs(5, seed=1))
        self.assertEqual(random.getstate(), state)  # the global random state is not used
        self.assertEqual(generate_slabs(5, seed=1), generate_slabs(5, rng=random.Random(1)))
        with self.assertRaises(ValueError):
            generate_slabs(5, seed=1, rng=random.Random(1))
        with self.assertRaises(ValueError):
            generate_slabs(0)
        with self.assertRaises(ValueError):
            generate_slabs(1, piece_weight=0)
        with self.assertRaises(ValueError):
            generate_slabs(1, piece_weight=10, order_weight_range=(51, 59))

    def test_other_piece_weight(self):
        orders = SlabOrders(generate_slabs(50, seed=4, piece_weight=25))
        self.assertTrue(all(2 <= pieces <= 16 for pieces in orders.pieces))  # 50-400 t in 25 t pieces
        self.assertEqual({slab["weight"] for slab in orders.slabs}, {25})

    def test_bundled_data_settings(self):
        levels = (0.03, 0.07, 0.11, 0.15, 0.19, 0.23)
        slabs = generate_slabs(100, seed=2, width_modes=(1750,), width_range=(1500, 2000), carbon_levels=levels)
        self.assertTrue(all(1500 <= slab["width"] <= 2000 for slab in slabs))
        self.assertLessEqual({slab["carbon_content"] for slab in slabs}, set(levels))

    def test_truncated_bimodal_normal(self):
        rng = random.Random(3)
        values = [truncated_bimodal_normal(rng) for _ in range(4000)]
        self.assertTrue(all(1000 <= value <= 2000 for value in values))
        self.assertAlmostEqual(mean(values), 1500, delta=15)  # symmetric
        with self.assertRaises(ValueError):
            truncated_bimodal_normal(rng, low=2000, high=1000)

    def test_csv_round_trip_and_costs(self):
        buffer = io.StringIO()
        write_slabs_csv(self.slabs[:40], buffer)
        self.assertEqual(buffer.getvalue().splitlines()[0], ",".join(SLAB_COLUMNS))
        buffer.seek(0)
        slabs = read_slabs(buffer)
        self.assertEqual(slabs, self.slabs[:40])
        for a in slabs:
            for b in slabs:
                combined_penalty_transition_cost(a, b)
                simple_transition_cost(a, b)

    def test_command_line(self):
        out = io.StringIO()
        with patch("sys.stdout", out):
            main(["--orders", "3", "--piece-weight", "20", "--seed", "5"])
        self.assertEqual(read_slabs(io.StringIO(out.getvalue())), generate_slabs(3, seed=5, piece_weight=20))

    def test_total_weight(self):
        self.assertEqual(production_weight(1), 5000)  # 25 heats x 200 t
        self.assertEqual(production_weight(7, heats_per_day=20, heat_size=150), 21000)
        for seed in range(20):
            orders = SlabOrders(generate_slabs(total_weight=1230, seed=seed))
            self.assertEqual(sum(orders.weights), 1230)
            self.assertTrue(all(50 <= weight <= 400 for weight in orders.weights))
        self.assertEqual(len(generate_slabs(total_weight=50, seed=1)), 5)  # a single smallest order
        for bad in ({"total_weight": 1235}, {"total_weight": 40}, {"n_orders": 3, "total_weight": 500}, {}):
            with self.assertRaises(ValueError):
                generate_slabs(**bad)

    def test_carbon_levels(self):
        levels = evenly_spaced_levels(10)
        self.assertEqual(levels, (0.03, 0.057, 0.083, 0.11, 0.137, 0.163, 0.19, 0.217, 0.243, 0.27))
        self.assertEqual(evenly_spaced_levels(1), (0.15,))
        with self.assertRaises(ValueError):
            evenly_spaced_levels(0)
        slabs = generate_slabs(200, seed=1, carbon_levels=10)
        self.assertEqual({slab["carbon_content"] for slab in slabs}, set(levels))

    def test_synthetic_datasets_are_bundled_and_reproducible(self):
        self.assertEqual(len(SYNTHETIC_DATASETS), 6)
        self.assertLessEqual(set(SYNTHETIC_DATASETS), set(list_steel_datasets()))
        for name, settings in SYNTHETIC_DATASETS.items():
            self.assertEqual(load_steel_slabs(name), generate_slabs(**settings), name)
            orders = load_steel_orders(name)
            self.assertEqual(sum(orders.weights), settings["total_weight"])
            self.assertLessEqual(len({order["carbon_content"] for order in orders.heads}), 10)
        self.assertEqual(sum(load_steel_orders("slab_data_synthetic_7day_seed1").weights), 35000)
        with TemporaryDirectory() as directory:
            name = "slab_data_synthetic_1day_seed1"
            paths = write_synthetic_datasets(directory, {name: SYNTHETIC_DATASETS[name]})
            self.assertEqual(paths, [Path(directory) / f"{name}.csv"])
            self.assertEqual(read_slabs(paths[0]), load_steel_slabs(name))

    def test_article_datasets_are_bundled_and_reproducible(self):
        self.assertEqual(len(ARTICLE_DATASETS), 38)
        self.assertLessEqual(set(ARTICLE_DATASETS), set(list_steel_datasets()))
        self.assertIn("slab_data_synthetic_2day_c5_o250-350_seed3", ARTICLE_DATASETS)
        self.assertEqual(article_dataset_name(1, None, (50, 400), 2), "slab_data_synthetic_1day_ccont_o50-400_seed2")
        for name, settings in ARTICLE_DATASETS.items():
            slabs = load_steel_slabs(name)
            self.assertEqual(slabs, generate_slabs(**settings), name)
            orders = SlabOrders(slabs)
            self.assertEqual(sum(orders.weights), settings["total_weight"], name)
            low, high = settings["order_weight_range"]
            self.assertTrue(all(low <= weight <= high for weight in orders.weights), name)
            carbons = {order["carbon_content"] for order in orders.heads}
            if settings["carbon_levels"] is None:  # uniform 0.03-0.27, rounded to 2 decimals
                self.assertTrue(all(0.03 <= carbon <= 0.27 and round(carbon, 2) == carbon for carbon in carbons), name)
            else:
                self.assertLessEqual(len(carbons), settings["carbon_levels"], name)
        # the c10 / 50-400 t cells are the synthetic datasets of the same size and seed
        for days in (1, 2):
            for seed in (1, 2):
                self.assertEqual(load_steel_slabs(article_dataset_name(days, 10, (50, 400), seed)),
                                 load_steel_slabs(f"slab_data_synthetic_{days}day_seed{seed}"))

    def test_total_weight_rest_is_always_splittable(self):
        self.assertTrue(_splittable(0, 25, 35))
        self.assertTrue(_splittable(35, 25, 35))
        self.assertFalse(_splittable(36, 25, 35))
        self.assertFalse(_splittable(49, 25, 35))
        self.assertTrue(_splittable(50, 25, 35))
        for seed in range(20):
            orders = SlabOrders(generate_slabs(total_weight=1000, order_weight_range=(250, 350), seed=seed))
            self.assertEqual(sum(orders.weights), 1000)
            self.assertTrue(all(250 <= weight <= 350 for weight in orders.weights))

    def test_command_line_days(self):
        out = io.StringIO()
        with patch("sys.stdout", out):
            main(["--days", "0.5", "--carbon-levels", "4", "--seed", "3"])
        slabs = read_slabs(io.StringIO(out.getvalue()))
        self.assertEqual(slabs, generate_slabs(total_weight=2500, carbon_levels=4, seed=3))
        self.assertEqual(sum(slab["weight"] for slab in slabs), 2500)
