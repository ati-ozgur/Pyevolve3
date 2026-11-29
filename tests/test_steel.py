import io
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from pyevolve.planning.steel import (
    HARDNESS_PENALTY_TABLE,
    THICKNESS_DOWN_PENALTY_TABLE,
    THICKNESS_UP_PENALTY_TABLE,
    PENALTY_COST_WEIGHTS,
    TRANSITION_COSTS,
    WIDTH_PENALTY_TABLE,
    combined_penalty_transition_cost,
    convert_slab_csv_to_tsp,
    hardness_penalty_transition_cost,
    make_combined_penalty_cost,
    make_hardness_penalty_cost,
    make_simple_transition_cost,
    make_thickness_penalty_cost,
    make_widening_transition_cost,
    make_width_penalty_cost,
    read_slabs,
    simple_transition_cost,
    slabs_to_tsp,
    thickness_penalty_transition_cost,
    widening_transition_cost,
    width_jump_penalty,
    width_penalty_transition_cost,
)
from pyevolve.planning.tsplib import parse_tsplib

CSV = """width,thickness_end,carbon_content,weight,piece_id,carbon_group,mold_group,job_id
1500.0,4.0,0.05,27.5,1_1,10,100,1
1500.0,4.0,0.05,27.5,1_2,10,100,2
1600.0,3.5,0.15,30.0,2_3,100,100,3
1550.0,5.0,0.05,28.0,3_4,10,10,4
"""


def slabs():
    return read_slabs(io.StringIO(CSV))


def as_matrix(problem):
    nodes = list(problem.get_nodes())
    return [[problem.get_weight(i, j) for j in nodes] for i in nodes]


class SteelConversionTestCase(TestCase):
    def test_read_slabs_converts_numbers(self):
        first = slabs()[0]
        self.assertEqual(first["width"], 1500.0)
        self.assertEqual(first["carbon_group"], 10)
        self.assertEqual(first["piece_id"], "1_1")

    def test_simple_cost(self):
        a, _, b, c = slabs()
        self.assertEqual(simple_transition_cost(a, a), 0)
        # 100 width + 100 * 0.5 thickness + 1000 * 0.1 carbon + 500 carbon group change
        self.assertEqual(simple_transition_cost(a, b), 750)
        # 50 width + 100 * 1.0 thickness + 500 mold group change
        self.assertEqual(simple_transition_cost(a, c), 650)
        self.assertEqual(make_simple_transition_cost(width=0, thickness=0, carbon_content=0)(a, b), 500)

    def test_symmetric_cost_round_trips_as_upper_row(self):
        data = slabs()
        text = slabs_to_tsp(data, name="tiny")
        self.assertIn("TYPE: TSP\n", text)
        self.assertIn("EDGE_WEIGHT_FORMAT: UPPER_ROW\n", text)
        problem = parse_tsplib(text)
        self.assertEqual(problem.name, "tiny")
        self.assertEqual(problem.dimension, 4)
        expected = [[0 if i == j else simple_transition_cost(a, b) for j, b in enumerate(data)]
                    for i, a in enumerate(data)]
        self.assertEqual(as_matrix(problem), expected)

    def test_asymmetric_cost_becomes_atsp_full_matrix(self):
        def widening_costs_more(a, b):
            delta = b["width"] - a["width"]
            return 3 * delta if delta > 0 else -delta

        text = slabs_to_tsp(slabs(), cost=widening_costs_more)
        self.assertIn("TYPE: ATSP\n", text)
        self.assertIn("EDGE_WEIGHT_FORMAT: FULL_MATRIX\n", text)
        problem = parse_tsplib(text)
        self.assertEqual(problem.get_weight(0, 2), 300)
        self.assertEqual(problem.get_weight(2, 0), 100)
        self.assertEqual(problem.get_weight(1, 1), 0)

    def test_widening_cost(self):
        a, _, b, c = slabs()
        self.assertEqual(widening_transition_cost(a, a), 0)
        # 1500 -> 1600 widens by 100: simple 750 plus 2 * 100 extra; narrowing back is the simple 750
        self.assertEqual(widening_transition_cost(a, b), 950)
        self.assertEqual(widening_transition_cost(b, a), 750)
        self.assertEqual(widening_transition_cost(a, c), 650 + 2 * 50)
        self.assertEqual(make_widening_transition_cost(widening_factor=1)(a, b), simple_transition_cost(a, b))
        self.assertEqual(make_widening_transition_cost(widening_factor=2, width=2)(a, b), 750 + 100 + 2 * 100)

    def test_widening_cost_round_trips_as_atsp(self):
        problem = parse_tsplib(slabs_to_tsp(slabs(), cost="widening"))
        self.assertEqual(problem.type, "ATSP")
        self.assertEqual(problem.edge_weight_format, "FULL_MATRIX")
        self.assertEqual(problem.get_weight(0, 2), 950)
        self.assertEqual(problem.get_weight(2, 0), 750)

    def test_width_jump_penalty_table(self):
        self.assertEqual(width_jump_penalty(0), 0)
        self.assertEqual(width_jump_penalty(0.4), 1)
        self.assertEqual(width_jump_penalty(1), 1)  # upper bounds are inclusive
        self.assertEqual(width_jump_penalty(1.01), 2)
        self.assertEqual(width_jump_penalty(3.5), 5)
        self.assertEqual(width_jump_penalty(11.5), 150)
        self.assertEqual(width_jump_penalty(15), 200)
        self.assertEqual(width_jump_penalty(50), 1000)
        with self.assertRaises(ValueError):
            width_jump_penalty(50.1)
        self.assertEqual(width_jump_penalty(60, beyond=9999), 9999)
        with self.assertRaises(ValueError):
            width_jump_penalty(-1)

    def test_penalty_tables_increase(self):
        tables = (WIDTH_PENALTY_TABLE, THICKNESS_UP_PENALTY_TABLE, THICKNESS_DOWN_PENALTY_TABLE, HARDNESS_PENALTY_TABLE)
        for table in tables:
            bounds = [bound for bound, _ in table]
            points = [penalty for _, penalty in table]
            self.assertEqual(bounds, sorted(set(bounds)))
            self.assertEqual(points, sorted(set(points)))

    def test_thickness_penalty_cost(self):
        a, a2, b, c = slabs()  # thickness_end 4.0, 4.0, 3.5, 5.0 mm
        self.assertEqual(thickness_penalty_transition_cost(a, a2), 0)
        # 0.5 mm = 0.0197 in: down 14, up 7
        self.assertEqual(thickness_penalty_transition_cost(a, b), 14)
        self.assertEqual(thickness_penalty_transition_cost(b, a), 7)
        # 1.5 mm = 0.0591 in: up 33, down 66
        self.assertEqual(thickness_penalty_transition_cost(b, c), 33)
        self.assertEqual(thickness_penalty_transition_cost(c, b), 66)
        # only the excess over the allowed jump counts: 0.0591 - 0.05 = 0.0091 in
        self.assertEqual(make_thickness_penalty_cost(allowed_jump=0.05)(b, c), 3)
        self.assertEqual(make_thickness_penalty_cost(allowed_jump=0.06)(b, c), 0)
        allow_one_mm = make_thickness_penalty_cost(allowed_jump=lambda s, t: 1.0 / 25.4)
        self.assertEqual(allow_one_mm(b, c), 7)  # 0.5 mm excess
        self.assertEqual(TRANSITION_COSTS["thickness_penalty"], thickness_penalty_transition_cost)

    def test_hardness_penalty_cost(self):
        a, a2, b, _ = slabs()  # carbon_content 0.05, 0.05, 0.15 %
        self.assertEqual(hardness_penalty_transition_cost(a, a2), 0)
        # 0.10 % C = 10 points (10.000000000000002 before rounding) -> 10-19 row, both directions
        self.assertEqual(hardness_penalty_transition_cost(a, b), 5)
        self.assertEqual(hardness_penalty_transition_cost(b, a), 5)
        doubled = make_hardness_penalty_cost(hardness=lambda slab: slab["carbon_content"] * 200)
        self.assertEqual(doubled(a, b), 15)  # 20 units
        with self.assertRaises(ValueError):
            make_hardness_penalty_cost(hardness=lambda slab: slab["carbon_content"] * 1000)(a, b)  # 100 units
        self.assertEqual(TRANSITION_COSTS["hardness_penalty"], hardness_penalty_transition_cost)

    def test_combined_penalty_cost(self):
        a, a2, b, c = slabs()
        self.assertEqual(combined_penalty_transition_cost(a, a2), 0)
        # a -> b: width 1500 -> 1600 outward 15, thickness 4.0 -> 3.5 down 14, carbon 0.05 -> 0.15 hardness 5
        self.assertEqual(combined_penalty_transition_cost(a, b), 15 + 14 + 5)
        # b -> a: width inward 5, thickness up 7, hardness 5
        self.assertEqual(combined_penalty_transition_cost(b, a), 5 + 7 + 5)
        self.assertEqual(make_combined_penalty_cost(weights={"width": 2, "hardness": 0})(a, b), 2 * 15 + 14)
        widening_forbidden = make_combined_penalty_cost(width=make_width_penalty_cost(outward_factor=100))
        self.assertEqual(widening_forbidden(a, b), 100 * 5 + 14 + 5)
        with self.assertRaises(ValueError):
            make_combined_penalty_cost(weights={"carbon": 1})
        self.assertEqual(set(PENALTY_COST_WEIGHTS), {"width", "thickness", "hardness"})
        problem = parse_tsplib(slabs_to_tsp(slabs(), cost="combined_penalty"))
        self.assertEqual(problem.type, "ATSP")
        self.assertEqual(problem.get_weight(0, 2), 34)

    def test_width_penalty_cost(self):
        a, a2, b, c = slabs()  # widths 1500, 1500, 1600, 1550 mm
        self.assertEqual(width_penalty_transition_cost(a, a2), 0)
        # 100 mm = 3.94 in: inward 5 points, outward 3 * 5
        self.assertEqual(width_penalty_transition_cost(b, a), 5)
        self.assertEqual(width_penalty_transition_cost(a, b), 15)
        # 50 mm = 1.97 in -> 2 points
        self.assertEqual(width_penalty_transition_cost(c, a), 2)
        self.assertEqual(make_width_penalty_cost(outward_factor=1)(a, b), 5)
        self.assertEqual(make_width_penalty_cost(units_per_inch=10)(b, a), 90)  # 10 "inches" -> 9-10 row
        problem = parse_tsplib(slabs_to_tsp(slabs(), cost="width_penalty"))
        self.assertEqual(problem.type, "ATSP")
        self.assertEqual(problem.get_weight(0, 2), 15)
        self.assertEqual(problem.get_weight(2, 0), 5)

    def test_cost_by_name_and_unknown_name(self):
        self.assertIn("simple", TRANSITION_COSTS)
        self.assertEqual(slabs_to_tsp(slabs(), cost="simple"), slabs_to_tsp(slabs()))
        with self.assertRaises(ValueError):
            slabs_to_tsp(slabs(), cost="nope")

    def test_convert_file(self):
        with TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "orders.csv"
            csv_path.write_text(CSV)
            tsp_path = convert_slab_csv_to_tsp(csv_path)
            self.assertEqual(tsp_path, Path(tmp) / "orders.tsp")
            problem = parse_tsplib(tsp_path.read_text())
            self.assertEqual(problem.name, "orders")
            self.assertEqual(problem.dimension, 4)
            self.assertIn("simple_transition_cost", problem.comment)
