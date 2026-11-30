import io
import random
from statistics import mean
from unittest import TestCase
from unittest.mock import patch

from pyevolve.planning.steel import (
    SLAB_COLUMNS,
    SlabOrders,
    combined_penalty_transition_cost,
    default_carbon_group,
    generate_slabs,
    read_slabs,
    simple_transition_cost,
    truncated_bimodal_normal,
    write_slabs_csv,
)
from pyevolve.planning.steel.generator import main


class SteelGeneratorTestCase(TestCase):
    def setUp(self):
        self.slabs = generate_slabs(300, seed=7)
        self.orders = SlabOrders(self.slabs)

    def test_shape_and_orders(self):
        self.assertEqual(len(self.slabs), 3000)
        self.assertEqual(len(self.orders), 300)
        self.assertEqual(set(self.orders.pieces), {10})
        self.orders.require_identical_pieces()  # all pieces of an order are identical
        self.assertEqual(self.slabs[0]["piece_id"], "1_1")
        self.assertEqual(self.slabs[10]["piece_id"], "2_11")  # pieces numbered across the file
        self.assertEqual(set(self.slabs[0]), set(SLAB_COLUMNS))

    def test_ranges_of_table_1(self):
        widths = [order["width"] for order in self.orders.heads]
        self.assertTrue(all(1000 <= width <= 2000 for width in widths))
        # bimodal: both halves are populated, few values near the middle
        self.assertGreater(sum(width < 1500 for width in widths), 100)
        self.assertGreater(sum(width > 1500 for width in widths), 100)
        self.assertLess(sum(1450 < width < 1550 for width in widths), 30)
        self.assertTrue(all(250 <= weight <= 350 for weight in self.orders.weights))
        self.assertTrue(all(25 <= slab["weight"] <= 35 for slab in self.slabs))
        carbons = [order["carbon_content"] for order in self.orders.heads]
        self.assertTrue(all(0.03 <= carbon <= 0.27 and round(carbon, 2) == carbon for carbon in carbons))
        for slab in self.slabs:
            self.assertEqual(slab["carbon_group"], default_carbon_group(slab["carbon_content"]))

    def test_thickness_from_weight_width_and_csp_length(self):
        for order, weight in zip(self.orders.heads, self.orders.weights):
            # weight [t] = 7.9 t/m^3 * volume; implied CSP length must lie in 3.5e6-7.5e6 mm
            length = weight / (7.9e-9 * order["width"] * order["thickness_end"])
            self.assertTrue(3.5e6 - 1e-3 <= length <= 7.5e6 + 1e-3)
        self.assertTrue(all(1.6 < order["thickness_end"] < 45 for order in self.orders.heads))

    def test_seed_rng_and_global_state(self):
        state = random.getstate()
        self.assertEqual(generate_slabs(5, seed=1), generate_slabs(5, seed=1))
        self.assertEqual(random.getstate(), state)  # the global random state is not used
        self.assertEqual(generate_slabs(5, seed=1), generate_slabs(5, rng=random.Random(1)))
        with self.assertRaises(ValueError):
            generate_slabs(5, seed=1, rng=random.Random(1))
        with self.assertRaises(ValueError):
            generate_slabs(0)

    def test_bundled_data_settings(self):
        levels = (0.03, 0.07, 0.11, 0.15, 0.19, 0.23)
        slabs = generate_slabs(100, 4, seed=2, width_modes=(1750,), width_range=(1500, 2000), carbon_levels=levels)
        self.assertTrue(all(1500 <= slab["width"] <= 2000 for slab in slabs))
        self.assertLessEqual({slab["carbon_content"] for slab in slabs}, set(levels))
        self.assertEqual({slab["carbon_group"] for slab in slabs if slab["carbon_content"] <= 0.11}, {10})
        self.assertEqual({slab["carbon_group"] for slab in slabs if slab["carbon_content"] >= 0.15}, {100})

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
            main(["3", "--pieces", "2", "--seed", "5"])
        self.assertEqual(read_slabs(io.StringIO(out.getvalue())), generate_slabs(3, 2, seed=5))
