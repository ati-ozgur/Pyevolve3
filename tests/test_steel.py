import hashlib
import io
import json
import random
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from pyevolve.planning.steel import (
    COFFIN_VIOLATION_PENALTY,
    HARDNESS_PENALTY_TABLE,
    HEAT_WASTE_PENALTY,
    MM_PER_INCH,
    PENALTY_COST_WEIGHTS,
    ROLL_CHANGE_COST,
    THICKNESS_DOWN_FACTOR,
    THICKNESS_DOWN_PENALTY_TABLE,
    THICKNESS_UP_PENALTY_TABLE,
    THICKNESS_UP_PENALTY_TABLE_INCHES,
    TRANSITION_COSTS,
    WIDTH_INWARD_PENALTY_TABLE,
    WIDTH_INWARD_PENALTY_TABLE_INCHES,
    WIDTH_OUTWARD_FACTOR,
    WIDTH_OUTWARD_PENALTY_TABLE,
    WIDTH_PENALTY_TABLE,
    CampaignRules,
    CostBreakdown,
    OrderCampaignModel,
    ScoreCache,
    SlabCampaignModel,
    SlabOrders,
    brinell_hardness,
    campaign_cost,
    carbon_change_pair_cost,
    carbon_change_penalty,
    carbon_points,
    campaign_starts,
    coffin_transition_cost,
    combined_penalty_transition_cost,
    convert_slab_csv_to_tsp,
    cost_components,
    describe_cost,
    hardness_penalty_transition_cost,
    list_steel_datasets,
    load_steel_orders,
    load_steel_slabs,
    make_block_move_mutator,
    make_cached_evaluator,
    make_combined_penalty_cost,
    make_hardness_penalty_cost,
    make_heat_crossover,
    make_heat_mutator,
    make_order_heat_crossover,
    make_order_block_initializator,
    make_order_crossover,
    make_order_sequence_cost,
    make_run_mutator,
    make_simple_transition_cost,
    make_slab_sequence_cost,
    make_sorted_initializator,
    make_thickness_penalty_cost,
    make_widening_transition_cost,
    make_width_penalty_cost,
    order_sequence_of,
    read_slabs,
    scale_penalty_table,
    scale_table_bounds,
    sequence_cost,
    simple_transition_cost,
    slabs_to_tsp,
    split_into_heats,
    thickness_penalty_transition_cost,
    widening_transition_cost,
    width_jump_penalty,
    width_penalty_transition_cost,
)
from pyevolve.planning.steel import sequencing as sequencing_module
from pyevolve.planning.tsp_helper import PERMUTATION_CROSSOVERS, PERMUTATION_MUTATORS
from pyevolve.planning.tsplib import parse_tsplib
from pyevolve.representations import G1DList

CSV = """width,thickness_end,carbon_content,weight,piece_id,job_id
1500.0,4.0,0.05,27.5,1_1,1
1500.0,4.0,0.05,27.5,1_2,2
1600.0,3.5,0.15,30.0,2_3,3
1550.0,5.0,0.05,28.0,3_4,4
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
        self.assertEqual(first["carbon_content"], 0.05)
        self.assertEqual(first["piece_id"], "1_1")

    def test_simple_cost(self):
        a, _, b, c = slabs()
        self.assertEqual(simple_transition_cost(a, a), 0)
        # 100 width + 100 * 0.5 thickness + 1000 * 0.1 carbon
        self.assertEqual(simple_transition_cost(a, b), 250)
        # 50 width + 100 * 1.0 thickness
        self.assertEqual(simple_transition_cost(a, c), 150)
        self.assertEqual(make_simple_transition_cost(width=0, thickness=0)(a, b), 100)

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
        # 1500 -> 1600 widens by 100: simple 250 plus 2 * 100 extra; narrowing back is the simple 250
        self.assertEqual(widening_transition_cost(a, b), 450)
        self.assertEqual(widening_transition_cost(b, a), 250)
        self.assertEqual(widening_transition_cost(a, c), 150 + 2 * 50)
        self.assertEqual(make_widening_transition_cost(widening_factor=1)(a, b), simple_transition_cost(a, b))
        self.assertEqual(make_widening_transition_cost(widening_factor=2, width=2)(a, b), 250 + 100 + 2 * 100)

    def test_widening_cost_round_trips_as_atsp(self):
        problem = parse_tsplib(slabs_to_tsp(slabs(), cost="widening"))
        self.assertEqual(problem.type, "ATSP")
        self.assertEqual(problem.edge_weight_format, "FULL_MATRIX")
        self.assertEqual(problem.get_weight(0, 2), 450)
        self.assertEqual(problem.get_weight(2, 0), 250)

    def test_width_jump_penalty_table(self):
        self.assertEqual(width_jump_penalty(0), 0)
        self.assertEqual(width_jump_penalty(10), 1)  # jumps in mm
        self.assertEqual(width_jump_penalty(25), 1)  # upper bounds are inclusive
        self.assertEqual(width_jump_penalty(25.4), 2)  # 1 in: past the rounded 25 mm bound
        self.assertEqual(width_jump_penalty(90), 5)
        self.assertEqual(width_jump_penalty(290), 150)
        self.assertEqual(width_jump_penalty(380), 200)
        self.assertEqual(width_jump_penalty(1300), 1000)
        with self.assertRaisesRegex(ValueError, "mm"):
            width_jump_penalty(1301)
        self.assertEqual(width_jump_penalty(1500, beyond=9999), 9999)
        with self.assertRaises(ValueError):
            width_jump_penalty(-1)

    def test_penalty_tables_increase(self):
        tables = (WIDTH_INWARD_PENALTY_TABLE, WIDTH_OUTWARD_PENALTY_TABLE, THICKNESS_UP_PENALTY_TABLE,
                  THICKNESS_DOWN_PENALTY_TABLE, HARDNESS_PENALTY_TABLE)
        for table in tables:
            bounds = [bound for bound, _ in table]
            points = [penalty for _, penalty in table]
            self.assertEqual(bounds, sorted(set(bounds)))
            self.assertEqual(points, sorted(set(points)))

    def test_derived_penalty_tables(self):
        self.assertEqual(scale_penalty_table(((1, 2), (5, 7)), 3), ((1, 6), (5, 21)))
        # the article's Table 3 "gauge jump down" column, printed values
        self.assertEqual([points for _, points in THICKNESS_DOWN_PENALTY_TABLE],
                         [6, 14, 24, 36, 50, 66, 84, 104, 132, 198, 398])
        self.assertEqual(THICKNESS_DOWN_PENALTY_TABLE,
                         scale_penalty_table(THICKNESS_UP_PENALTY_TABLE, THICKNESS_DOWN_FACTOR))
        self.assertEqual(THICKNESS_DOWN_FACTOR, 2)
        self.assertEqual(WIDTH_OUTWARD_PENALTY_TABLE,
                         scale_penalty_table(WIDTH_INWARD_PENALTY_TABLE, WIDTH_OUTWARD_FACTOR))
        self.assertIs(WIDTH_PENALTY_TABLE, WIDTH_INWARD_PENALTY_TABLE)  # old name kept as an alias
        # the default tables are the article's inch tables converted to mm, rounded to 2 significant digits
        # (the width table rounds 50.8 and 76.2 mm to 50 and 75 mm instead of 51 and 76 mm)
        width_rounded = list(scale_table_bounds(WIDTH_INWARD_PENALTY_TABLE_INCHES, MM_PER_INCH, significant_digits=2))
        width_rounded[1:3] = [(50, 2), (75, 3)]
        self.assertEqual(WIDTH_INWARD_PENALTY_TABLE, tuple(width_rounded))
        # (the thickness table rounds 0.508 and 0.762 mm to 0.5 and 0.75 mm instead of 0.51 and 0.76 mm)
        thickness_rounded = list(scale_table_bounds(THICKNESS_UP_PENALTY_TABLE_INCHES, MM_PER_INCH,
                                                    significant_digits=2))
        thickness_rounded[1:3] = [(0.5, 7), (0.75, 12)]
        self.assertEqual(THICKNESS_UP_PENALTY_TABLE, tuple(thickness_rounded))
        self.assertEqual(scale_table_bounds(((0.01, 3),), 25.4), ((0.254, 3),))
        self.assertEqual(scale_table_bounds(((6, 20), (7, 30)), 25.4, significant_digits=2), ((150, 20), (180, 30)))
        self.assertEqual(WIDTH_OUTWARD_FACTOR, 3)

    def test_width_outward_uses_derived_table(self):
        a, _, b, _ = slabs()  # widths 1500, 1600 mm: 100 mm -> 5 points inward
        self.assertEqual(width_penalty_transition_cost(a, b), WIDTH_OUTWARD_FACTOR * 5)
        self.assertEqual(make_width_penalty_cost(outward_factor=2)(a, b), 10)
        far = {**b, "width": 1500 + 1400}  # a 1400 mm jump is beyond the table (max 1300 mm)
        self.assertEqual(make_width_penalty_cost(beyond=2000)(far, a), 2000)
        self.assertEqual(make_width_penalty_cost(beyond=2000, outward_factor=3)(a, far), 6000)

    def test_thickness_penalty_cost(self):
        a, a2, b, c = slabs()  # thickness_end 4.0, 4.0, 3.5, 5.0 mm
        self.assertEqual(thickness_penalty_transition_cost(a, a2), 0)
        # 0.5 mm: 0.25-0.5 mm row (bounds are inclusive), down 14, up 7
        self.assertEqual(thickness_penalty_transition_cost(a, b), 14)
        self.assertEqual(thickness_penalty_transition_cost(b, a), 7)
        # 1.5 mm: 1.3-1.5 mm row, up 33, down 66
        self.assertEqual(thickness_penalty_transition_cost(b, c), 33)
        self.assertEqual(thickness_penalty_transition_cost(c, b), 66)
        # only the excess over the allowed jump (in mm) counts: 1.5 - 1.3 = 0.2 mm
        self.assertEqual(make_thickness_penalty_cost(allowed_jump=1.3)(b, c), 3)
        self.assertEqual(make_thickness_penalty_cost(allowed_jump=1.5)(b, c), 0)
        allow_one_mm = make_thickness_penalty_cost(allowed_jump=lambda s, t: 1.0)
        self.assertEqual(allow_one_mm(b, c), 7)  # 0.5 mm excess
        in_inches = {"thickness_end": 3.5 / 25.4}, {"thickness_end": 5.0 / 25.4}
        self.assertEqual(make_thickness_penalty_cost(mm_per_unit=MM_PER_INCH)(*in_inches), 33)
        self.assertEqual(TRANSITION_COSTS["thickness_penalty"], thickness_penalty_transition_cost)

    def test_hardness_penalty_cost(self):
        a, a2, b, _ = slabs()  # carbon_content 0.05, 0.05, 0.15 %
        self.assertEqual(hardness_penalty_transition_cost(a, a2), 0)
        self.assertEqual(brinell_hardness(a), 95)  # 80 + 300 x 0.05
        # 0.10 % C = 30 HB -> 30-39 row, both directions
        self.assertEqual(hardness_penalty_transition_cost(a, b), 35)
        self.assertEqual(hardness_penalty_transition_cost(b, a), 35)
        # 0.03 % C = 9 HB is still in the free 0-9 row, 0.04 % C = 12 HB is not
        self.assertEqual(hardness_penalty_transition_cost(a, {"carbon_content": 0.08}), 0)
        self.assertEqual(hardness_penalty_transition_cost(a, {"carbon_content": 0.09}), 5)
        old = make_hardness_penalty_cost(hardness=carbon_points)  # 0.10 % C = 10 points -> 10-19 row
        self.assertEqual(old(a, b), 5)
        doubled = make_hardness_penalty_cost(hardness=lambda slab: slab["carbon_content"] * 200)
        self.assertEqual(doubled(a, b), 15)  # 20 units
        with self.assertRaises(ValueError):
            make_hardness_penalty_cost(hardness=lambda slab: slab["carbon_content"] * 1000)(a, b)  # 100 units
        self.assertEqual(TRANSITION_COSTS["hardness_penalty"], hardness_penalty_transition_cost)

    def test_combined_penalty_cost(self):
        a, a2, b, c = slabs()
        self.assertEqual(combined_penalty_transition_cost(a, a2), 0)
        # a -> b: width 1500 -> 1600 outward 15, thickness 4.0 -> 3.5 down 14, carbon 0.05 -> 0.15 (30 HB) hardness 35
        self.assertEqual(combined_penalty_transition_cost(a, b), 15 + 14 + 35)
        # b -> a: width inward 5, thickness up 7, hardness 35
        self.assertEqual(combined_penalty_transition_cost(b, a), 5 + 7 + 35)
        self.assertEqual(make_combined_penalty_cost(weights={"width": 2, "hardness": 0})(a, b), 2 * 15 + 14)
        widening_forbidden = make_combined_penalty_cost(width=make_width_penalty_cost(outward_factor=100))
        self.assertEqual(widening_forbidden(a, b), 100 * 5 + 14 + 35)
        with self.assertRaises(ValueError):
            make_combined_penalty_cost(weights={"carbon": 1})
        self.assertEqual(set(PENALTY_COST_WEIGHTS), {"width", "thickness", "hardness"})
        problem = parse_tsplib(slabs_to_tsp(slabs(), cost="combined_penalty"))
        self.assertEqual(problem.type, "ATSP")
        self.assertEqual(problem.get_weight(0, 2), 64)

    def test_width_penalty_cost(self):
        a, a2, b, c = slabs()  # widths 1500, 1500, 1600, 1550 mm
        self.assertEqual(width_penalty_transition_cost(a, a2), 0)
        # 100 mm: 75-100 mm row, inward 5 points, outward 3 * 5
        self.assertEqual(width_penalty_transition_cost(b, a), 5)
        self.assertEqual(width_penalty_transition_cost(a, b), 15)
        # 50 mm: 25-50 mm row -> 2 points
        self.assertEqual(width_penalty_transition_cost(c, a), 2)
        self.assertEqual(make_width_penalty_cost(outward_factor=1)(a, b), 5)
        self.assertEqual(make_width_penalty_cost(mm_per_unit=2.5)(b, a), 90)  # 250 mm -> 230-250 mm row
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


ORDERS_CSV = """width,thickness_end,carbon_content,weight,piece_id,job_id
1600.0,4.0,0.05,10.0,1_1,1
1600.0,4.0,0.05,10.0,1_2,2
1500.0,4.0,0.05,10.0,2_3,3
1500.0,4.0,0.05,10.0,2_4,4
1700.0,4.0,0.05,10.0,3_5,5
"""


def free_rules(**settings):
    """Campaign rules with unscored heats unless given (the library default scores heat waste)."""
    settings.setdefault("heat_waste_penalty", 0)
    return CampaignRules(**settings)


def slab_orders():
    return SlabOrders(read_slabs(io.StringIO(ORDERS_CSV)))


class FakeChromosome:
    def __init__(self, sequence):
        self.genomeList = list(sequence)

    def getInternalList(self):
        return self.genomeList

    def setInternalList(self, sequence):
        self.genomeList = list(sequence)


class SteelOrdersTestCase(TestCase):
    def test_grouping(self):
        orders = slab_orders()
        self.assertEqual(len(orders), 3)
        self.assertEqual(orders.order_ids, ["1", "2", "3"])
        self.assertEqual(orders.orders, [[0, 1], [2, 3], [4]])
        self.assertEqual(orders.order_of_slab, [0, 0, 1, 1, 2])
        self.assertEqual(orders.weights, [20.0, 20.0, 10.0])
        self.assertEqual(orders.pieces, [2, 2, 1])
        self.assertEqual(orders.expand([2, 0, 1]), [4, 0, 1, 2, 3])
        self.assertTrue(orders.pieces_identical())

    def test_runs_and_splits(self):
        orders = slab_orders()
        self.assertEqual(orders.runs([0, 1, 2, 4, 3]), [[0, 1], [2], [4], [3]])
        self.assertEqual(orders.count_splits([0, 1, 2, 3, 4]), 0)
        self.assertEqual(orders.count_splits([0, 2, 1, 3, 4]), 2)

    def test_differing_pieces_are_detected(self):
        slabs = read_slabs(io.StringIO(ORDERS_CSV))
        slabs[1]["width"] = 1650.0
        orders = SlabOrders(slabs)
        self.assertFalse(orders.pieces_identical())
        with self.assertRaises(ValueError):
            OrderCampaignModel(orders)

    def test_bundled_datasets(self):
        names = list_steel_datasets()
        self.assertEqual(len(names), 46)  # 2 csp_final + 6 synthetic (1, 2, 7 days x 2 seeds) + 38 article
        self.assertEqual(sum("synthetic" in name for name in names), 44)
        orders = load_steel_orders(names[1])
        self.assertEqual((len(orders), len(orders.slabs)), (80, 800))
        self.assertTrue(orders.pieces_identical())
        with self.assertRaises(FileNotFoundError):
            load_steel_slabs("nope")


class SteelSequenceCostTestCase(TestCase):
    def test_slab_and_order_sequence_costs_agree(self):
        orders = slab_orders()
        cost = widening_transition_cost
        order_sequence = [2, 0, 1]
        slab_sequence = orders.expand(order_sequence)
        expected = sequence_cost(orders.slabs, cost, slab_sequence)
        self.assertEqual(expected, cost(orders.slabs[4], orders.slabs[0]) + cost(orders.slabs[1], orders.slabs[2]))
        self.assertEqual(make_slab_sequence_cost(orders.slabs, cost)(FakeChromosome(slab_sequence)), expected)
        self.assertEqual(make_order_sequence_cost(orders, "widening")(FakeChromosome(order_sequence)), expected)


class SteelCampaignTestCase(TestCase):
    def test_rules_validation(self):
        with self.assertRaises(ValueError):
            CampaignRules(warmup_length=0)

    def test_order_campaign_coffin_and_warmup(self):
        # widths: order 0 = 1600 (2 slabs), order 1 = 1500 (2 slabs), order 2 = 1700 (1 slab)
        orders = slab_orders()
        unlimited = OrderCampaignModel(orders, free_rules(max_weight=100, warmup_length=None))
        # 1500 -> 1600 -> 1700 only widens: all warm-up, no violation
        result = unlimited.details([1, 0, 2])
        self.assertEqual(result.violations, 0)
        self.assertEqual(result.campaigns, [[1, 0, 2]])
        transition = coffin_transition_cost
        heads = orders.heads
        self.assertEqual(result.total, 200 + transition(heads[1], heads[0]) + transition(heads[0], heads[2]))
        # 1600 -> 1500 narrows (body), then 1700 widens: violation
        self.assertEqual(unlimited.details([0, 1, 2]).violations, 1)
        # order 1 fills slabs 0-1, order 0 starts at slab 2, order 2 at slab 4
        short = OrderCampaignModel(orders, free_rules(max_weight=100, warmup_length=2))
        self.assertEqual(short.details([1, 0, 2]).violations, 2)
        for warmup_length, violations in ((3, 1), (4, 1), (5, 0)):
            model = OrderCampaignModel(orders, free_rules(max_weight=100, warmup_length=warmup_length))
            self.assertEqual(model.details([1, 0, 2]).violations, violations)
        self.assertEqual(short.walk([1, 0, 2]), short.details([1, 0, 2]).total)
        self.assertEqual(short.evaluator(FakeChromosome([1, 0, 2])), short.walk([1, 0, 2]))

    def test_order_campaign_breaks(self):
        orders = slab_orders()
        model = OrderCampaignModel(orders, free_rules(max_weight=30, warmup_length=None))
        result = model.details([0, 1, 2])
        self.assertEqual(result.campaigns, [[0], [1, 2]])
        # two roll changes, no transition across the break, 1500 -> 1700 is warm-up widening
        self.assertEqual(result.total, 2 * 200 + coffin_transition_cost(orders.heads[1], orders.heads[2]))
        self.assertEqual(result.violations, 0)

    def test_slab_campaign_matches_order_campaign_on_whole_orders(self):
        orders = slab_orders()
        rules = free_rules(max_weight=1000, warmup_length=2)
        order_model, slab_model = OrderCampaignModel(orders, rules), SlabCampaignModel(orders, rules)
        for order_sequence in ([0, 1, 2], [1, 0, 2], [2, 1, 0]):
            expected = order_model.details(order_sequence)
            result = slab_model.details(orders.expand(order_sequence))
            self.assertEqual((result.total, result.violations), (expected.total, expected.violations))

    def test_slab_campaign_reports_splits_without_cost(self):
        orders = slab_orders()  # order 0: slabs 0-1 (1600), order 1: slabs 2-3 (1500), order 2: slab 4 (1700)
        model = SlabCampaignModel(orders, free_rules(max_weight=1000, warmup_length=None))
        for sequence in ([0, 1, 2, 3, 4], [0, 2, 1, 3, 4], [0, 2, 4, 3, 1], [4, 0, 1, 2, 3]):
            result = model.details(sequence)
            self.assertEqual(result.splits, orders.count_splits(sequence))
            self.assertEqual(result.total, model.walk(sequence))
        # splitting order 1 around order 0 costs only what the sequence itself costs:
        # widths 1500 -> 1600 -> 1500 -> 1700 = three transitions
        # and one coffin violation (the last widening is in the body), no split penalty
        whole, split = model.details([0, 1, 2, 3, 4]), model.details([2, 0, 1, 3, 4])
        self.assertEqual((whole.splits, split.splits, split.violations), (0, 1, 1))
        heads, rules = orders.heads, model.rules
        self.assertEqual(split.total, rules.roll_change_cost + coffin_transition_cost(heads[1], heads[0])
                         + coffin_transition_cost(heads[0], heads[1]) + coffin_transition_cost(heads[1], heads[2])
                         + rules.coffin_violation_penalty)
        # an order continuing right after a campaign break is not a split
        breaks = SlabCampaignModel(orders, free_rules(max_weight=15)).details([0, 1, 2, 3, 4])
        self.assertEqual(len(breaks.campaigns), 5)
        self.assertEqual(breaks.splits, 0)
        self.assertEqual(OrderCampaignModel(orders, free_rules()).details([0, 1, 2]).splits, 0)
        self.assertFalse(hasattr(CampaignRules(), "split_penalty"))

    def test_slab_campaign_split_order_uses_warmup(self):
        orders = slab_orders()
        model = SlabCampaignModel(orders, free_rules(max_weight=1000, warmup_length=2))
        # 1500 (slab 2), 1600 x2, 1500 (slab 3), 1700: the widening into 1600 is in the warm-up, 1700 is not
        result = model.details([2, 0, 1, 3, 4])
        self.assertEqual(result.violations, 1)
        self.assertEqual(result.campaigns, [[2, 0, 1, 3, 4]])
        breaks = SlabCampaignModel(orders, free_rules(max_weight=25, warmup_length=2)).details([0, 1, 2, 3, 4])
        self.assertEqual(breaks.campaigns, [[0, 1], [2, 3], [4]])


class SteelOperatorsTestCase(TestCase):
    def test_order_block_initializator(self):
        orders = slab_orders()
        genome = FakeChromosome([])
        with patch("pyevolve.planning.steel.sequencing.rand_sample", return_value=[[4], [0, 1], [2, 3]]):
            make_order_block_initializator(orders)(genome)
        self.assertEqual(genome.genomeList, [4, 0, 1, 2, 3])

    def test_block_move_mutator(self):
        orders = slab_orders()
        mutator = make_block_move_mutator(orders)
        genome = FakeChromosome([0, 1, 2, 3, 4])
        with patch("pyevolve.planning.steel.sequencing.randomFlipCoin", return_value=True), \
                patch("pyevolve.planning.steel.sequencing.rand_randrange", return_value=1), \
                patch("pyevolve.planning.steel.sequencing.rand_randint", return_value=3):
            self.assertEqual(mutator(genome, pmut=1.0), 1)
        # the run of order 0 (slabs 0, 1) moves after slabs 2, 3, 4
        self.assertEqual(genome.genomeList, [2, 3, 4, 0, 1])
        with patch("pyevolve.planning.steel.sequencing.randomFlipCoin", return_value=False):
            self.assertEqual(mutator(genome, pmut=0.0), 0)
        self.assertEqual(genome.genomeList, [2, 3, 4, 0, 1])

    def test_run_mutator_moves_one_run_with_ism(self):
        orders = slab_orders()  # orders 0: slabs 0, 1; 1: slabs 2, 3; 2: slab 4
        mutator = make_run_mutator(orders)
        genome = FakeChromosome([0, 1, 2, 3, 4])
        with patch("pyevolve.Util.randomFlipCoin", return_value=True), \
                patch("pyevolve.perturbations.permutation.mutation.rand_randint", side_effect=[0, 2]):
            self.assertEqual(mutator(genome, pmut=1.0), 1)
        # ISM on the runs [0, 1] [2, 3] [4]: the first run ends up last
        self.assertEqual(genome.genomeList, [2, 3, 4, 0, 1])
        with patch("pyevolve.Util.randomFlipCoin", return_value=False):
            self.assertEqual(mutator(genome, pmut=0.0), 0)
        self.assertEqual(genome.genomeList, [2, 3, 4, 0, 1])

    def test_run_mutator_keeps_existing_splits(self):
        orders = slab_orders()
        genome = FakeChromosome([0, 2, 3, 1, 4])  # order 0 is split into two runs
        with patch("pyevolve.Util.randomFlipCoin", return_value=True), \
                patch("pyevolve.perturbations.permutation.mutation.rand_randint", side_effect=[3, 0]):
            make_run_mutator(orders)(genome, pmut=1.0)
        self.assertEqual(genome.genomeList, [4, 0, 2, 3, 1])

    def test_run_mutator_single_run(self):
        orders = slab_orders()
        genome = FakeChromosome([0, 1])
        self.assertEqual(make_run_mutator(orders)(genome, pmut=1.0), 0)
        self.assertEqual(genome.genomeList, [0, 1])

    def test_run_mutator_never_splits_an_order(self):
        # every permutation mutator, on random sequences with and without splits
        orders = slab_orders()
        for name, inner in PERMUTATION_MUTATORS.items():
            mutator = make_run_mutator(orders, inner)
            for seed in range(200):
                with self.subTest(mutator=name, seed=seed):
                    rng = random.Random(seed)
                    sequence = rng.sample(range(5), 5)
                    runs_before = Counter(orders.order_of_slab[run[0]] for run in orders.runs(sequence))
                    genome = FakeChromosome(sequence)
                    random.seed(seed)
                    mutator(genome, pmut=1.0)
                    self.assertEqual(sorted(genome.genomeList), list(range(5)))
                    runs_after = Counter(orders.order_of_slab[run[0]] for run in orders.runs(genome.genomeList))
                    for order, count in runs_after.items():
                        self.assertLessEqual(count, runs_before[order])

    def test_sorted_initializator(self):
        slabs = read_slabs(io.StringIO(ORDERS_CSV))
        slabs[4]["carbon_content"] = 0.10  # order 2 (1700) has its own carbon content
        orders = SlabOrders(slabs)
        genome = FakeChromosome([])
        target = "pyevolve.planning.steel.sequencing"
        # sorted: group order [0.10, 0.05]; inside group 0.05 descending width: order 0 (1600), order 1 (1500)
        with patch(f"{target}.randomFlipCoin", return_value=True), \
                patch(f"{target}.rand_sample", side_effect=[[0.10, 0.05], [2], [1, 0]]):
            make_sorted_initializator(orders, sorted_share=1.0)(genome)
        self.assertEqual(genome.genomeList, [2, 0, 1])
        with patch(f"{target}.randomFlipCoin", return_value=True), \
                patch(f"{target}.rand_sample", side_effect=[[0.05, 0.10], [1, 0], [2]]):
            make_sorted_initializator(orders, unit="slab")(genome)
        self.assertEqual(genome.genomeList, [0, 1, 2, 3, 4])
        # not sorted: a random permutation of the orders
        with patch(f"{target}.randomFlipCoin", return_value=False), \
                patch(f"{target}.rand_sample", return_value=[1, 2, 0]):
            make_sorted_initializator(orders, unit="slab")(genome)
        self.assertEqual(genome.genomeList, [2, 3, 4, 0, 1])
        # a custom group and key: one group, ascending width
        with patch(f"{target}.randomFlipCoin", return_value=True), \
                patch(f"{target}.rand_sample", side_effect=[["all"], [0, 1, 2]]):
            make_sorted_initializator(orders, group=lambda slab: "all", key=lambda slab: slab["width"])(genome)
        self.assertEqual(genome.genomeList, [1, 0, 2])
        with self.assertRaises(ValueError):
            make_sorted_initializator(orders, unit="campaign")

    def test_sorted_initializator_permutations(self):
        orders = load_steel_orders(list_steel_datasets()[1])
        random.seed(3)
        for unit, size in (("order", len(orders)), ("slab", len(orders.slabs))):
            initializator = make_sorted_initializator(orders, sorted_share=0.5, unit=unit)
            for _ in range(10):
                genome = FakeChromosome([])
                initializator(genome)
                self.assertEqual(sorted(genome.genomeList), list(range(size)))
                if unit == "slab":
                    self.assertEqual(orders.count_splits(genome.genomeList), 0)

    def test_order_sequence_of(self):
        orders = slab_orders()
        self.assertEqual(order_sequence_of(orders, [2, 0, 3, 4, 1]), [1, 0, 2])

    def test_order_crossover_keeps_orders_whole(self):
        orders = slab_orders()
        mom, dad = G1DList.G1DList(5), G1DList.G1DList(5)
        mom.setInternalList([0, 1, 2, 3, 4])  # orders 0, 1, 2
        dad.setInternalList([4, 2, 0, 3, 1])  # orders 2, 1 (split), 0 (split) -> order sequence 2, 1, 0
        crossover = make_order_crossover(orders)
        with patch("pyevolve.perturbations.permutation.order.rand_randint", side_effect=[1, 2]):
            sister, brother = crossover(None, mom=mom, dad=dad, count=2)
        # sister: dad's middle order (1) at position 1, the rest in mom's order from c2: 2, 0 -> [0, 1, 2]
        self.assertEqual(sister.getInternalList(), [0, 1, 2, 3, 4])
        # brother: mom's middle order (1) at position 1, the rest in dad's order from c2: 0, 2 -> [2, 1, 0]
        self.assertEqual(brother.getInternalList(), [4, 2, 3, 0, 1])
        self.assertEqual(orders.count_splits(brother.getInternalList()), 0)
        with patch("pyevolve.perturbations.permutation.order.rand_randint", side_effect=[2, 1]):
            sister, brother = crossover(None, mom=mom, dad=dad, count=1)
        self.assertIsNone(brother)

    def test_order_crossover_passes_order_genomes_and_params(self):
        orders = slab_orders()
        seen = {}

        def reverse_crossover(genome, **args):
            seen["mom"], seen["dad"] = args["mom"].getInternalList(), args["dad"].getInternalList()
            seen["params"] = args["mom"].getParam("distance_matrix_list")
            seen["extra"] = args["extra"]
            child = args["mom"].clone()
            child.setInternalList(list(reversed(args["mom"].getInternalList())))
            return child, None

        mom, dad = G1DList.G1DList(5), G1DList.G1DList(5)
        mom.setInternalList([0, 1, 2, 3, 4])
        dad.setInternalList([4, 2, 0, 3, 1])
        matrix = [[0, 1, 2], [1, 0, 3], [2, 3, 0]]
        crossover = make_order_crossover(orders, crossover=reverse_crossover, distance_matrix=matrix)
        sister, brother = crossover(None, mom=mom, dad=dad, count=1, extra="kept")
        self.assertEqual(seen, {"mom": [0, 1, 2], "dad": [2, 1, 0], "params": matrix, "extra": "kept"})
        self.assertEqual(sister.getInternalList(), [4, 2, 3, 0, 1])
        self.assertIsNone(brother)

    def test_order_crossover_random_parents(self):
        orders = load_steel_orders(list_steel_datasets()[1])
        model = SlabCampaignModel(orders)
        size = len(orders.slabs)
        random.seed(11)
        for name, library_crossover in PERMUTATION_CROSSOVERS.items():
            crossover = make_order_crossover(orders, library_crossover, distance_matrix=model.transition)
            for _ in range(3):
                mom, dad = G1DList.G1DList(size), G1DList.G1DList(size)
                mom.setInternalList(random.sample(range(size), size))  # heavily split parents
                dad.setInternalList(random.sample(range(size), size))
                for child in crossover(None, mom=mom, dad=dad, count=2):
                    self.assertEqual(sorted(child.getInternalList()), list(range(size)), name)
                    self.assertEqual(orders.count_splits(child.getInternalList()), 0, name)


def heat_slabs():
    """Orders 1-3: carbon 0.05, 0.05, 0.10; slabs of 60 t, 60 t and 50 t; widths descending."""
    rows = []
    for order, (carbon, weight, width, count) in enumerate(((0.05, 60.0, 1900.0, 3), (0.05, 60.0, 1800.0, 2),
                                                           (0.10, 50.0, 1700.0, 3)), start=1):
        for piece in range(count):
            rows.append({"width": width, "thickness_end": 4.0, "carbon_content": carbon, "weight": weight,
                         "piece_id": f"{order}_{len(rows)}", "job_id": len(rows)})
    return SlabOrders(rows)  # slabs 0-2 order 1, 3-4 order 2, 5-7 order 3


class SteelHeatTestCase(TestCase):
    def test_split_into_heats(self):
        orders = heat_slabs()
        slabs = orders.slabs
        # 60+60+60 = 180 <= 200, the 4th 60 t slab opens a new heat; the carbon change opens another
        self.assertEqual(split_into_heats(slabs, list(range(8))), [[0, 1, 2], [3, 4], [5, 6, 7]])
        self.assertEqual(split_into_heats(slabs, list(range(8)), heat_size=120), [[0, 1], [2, 3], [4], [5, 6], [7]])
        # alternating grades: every slab its own heat
        self.assertEqual(split_into_heats(slabs, [0, 5, 1, 6]), [[0], [5], [1], [6]])
        # a roll change (campaign start at position 1) forces a new heat
        self.assertEqual(split_into_heats(slabs, [0, 1, 2], campaign_starts={1}), [[0], [1, 2]])
        self.assertEqual(split_into_heats(slabs, [0, 5], grade=lambda slab: "same"), [[0, 5]])

    def test_campaign_rules_heat_settings(self):
        rules = CampaignRules()
        self.assertEqual(rules.heat_size, 200)
        self.assertEqual((rules.coffin_violation_penalty, rules.roll_change_cost, rules.heat_waste_penalty),
                         (COFFIN_VIOLATION_PENALTY, ROLL_CHANGE_COST, HEAT_WASTE_PENALTY))
        self.assertEqual((COFFIN_VIOLATION_PENALTY, ROLL_CHANGE_COST, HEAT_WASTE_PENALTY), (50, 200, 5))
        self.assertIn("heat_size=200", repr(rules))
        with self.assertRaises(ValueError):
            CampaignRules(heat_size=0)

    def test_carbon_change_penalty(self):
        # default: one full heat of waste, recomputed from the current heat size and waste penalty
        self.assertIsNone(CampaignRules().carbon_change_penalty)
        self.assertEqual(carbon_change_penalty(CampaignRules()), 200 * HEAT_WASTE_PENALTY)
        rules = CampaignRules(heat_size=150, heat_waste_penalty=2)
        self.assertEqual(carbon_change_penalty(rules), 300)
        rules.heat_waste_penalty = 4
        self.assertEqual(carbon_change_penalty(rules), 600)
        self.assertEqual(carbon_change_penalty(free_rules()), 0)  # heat waste not scored -> no carbon penalty
        self.assertEqual(carbon_change_penalty(CampaignRules(carbon_change_penalty=75)), 75)
        self.assertEqual(carbon_change_penalty(CampaignRules(heat_waste_penalty=0, carbon_change_penalty=75)), 75)

    def test_carbon_change_pair_cost(self):
        # the penalty plus half a heat of waste, following the rules like the evaluator
        self.assertEqual(carbon_change_pair_cost(CampaignRules()), 200 * HEAT_WASTE_PENALTY + 100 * HEAT_WASTE_PENALTY)
        self.assertEqual(carbon_change_pair_cost(CampaignRules(heat_size=150, heat_waste_penalty=2)), 300 + 150)
        explicit = CampaignRules(carbon_change_penalty=70)
        self.assertEqual(carbon_change_pair_cost(explicit), 70 + 100 * HEAT_WASTE_PENALTY)
        self.assertEqual(carbon_change_pair_cost(free_rules()), 0)  # heats not scored
        self.assertEqual(carbon_change_pair_cost(free_rules(carbon_change_penalty=70)), 70)

    def test_slab_model_carbon_changes(self):
        orders = heat_slabs()  # slabs 0-4 carbon 0.05 (60 t), 5-7 carbon 0.10 (50 t)
        free = free_rules(max_weight=1000, warmup_length=None)
        # alternating grades: 3 carbon changes, one heat per slab
        result = SlabCampaignModel(orders, free).details([0, 5, 1, 6])
        self.assertEqual((result.heats, result.carbon_changes), (4, 3))
        self.assertIn("carbon_changes=3", repr(result))
        # a full heat followed by a carbon change still counts: 0.05 heat 180 t | 0.10 heat
        self.assertEqual(SlabCampaignModel(orders, free).details([0, 1, 2, 5]).carbon_changes, 1)
        # a carbon change exactly at a roll change is not counted: campaigns [0-4] (300 t) and [5-7]
        at_roll_change = SlabCampaignModel(orders, free_rules(max_weight=300, warmup_length=None))
        result = at_roll_change.details(list(range(8)))
        self.assertEqual([len(campaign) for campaign in result.campaigns], [5, 3])
        self.assertEqual(result.carbon_changes, 0)
        # only the carbon penalty scored (no waste): the evaluator still measures the heats
        only_carbon = SlabCampaignModel(orders, free_rules(max_weight=1000, warmup_length=None,
                                                           carbon_change_penalty=70))
        no_heats = SlabCampaignModel(orders, free)
        self.assertEqual(only_carbon.walk([0, 5, 1, 6]), no_heats.walk([0, 5, 1, 6]) + 3 * 70)

    def test_distance_matrix(self):
        orders = heat_slabs()  # carbon: order 0 and 1 0.05, order 2 0.10
        unscored = SlabCampaignModel(orders, free_rules(max_weight=1000))  # heats not scored: no carbon penalty
        self.assertEqual(unscored.distance_matrix(), unscored.transition)
        model = SlabCampaignModel(orders, CampaignRules(max_weight=1000))
        matrix = model.distance_matrix()
        penalty = carbon_change_pair_cost(model.rules)  # one heat of waste plus half a heat of expected waste
        for a in range(3):
            for b in range(3):
                extra = penalty if (a == 2) != (b == 2) else 0
                self.assertEqual(matrix[a][b], model.transition[a][b] + extra)
        self.assertEqual(model.distance_matrix(carbon_aware=False), model.transition)
        self.assertIsNot(model.distance_matrix(carbon_aware=False), model.transition)  # a copy
        explicit = OrderCampaignModel(orders, CampaignRules(max_weight=1000, carbon_change_penalty=70))
        self.assertEqual(explicit.distance_matrix()[0][2], explicit.transition[0][2] + 70 + 100 * HEAT_WASTE_PENALTY)
        self.assertEqual(explicit.distance_matrix()[0][1], explicit.transition[0][1])

    def test_distance_matrix_follows_the_evaluator(self):
        # summed along a sequence, the distances should stay close to the evaluator's total (they are its pairwise
        # part); without the carbon cost they came to 0.2-0.5 of it
        orders = load_steel_orders("slab_data_synthetic_1day_seed1")
        model = OrderCampaignModel(orders, CampaignRules())
        aware, plain = model.distance_matrix(), model.distance_matrix(carbon_aware=False)
        random.seed(3)
        for share in (1.0, 0.0):  # sorted by carbon content, then random
            initializator = make_sorted_initializator(orders, sorted_share=share)
            for _ in range(5):
                genome = FakeChromosome([])
                initializator(genome)
                sequence, total = genome.genomeList, model.walk(genome.genomeList)
                pairs = list(zip(sequence, sequence[1:]))
                self.assertTrue(0.8 < sum(aware[a][b] for a, b in pairs) / total < 1.25)
                self.assertLess(sum(plain[a][b] for a, b in pairs) / total, 0.6)

    def test_slab_model_heat_waste(self):
        orders = heat_slabs()
        sequence = list(range(8))
        free = SlabCampaignModel(orders, free_rules(max_weight=1000, warmup_length=None))
        result = free.details(sequence)
        # heats 180 t, 120 t, 150 t -> waste 20 + 80 + 50
        self.assertEqual((result.heats, result.heat_waste, result.carbon_changes), (3, 150, 1))
        penalized = SlabCampaignModel(orders, free_rules(max_weight=1000, warmup_length=None, heat_waste_penalty=2))
        # waste 150 t x 2 + one carbon change x one full heat of waste (200 t x 2)
        self.assertEqual(penalized.walk(sequence), free.walk(sequence) + 2 * 150 + 1 * 200 * 2)
        self.assertEqual(penalized.details(sequence).total, penalized.walk(sequence))
        # a roll change after 120 t forces a new heat: 120 | 60 | 120 | 150
        breaks = SlabCampaignModel(orders, free_rules(max_weight=120, warmup_length=None)).details(sequence)
        self.assertEqual([len(campaign) for campaign in breaks.campaigns], [2, 2, 2, 2])
        # campaigns [0 1] [2 3] [4 5] [6 7]; heats [0 1] [2 3] [4] [5] [6 7] (roll changes and the grade change)
        self.assertEqual(breaks.heats, 5)
        self.assertEqual(breaks.heat_waste, 80 + 80 + 140 + 150 + 100)
        self.assertEqual(breaks.carbon_changes, 1)  # slabs 4 | 5 inside campaign [4 5]

    def test_order_model_heats(self):
        orders = heat_slabs()
        for rules in (free_rules(max_weight=1000, heat_waste_penalty=3), free_rules(max_weight=200),
                      free_rules(max_weight=300, heat_waste_penalty=1)):
            order_model = OrderCampaignModel(orders, rules)
            for order_sequence in ([0, 1, 2], [2, 0, 1], [0, 2, 1]):
                result = order_model.details(order_sequence)
                # the heats of the expanded slab sequence, restarted where the model's campaigns start
                starts, position = set(), 0
                for campaign in result.campaigns:
                    starts.add(position)
                    position += sum(orders.pieces[order] for order in campaign)
                heats = split_into_heats(orders.slabs, orders.expand(order_sequence), campaign_starts=starts - {0})
                waste = sum(200 - sum(orders.slabs[slab]["weight"] for slab in heat) for heat in heats)
                # carbon changes: consecutive heats of different carbon that are not split by a roll change
                heat_starts = [sum(len(heat) for heat in heats[:i]) for i in range(len(heats))]
                changes = sum(1 for i in range(1, len(heats)) if heat_starts[i] not in starts
                              and orders.slabs[heats[i][0]]["carbon_content"]
                              != orders.slabs[heats[i - 1][0]]["carbon_content"])
                self.assertEqual((result.heats, result.heat_waste, result.carbon_changes),
                                 (len(heats), waste, changes))
                no_heat_total = OrderCampaignModel(orders, free_rules(max_weight=rules.max_weight)).walk(
                    order_sequence)
                self.assertEqual(result.total, no_heat_total + rules.heat_waste_penalty * (waste + 200 * changes))
                self.assertEqual(order_model.walk(order_sequence), result.total)
        # [0, 1, 2] with max_weight 200: campaigns [0] [1] [2] -> heats 180, 120, 150 t
        result = OrderCampaignModel(orders, free_rules(max_weight=200)).details([0, 1, 2])
        self.assertEqual((len(result.campaigns), result.heats, result.heat_waste), (3, 3, 150))

    def test_heat_crossover(self):
        orders = heat_slabs()  # grades: slabs 0-4 carbon 0.05, slabs 5-7 carbon 0.10
        mom, dad = G1DList.G1DList(8), G1DList.G1DList(8)
        mom.setInternalList([0, 1, 2, 3, 4, 5, 6, 7])  # heats [0 1 2] [3 4] [5 6 7]
        dad.setInternalList([5, 0, 6, 3, 7, 1, 4, 2])  # grades alternate: every slab its own heat
        crossover = make_heat_crossover(orders)
        target = "pyevolve.planning.steel.sequencing.rand_randint"
        # sister: mom's heats 1..2 = [3 4] [5 6 7]; the rest of dad is [0 1 2];
        # the run starts with 0.05, so it goes after [0 1 2] (grade matches on the left)
        with patch(target, side_effect=[1, 3]):
            sister, brother = crossover(None, mom=mom, dad=dad, count=1)
        self.assertEqual(sister.getInternalList(), [0, 1, 2, 3, 4, 5, 6, 7])
        self.assertIsNone(brother)
        # sister: mom's heat 0 = [0 1 2] (0.05); rest of dad [5 6 | 3 | 7 | 4]: one-side matches at 2, 3, 4, 5;
        # the nearest to the run's donor position 0 is 2 -> [5 6 0 1 2 3 7 4]
        # brother: dad's heats 2..3 = [6] [3] (0.10 ... 0.05); rest of mom [0 1 2 | 4 | 5 7]:
        # one-side matches at 0, 3 and 6; the nearest to the run's donor position 2 is 3 -> [0 1 2 6 3 4 5 7]
        with patch(target, side_effect=[0, 1, 2, 4]):
            sister, brother = crossover(None, mom=mom, dad=dad, count=2)
        self.assertEqual(sister.getInternalList(), [5, 6, 0, 1, 2, 3, 7, 4])
        self.assertEqual(brother.getInternalList(), [0, 1, 2, 6, 3, 4, 5, 7])

    def test_heat_crossover_random_parents(self):
        orders = load_steel_orders(list_steel_datasets()[1])
        crossover = make_heat_crossover(orders)
        size = len(orders.slabs)
        random.seed(5)
        for _ in range(10):
            mom, dad = G1DList.G1DList(size), G1DList.G1DList(size)
            mom.setInternalList(orders.expand(random.sample(range(len(orders)), len(orders))))
            dad.setInternalList(random.sample(range(size), size))
            sister, brother = crossover(None, mom=mom, dad=dad, count=2)
            for child in (sister, brother):
                sequence = child.getInternalList()
                self.assertEqual(sorted(sequence), list(range(size)))
                for heat in split_into_heats(orders.slabs, sequence):
                    self.assertEqual(len({orders.slabs[slab]["carbon_content"] for slab in heat}), 1)
                    self.assertLessEqual(sum(orders.slabs[slab]["weight"] for slab in heat), 200)

    def test_campaign_aware_heat_crossover(self):
        orders = heat_slabs()  # slabs 0-4: 60 t of carbon 0.05, slabs 5-7: 50 t of carbon 0.10
        mom, dad = G1DList.G1DList(8), G1DList.G1DList(8)
        mom.setInternalList(list(range(8)))
        dad.setInternalList([5, 0, 6, 3, 7, 1, 4, 2])
        target = "pyevolve.planning.steel.sequencing.rand_randint"
        # without campaigns mom's first heat is [0 1 2]; with 120 t campaigns [0 1] [2 3] ... it is [0 1]
        with patch(target, side_effect=[0, 1]):
            unaware = make_heat_crossover(orders)(None, mom=mom, dad=dad, count=1)[0]
        with patch(target, side_effect=[0, 1]):
            aware = make_heat_crossover(orders, max_weight=120)(None, mom=mom, dad=dad, count=1)[0]
        # rest of dad [5 6 | 3 | 7 | 4 2]: the first one-side match nearest to position 0 is boundary 2
        self.assertEqual(unaware.getInternalList(), [5, 6, 0, 1, 2, 3, 7, 4])
        self.assertEqual(aware.getInternalList(), [5, 6, 0, 1, 3, 7, 4, 2])

    def test_heat_crossover_distance_matrix(self):
        carbons = (0.05, 0.05, 0.10, 0.10, 0.10, 0.10)
        rows = [{"width": 1500.0, "thickness_end": 4.0, "carbon_content": carbon, "weight": 50.0,
                 "piece_id": f"{order + 1}_{order}"} for order, carbon in enumerate(carbons)]
        orders = SlabOrders(rows)  # one slab per order
        mom, dad = G1DList.G1DList(6), G1DList.G1DList(6)
        mom.setInternalList([0, 1, 2, 3, 4, 5])  # heats [0 1] (0.05) [2 3 4 5] (0.10, 200 t)
        dad.setInternalList([5, 3, 0, 4, 2, 1])
        distances = [[10] * 6 for _ in range(6)]
        distances[5][4] = distances[4][3] = 1  # cheap chain 5 -> 4 -> 3
        distances[2][0] = 1  # the copied heat [0 1] fits best after slab 2
        target = "pyevolve.planning.steel.sequencing.rand_randint"
        # sister: mom's heat 0 = [0 1]; without a matrix the rest keeps its sequence in dad [5 3 4 2]
        with patch(target, side_effect=[0, 1]):
            plain = make_heat_crossover(orders)(None, mom=mom, dad=dad, count=1)[0]
        self.assertEqual([slab for slab in plain.getInternalList() if slab > 1], [5, 3, 4, 2])
        # with the matrix the rest is chained IGX-like from 5 (5 -> 4 -> 3 -> 2);
        # of the heat boundaries 0 and 4 the run adds the least distance at 4
        with patch(target, side_effect=[0, 1]):
            aware = make_heat_crossover(orders, distance_matrix=distances)(None, mom=mom, dad=dad, count=1)[0]
        self.assertEqual(aware.getInternalList(), [5, 4, 3, 2, 0, 1])

    def test_heat_crossover_distance_matrix_random_parents(self):
        orders = load_steel_orders(list_steel_datasets()[1])
        size = len(orders.slabs)
        distances = [[random.Random(a * 10000 + b).random() for b in range(size)] for a in range(size)]
        crossover = make_heat_crossover(orders, max_weight=2000, distance_matrix=distances)
        random.seed(3)
        for _ in range(5):
            mom, dad = G1DList.G1DList(size), G1DList.G1DList(size)
            mom.setInternalList(random.sample(range(size), size))
            dad.setInternalList(random.sample(range(size), size))
            before = (list(mom.getInternalList()), list(dad.getInternalList()))
            for count in (1, 2):
                children = [child for child in crossover(None, mom=mom, dad=dad, count=count) if child is not None]
                self.assertEqual(len(children), count)
                for child in children:
                    self.assertEqual(sorted(child.getInternalList()), list(range(size)))
            self.assertEqual((mom.getInternalList(), dad.getInternalList()), before)

    def test_order_heat_crossover(self):
        rows = [{"width": width, "thickness_end": 4.0, "carbon_content": carbon, "weight": 50.0,
                 "piece_id": f"{order + 1}_{order}"}
                for order, (carbon, width) in enumerate(((0.05, 1900.0), (0.10, 1800.0), (0.05, 1700.0),
                                                         (0.10, 1600.0)))]
        orders = SlabOrders(rows)  # one slab per order, so slab and order indexes are equal
        mom, dad = G1DList.G1DList(4), G1DList.G1DList(4)
        mom.setInternalList([0, 2, 1, 3])  # carbon runs [0 2] (0.05) [1 3] (0.10)
        dad.setInternalList([1, 0, 3, 2])  # four carbon runs of one order each
        crossover = make_order_heat_crossover(orders)
        # sister: mom's run 0 = [0 2]; rest of dad [1 3] has no 0.05 neighbour and every place narrows on one side,
        # so the place nearest to the run's donor position 0 wins
        # brother: dad's run 1 = [0] (0.05, 1900 mm); rest of mom [2 1 3]: boundaries 0 (before order 2) and 1 (after
        # it) both touch 0.05, boundary 0 also narrows on both sides (1900 -> 1700), so it beats the nearer boundary 1
        with patch("pyevolve.planning.steel.sequencing.rand_randint", side_effect=[0, 1, 1, 2]):
            sister, brother = crossover(None, mom=mom, dad=dad, count=2)
        self.assertEqual(sister.getInternalList(), [0, 2, 1, 3])
        self.assertEqual(brother.getInternalList(), [0, 2, 1, 3])
        with patch("pyevolve.planning.steel.sequencing.rand_randint", side_effect=[0, 1]):
            sister, brother = crossover(None, mom=mom, dad=dad, count=1)
        self.assertIsNone(brother)

    def test_order_heat_crossover_distance_matrix(self):
        carbons = (0.05, 0.05, 0.10, 0.10, 0.10, 0.10)
        rows = [{"width": 1500.0, "thickness_end": 4.0, "carbon_content": carbon, "weight": 50.0,
                 "piece_id": f"{order + 1}_{order}"} for order, carbon in enumerate(carbons)]
        orders = SlabOrders(rows)  # one slab per order, so slab and order indexes are equal
        mom, dad = G1DList.G1DList(6), G1DList.G1DList(6)
        mom.setInternalList([0, 1, 2, 3, 4, 5])  # carbon runs [0 1] (0.05) [2 3 4 5] (0.10)
        dad.setInternalList([5, 3, 0, 4, 2, 1])
        distances = [[10] * 6 for _ in range(6)]
        distances[5][4] = distances[4][3] = 1  # cheap chain 5 -> 4 -> 3
        distances[2][0] = 1  # the copied run [0 1] fits best after order 2
        target = "pyevolve.planning.steel.sequencing.rand_randint"
        # sister: mom's run 0 = [0 1]; rest of dad [5 3 4 2] keeps dad's order without a matrix
        with patch(target, side_effect=[0, 1]):
            plain = make_order_heat_crossover(orders)(None, mom=mom, dad=dad, count=1)[0]
        self.assertEqual([order for order in plain.getInternalList() if order > 1], [5, 3, 4, 2])
        # with the matrix the rest is chained IGX-like from 5 (5 -> 4 -> 3 -> 2) and the run goes after 2
        with patch(target, side_effect=[0, 1]):
            aware = make_order_heat_crossover(orders, distance_matrix=distances)(None, mom=mom, dad=dad, count=1)[0]
        self.assertEqual(aware.getInternalList(), [5, 4, 3, 2, 0, 1])

    def test_heat_crossover_variants(self):
        # The ablation of heatIGX: the rest in its sequence in the other parent
        # or chained like IGX, the copied run inserted by carbon match or by the least added distance;
        # same setup as test_heat_crossover_distance_matrix.
        carbons = (0.05, 0.05, 0.10, 0.10, 0.10, 0.10)
        rows = [{"width": 1500.0, "thickness_end": 4.0, "carbon_content": carbon, "weight": 50.0,
                 "piece_id": f"{order + 1}_{order}"} for order, carbon in enumerate(carbons)]
        orders = SlabOrders(rows)  # one slab per order, so slab and order indexes are equal
        mom, dad = G1DList.G1DList(6), G1DList.G1DList(6)
        mom.setInternalList([0, 1, 2, 3, 4, 5])
        dad.setInternalList([5, 3, 0, 4, 2, 1])
        distances = [[10] * 6 for _ in range(6)]
        distances[5][4] = distances[4][3] = 1  # cheap chain 5 -> 4 -> 3
        distances[2][0] = 1  # the copied run [0 1] fits best after 2
        target = "pyevolve.planning.steel.sequencing.rand_randint"
        # the copied run [0 1] (0.05) has no carbon match in the rest (all 0.10),
        # so by carbon it goes to the place nearest to its donor position 0; by distance it goes after 2
        expected = {("parent", "carbon"): [0, 1, 5, 3, 4, 2],  # heat: the matrix is not looked at
                    ("igx", "carbon"): [0, 1, 5, 4, 3, 2],  # heatChain
                    ("parent", "distance"): [5, 3, 4, 2, 0, 1],  # heatInsert
                    ("igx", "distance"): [5, 4, 3, 2, 0, 1]}  # heatIGX
        for make in (make_heat_crossover, make_order_heat_crossover):
            for (sequence, insertion), child in expected.items():
                with self.subTest(crossover=make.__name__, rest_sequence=sequence, insertion=insertion):
                    crossover = make(orders, distance_matrix=distances, rest_sequence=sequence, insertion=insertion)
                    with patch(target, side_effect=[0, 1]):
                        sister = crossover(None, mom=mom, dad=dad, count=1)[0]
                    self.assertEqual(sister.getInternalList(), child)

    def test_heat_crossover_variant_arguments(self):
        orders = heat_slabs()
        distances = [[1] * 8 for _ in range(8)]
        for make in (make_heat_crossover, make_order_heat_crossover):
            for arguments in ({"rest_sequence": "igx"}, {"insertion": "distance"},
                              {"rest_sequence": "igx", "insertion": "carbon"}):
                with self.subTest(crossover=make.__name__, **arguments), self.assertRaises(ValueError):
                    make(orders, **arguments)  # "igx" and "distance" need a distance matrix
            for arguments in ({"rest_sequence": "dad"}, {"insertion": "width"}):
                with self.subTest(crossover=make.__name__, **arguments), self.assertRaises(ValueError):
                    make(orders, distance_matrix=distances, **arguments)
            make(orders, rest_sequence="parent", insertion="carbon")  # heat needs no matrix

    def test_heat_crossover_variants_regression(self):
        # The defaults and the explicit variants against the children of heat and heatIGX before the variants were
        # added (sha256 of the children of six seeded parent pairs, recorded with the code of commit cd13445);
        # every variant draws the same random numbers, so all four copy the same run
        orders = load_steel_orders(list_steel_datasets()[1])
        size, order_count = len(orders.slabs), len(orders)
        slab_matrix = [[random.Random(a * 10000 + b).random() for b in range(size)] for a in range(size)]
        order_matrix = [[random.Random(a * 1000 + b).random() for b in range(order_count)] for a in range(order_count)]

        def children_and_draws(crossover):
            random.seed(11)
            children, draws = [], []
            draw = sequencing_module.rand_randint

            def recorded(low, high):
                value = draw(low, high)
                draws.append(value)
                return value

            with patch("pyevolve.planning.steel.sequencing.rand_randint", side_effect=recorded):
                for _ in range(6):
                    mom, dad = G1DList.G1DList(size), G1DList.G1DList(size)
                    mom.setInternalList(orders.expand(random.sample(range(order_count), order_count)))
                    dad.setInternalList(random.sample(range(size), size))
                    children.append([child.getInternalList() for child in crossover(None, mom=mom, dad=dad, count=2)])
            return hashlib.sha256(json.dumps(children).encode()).hexdigest()[:16], draws

        def direct(**arguments):
            return make_heat_crossover(orders, max_weight=2000, **arguments)

        def order(**arguments):
            return make_order_heat_crossover(orders, **arguments)

        cases = (
            (direct(), "41ead18fc71d2c6c"),
            (direct(rest_sequence="parent", insertion="carbon"), "41ead18fc71d2c6c"),
            (direct(distance_matrix=slab_matrix, rest_sequence="parent", insertion="carbon"), "41ead18fc71d2c6c"),
            (direct(distance_matrix=slab_matrix), "09d9942d7c50ae7a"),
            (direct(distance_matrix=slab_matrix, rest_sequence="igx", insertion="distance"), "09d9942d7c50ae7a"),
            (direct(distance_matrix=slab_matrix, rest_sequence="igx", insertion="carbon"), None),
            (direct(distance_matrix=slab_matrix, rest_sequence="parent", insertion="distance"), None),
            (order(), "b6e4df1e18ad2e5c"),
            (order(rest_sequence="parent", insertion="carbon"), "b6e4df1e18ad2e5c"),
            (order(distance_matrix=order_matrix, rest_sequence="parent", insertion="carbon"), "b6e4df1e18ad2e5c"),
            (order(distance_matrix=order_matrix), "cf78f55fcc221861"),
            (order(distance_matrix=order_matrix, rest_sequence="igx", insertion="distance"), "cf78f55fcc221861"),
            (order(distance_matrix=order_matrix, rest_sequence="igx", insertion="carbon"), None),
            (order(distance_matrix=order_matrix, rest_sequence="parent", insertion="distance"), None),
        )
        results = [children_and_draws(crossover) for crossover, _ in cases]
        for number, ((_, expected), (digest, draws)) in enumerate(zip(cases, results)):
            with self.subTest(case=number):
                group = results[0] if number < 7 else results[7]
                self.assertEqual(draws, group[1])
                if expected is not None:
                    self.assertEqual(digest, expected)
        # the two new variants differ from heat, from heatIGX and from each other
        for first in (0, 7):
            digests = [results[first + index][0] for index in (0, 3, 5, 6)]
            self.assertEqual(len(set(digests)), 4)

    def test_order_heat_crossover_random_parents(self):
        orders = load_steel_orders(list_steel_datasets()[1])
        distances = [[random.Random(a * 1000 + b).random() for b in range(len(orders))] for a in range(len(orders))]
        for matrix in (None, distances):
            crossover = make_order_heat_crossover(orders, distance_matrix=matrix)
            self.check_order_heat_crossover(orders, crossover)

    def check_order_heat_crossover(self, orders, crossover):
        size = len(orders.slabs)
        random.seed(7)
        for _ in range(10):
            mom, dad = G1DList.G1DList(size), G1DList.G1DList(size)
            mom.setInternalList(orders.expand(random.sample(range(len(orders)), len(orders))))
            dad.setInternalList(random.sample(range(size), size))  # splits in a parent are fine
            before = (list(mom.getInternalList()), list(dad.getInternalList()))
            for count in (1, 2):
                children = [child for child in crossover(None, mom=mom, dad=dad, count=count) if child is not None]
                self.assertEqual(len(children), count)
                for child in children:
                    sequence = child.getInternalList()
                    self.assertEqual(sorted(sequence), list(range(size)))
                    self.assertEqual(orders.count_splits(sequence), 0)
            self.assertEqual((mom.getInternalList(), dad.getInternalList()), before)

    def test_heat_mutator_top_up(self):
        orders = heat_slabs()  # slabs 0-4: 60 t of carbon 0.05, slabs 5-7: 50 t of carbon 0.10
        genome = G1DList.G1DList(8)
        genome.setInternalList([0, 5, 6, 1, 2, 3, 7, 4])  # heats [0] [5 6] [1 2 3] [7] [4]
        mutator = make_heat_mutator(orders)
        target = "pyevolve.planning.steel.sequencing"
        # top up heat [5 6] (100 t, 0.10): the lightest other 0.10 heat [7] moves behind it -> [5 6 7] (150 t)
        with patch(f"{target}.randomFlipCoin", return_value=True), patch(f"{target}.rand_random", return_value=0.9), \
                patch(f"{target}.rand_randrange", return_value=1):  # underfilled heats: [0] [5 6] [7] [4]
            self.assertEqual(mutator(genome, pmut=1.0), 1)
        self.assertEqual(genome.getInternalList(), [0, 5, 6, 7, 1, 2, 3, 4])
        # top up heat [0] (60 t): 140 t free -> [4] (lightest 0.05 heat, 60 t) and then 60 t from [1 2 3] fit
        with patch(f"{target}.randomFlipCoin", return_value=True), patch(f"{target}.rand_random", return_value=0.9), \
                patch(f"{target}.rand_randrange", return_value=0):
            self.assertEqual(mutator(genome, pmut=1.0), 1)
        self.assertEqual(genome.getInternalList(), [0, 4, 1, 5, 6, 7, 2, 3])
        self.assertEqual(split_into_heats(orders.slabs, genome.getInternalList())[0], [0, 4, 1])

    def test_heat_mutator_move_heat(self):
        orders = heat_slabs()
        genome = G1DList.G1DList(8)
        genome.setInternalList([5, 0, 6, 1, 7, 2, 3, 4])  # heats [5] [0] [6] [1] [7] [2 3 4]
        mutator = make_heat_mutator(orders)
        target = "pyevolve.planning.steel.sequencing"
        # move heat [7] (index 4) behind its partner [5] (partners [5] [6], choice 0)
        with patch(f"{target}.randomFlipCoin", return_value=True), patch(f"{target}.rand_random", return_value=0.1), \
                patch(f"{target}.rand_randrange", side_effect=[4, 0]):
            self.assertEqual(mutator(genome, pmut=1.0), 1)
        self.assertEqual(genome.getInternalList(), [5, 7, 0, 6, 1, 2, 3, 4])
        with patch(f"{target}.randomFlipCoin", return_value=False):
            self.assertEqual(mutator(genome, pmut=0.0), 0)

    def test_heat_mutator_random_sequences(self):
        orders = load_steel_orders(list_steel_datasets()[1])
        mutator = make_heat_mutator(orders)
        size = len(orders.slabs)
        random.seed(9)
        model = SlabCampaignModel(orders)
        genome = G1DList.G1DList(size)
        genome.setInternalList(random.sample(range(size), size))
        heats_before = model.details(genome.getInternalList()).heats
        for _ in range(200):
            mutator(genome, pmut=1.0)
            self.assertEqual(sorted(genome.getInternalList()), list(range(size)))
        self.assertLess(model.details(genome.getInternalList()).heats, heats_before)

    def test_campaign_starts_match_model(self):
        orders = load_steel_orders(list_steel_datasets()[1])
        size = len(orders.slabs)
        random.seed(4)
        for max_weight in (300, 2000):
            model = SlabCampaignModel(orders, free_rules(max_weight=max_weight))
            for _ in range(5):
                sequence = random.sample(range(size), size)
                expected, position = set(), 0
                for campaign in model.details(sequence).campaigns:
                    expected.add(position)
                    position += len(campaign)
                self.assertEqual(campaign_starts(orders.slabs, sequence, max_weight), expected - {0})

    def test_campaign_aware_heat_mutator(self):
        orders = heat_slabs()  # slabs 0-4: 60 t of carbon 0.05, slabs 5-7: 50 t of carbon 0.10
        rules = free_rules(max_weight=170)
        sequence = [0, 1, 5, 2, 6, 3, 7, 4]  # campaigns [0 1 5] [2 6 3] [7 4], each 170 t or less
        self.assertEqual(campaign_starts(orders.slabs, sequence, 170), {3, 6})
        target = "pyevolve.planning.steel.sequencing"

        def mutate(mutator, random_value, choices):
            genome = G1DList.G1DList(8)
            genome.setInternalList(list(sequence))  # the mutator rearranges the genome's list in place
            with patch(f"{target}.randomFlipCoin", return_value=True), \
                    patch(f"{target}.rand_random", return_value=random_value), \
                    patch(f"{target}.rand_randrange", side_effect=choices):
                mutator(genome, pmut=1.0)
            return genome.getInternalList()

        aware = make_heat_mutator(orders, campaign_rules=rules)
        unaware = make_heat_mutator(orders)
        # heats [0 1] [5] | [2] [6] [3] | [7] [4]; top up [2] (index 2):
        # its campaign is full (170 t), so only [3] from the same campaign moves;
        # unaware, [4] from the last campaign moves too
        self.assertEqual(mutate(aware, 0.9, [2]), [0, 1, 5, 2, 3, 6, 7, 4])
        self.assertEqual(mutate(unaware, 0.9, [2]), [0, 1, 5, 2, 3, 4, 6, 7])
        # move heat [3] (index 4): its partners [0 1], [2], [4]; aware picks the one in its campaign, [2]
        self.assertEqual(mutate(aware, 0.1, [4, 0]), [0, 1, 5, 2, 3, 6, 7, 4])
        # unaware, the partners of [3] are not filtered by campaign: partner 0 = [0 1] from the first campaign
        self.assertEqual(mutate(unaware, 0.1, [4, 0]), [0, 1, 3, 5, 2, 6, 7, 4])


class SteelScoreCacheTestCase(TestCase):
    def test_score_cache_lru(self):
        calls = []

        def compute(sequence):
            calls.append(list(sequence))
            return sum(sequence)

        cache = ScoreCache(maxsize=2)
        self.assertEqual(cache.score([1, 2], compute), 3)
        self.assertEqual(cache.score([1, 2], compute), 3)
        self.assertEqual((cache.hits, cache.misses), (1, 1))
        cache.score([3], compute)
        cache.score([1, 2], compute)  # refreshes [1, 2]
        cache.score([4], compute)  # drops [3], the least recently used
        cache.score([3], compute)
        self.assertEqual(calls, [[1, 2], [3], [4], [3]])
        cache.clear()
        cache.score([1, 2], compute)
        self.assertEqual(len(calls), 5)
        disabled = ScoreCache(maxsize=0)
        disabled.score([1], compute)
        disabled.score([1], compute)
        self.assertEqual((disabled.hits, disabled.misses, len(calls)), (0, 0, 7))

    def test_cache_key_is_a_copy(self):
        cache = ScoreCache()
        sequence = [1, 2]
        cache.score(sequence, sum)
        sequence[:] = [5, 6]  # an in-place mutation of the genome's list
        self.assertEqual(cache.score(sequence, sum), 11)
        self.assertEqual(cache.misses, 2)

    def test_model_evaluator_uses_cache(self):
        orders = slab_orders()
        model = SlabCampaignModel(orders, free_rules(max_weight=1000))
        genome = G1DList.G1DList(5)
        genome.setInternalList([0, 2, 1, 3, 4])
        first = model.evaluator(genome)
        self.assertEqual(model.evaluator(genome), first)
        self.assertEqual(first, model.walk([0, 2, 1, 3, 4]))
        self.assertEqual((model.score_cache.hits, model.score_cache.misses), (1, 1))
        uncached = SlabCampaignModel(orders, free_rules(max_weight=1000), cache_size=0)
        self.assertEqual(uncached.evaluator(genome), first)
        self.assertEqual(uncached.score_cache.misses, 0)
        order_model = OrderCampaignModel(orders, free_rules(max_weight=1000))
        genome = G1DList.G1DList(3)
        genome.setInternalList([2, 0, 1])
        self.assertEqual(order_model.evaluator(genome), order_model.evaluator(genome))
        self.assertEqual(order_model.score_cache.hits, 1)

    def test_make_cached_evaluator(self):
        calls = []

        def evaluator(chromosome):
            calls.append(1)
            return len(chromosome.getInternalList())

        cached = make_cached_evaluator(evaluator, maxsize=4)
        genome = G1DList.G1DList(3)
        genome.setInternalList([0, 1, 2])
        self.assertEqual((cached(genome), cached(genome)), (3, 3))
        self.assertEqual((len(calls), cached.cache.hits), (1, 1))


class SteelCostFormulaTestCase(TestCase):
    def test_campaign_cost_components(self):
        rules = CampaignRules(roll_change_cost=200, coffin_violation_penalty=50, heat_waste_penalty=2)
        breakdown = CostBreakdown(transitions=100, campaigns=3, violations=4, heats=5, heat_waste=12.5,
                                  carbon_changes=1)
        self.assertEqual(cost_components(breakdown, rules), {
            "transitions": (100, 1, 100),
            "roll changes": (3, 200, 600),
            "coffin violations": (4, 50, 200),
            "heat waste (t)": (12.5, 2, 25.0),
            "carbon changes": (1, 400, 400),  # one full heat of waste: 200 t x 2
        })
        self.assertEqual(campaign_cost(breakdown, rules), 1325)
        self.assertEqual(describe_cost(breakdown, rules),
                         "transitions 100 + 3 roll changes x 200 + 4 coffin violations x 50 + 12.5 heat waste (t) x 2"
                         " + 1 carbon changes x 400 = 1325")

    def test_models_total_equals_formula(self):
        orders = heat_slabs()
        for model, sequence in ((SlabCampaignModel(orders, CampaignRules(max_weight=170)), [0, 5, 1, 6, 2, 3, 7, 4]),
                                (OrderCampaignModel(orders, CampaignRules(max_weight=300)), [2, 0, 1])):
            result = model.details(sequence)
            self.assertEqual(result.total, campaign_cost(result.breakdown, model.rules))
            self.assertEqual(result.total, model.walk(sequence))
            self.assertEqual(result.total, sum(cost for _, _, cost in result.components.values()))
            self.assertEqual(result.breakdown.campaigns, len(result.campaigns))
            self.assertEqual((result.breakdown.violations, result.breakdown.heats, result.breakdown.heat_waste,
                              result.breakdown.carbon_changes),
                             (result.violations, result.heats, result.heat_waste, result.carbon_changes))
            self.assertTrue(result.describe().endswith(f"= {result.total:g}"))
