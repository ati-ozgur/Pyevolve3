import io
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from pyevolve.planning.steel import (
    TRANSITION_COSTS,
    convert_slab_csv_to_tsp,
    make_simple_transition_cost,
    make_widening_transition_cost,
    read_slabs,
    simple_transition_cost,
    slabs_to_tsp,
    widening_transition_cost,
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
