"""Chapter 12: the lessons and their solutions, in short seeded runs."""
import importlib
import random
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    queens = importlib.import_module("pyevolve_ex12_1_n_queens")
    warehouse = importlib.import_module("pyevolve_ex12_2_thief_in_the_warehouse")
    roster = importlib.import_module("pyevolve_ex12_3_staff_rostering")
    year = importlib.import_module("pyevolve_ex12_5_a_year_of_rosters")
    objectives = importlib.import_module("pyevolve_ex12_6_several_objectives")
    solutions = importlib.import_module("pyevolve_ex12_solutions")


class NQueensTestCase(unittest.TestCase):
    def test_attacks(self):
        self.assertEqual(queens.attacks([(0, 1), (1, 3), (2, 0), (3, 2)]), 0)
        self.assertEqual(queens.attacks([(0, 0), (1, 1), (2, 2)]), 3)
        self.assertEqual(queens.attacks([(0, 0), (0, 5), (3, 5)]), 2)
        self.assertGreater(queens.attacks([(0, 0), (0, 0)]), 100)

    def test_the_genomes(self):
        self.assertEqual(queens.squares([0, 17, 255]), [(0, 0), (1, 1), (15, 15)])
        self.assertEqual(queens.rows([5, 3]), [(0, 5), (1, 3)])

    def test_a_better_genome_starts_better(self):
        first = [queens.run(1, name)[0] for name in queens.GENOMES]
        self.assertEqual(first, sorted(first, reverse=True))
        name = "permutation of the rows"
        self.assertEqual(solutions.attacks_left(1, name, solutions.G1DListCrossoverCycle, 0.9, 8), 0)


class ThiefInTheWarehouseTestCase(unittest.TestCase):
    def test_the_ways_on_a_small_warehouse(self):
        goods = [(5, 6), (4, 9), (3, 3), (2, 5)]
        with patch.multiple(warehouse, GOODS=goods, ITEMS=4, TOTAL=14, LIMIT=7, PENALTY=5):
            self.assertEqual(warehouse.optimum(), 14)
            self.assertEqual(warehouse.greedy(), 14)
            self.assertEqual([warehouse.zero([1, 1, 0, 0]), warehouse.zero([0, 1, 1, 0])], [0, 12])
            self.assertEqual(warehouse.penalty([1, 1, 0, 0]), 15 - 5 * 2 + 5 * 7)
            self.assertEqual(warehouse.decode([1, 1, 0, 1]), [1, 0, 0, 1])
            load = [1, 1, 1, 1]
            self.assertEqual(warehouse.repair(load), 14)
            self.assertEqual(load, [0, 1, 0, 1])

    def test_the_greedy_load_is_good_and_the_optimum_better(self):
        self.assertEqual((warehouse.greedy(), warehouse.optimum()), (1647, 1660))

    def test_score_0_has_no_direction(self):
        with patch.object(warehouse, "SEEDS", (1,)):
            results = warehouse.compare(workers=1)
        ends = {way: values[-1] for way, values in results.items()}
        self.assertEqual(ends["score 0"], 0)
        self.assertGreater(ends["penalty"], 1500)
        self.assertGreater(ends["decoder"], ends["penalty"])
        self.assertEqual(ends["repair"], 1660)


# The greedy roster of the original project with the seed 42, day by day
GREEDY_42 = [
    9, 37, 30, 19, 29, 26, 28, 5, 3, 8, 17, 13, 11, 2, 10, 6, 32, 0,
    36, 12, 24, 14, 23, 20, 15, 21, 7, 31, 38, 33, 18, 1, 35, 27, 4, 22,
    25, 34, 10, 39, 16, 33, 11, 0, 35, 31, 38, 32, 22, 21, 3, 29, 1, 4,
    9, 12, 24, 26, 18, 19, 15, 16, 17, 39, 27, 7, 25, 37, 23, 6, 20, 34,
    36, 5, 30, 14, 8, 13, 28, 2, 7, 27, 24, 21, 4, 1, 23, 6, 17, 15,
    36, 12, 3, 8, 37, 9, 28, 16, 30, 31, 11, 10, 18, 2, 35, 29, 38, 20,
    22, 32, 33, 39, 0, 5, 25, 34, 17, 19, 26, 14, 20, 12, 3, 13, 5, 8,
    22, 1, 35, 14, 18, 36, 4, 16, 30, 27, 38, 28, 15, 0, 7, 19, 29, 10,
    9, 34, 24, 39, 33, 25, 11, 37, 23, 13, 2, 32, 20, 21, 17, 31, 6, 26,
    25, 2, 10, 27, 7, 8, 22, 5, 30, 14, 39, 31, 9, 16, 35, 29, 37, 34,
]


class StaffRosteringTestCase(unittest.TestCase):
    def small(self, genes):
        """The cost of a small roster that the original project scored: 6 people, 2 buildings, 1 gate, 4 days"""
        people = [("person", building, 1) for building in (0, 0, 0, 1, 1, 1)]
        with patch.multiple(roster, STAFF=people, BUILDINGS=2, POSTS=3, WEEKEND=[False, True, True, False]):
            return roster.cost(roster.days_of_list(genes))

    def test_the_cost_of_the_original_project(self):
        self.assertAlmostEqual(self.small([0, 3, 1, 2, 4, 5, 0, 3, 1, 2, 4, 0]), 4.886751, 6)
        self.assertEqual(self.small([0, 3, 1, 2, 4, 5, 0, 3, 1, 2, 4, 5]), 0)
        self.assertAlmostEqual(self.small([0, 3, 1, 3, 4, 4, 0, 3, 1, 2, 4, 0]), 2019.938469, 6)

    def test_the_greedy_roster_of_the_original_project(self):
        self.assertEqual(roster.greedy(42), GREEDY_42)
        self.assertAlmostEqual(roster.cost(roster.days_of_list(GREEDY_42)), roster.OPTIMUM, 6)

    def test_both_genomes_have_the_same_cost(self):
        random.seed(1)
        genes = roster.random_roster()
        table = [[0] * roster.DAYS for _ in roster.STAFF]
        for place, person in enumerate(genes):
            table[person][place // roster.POSTS] = place % roster.POSTS + 1
        self.assertAlmostEqual(roster.cost(roster.days_of_table(table)), roster.cost(roster.days_of_list(genes)))
        giver = next(person for person in roster.PEOPLE if table[person][0])
        table[giver][0] = 0
        self.assertEqual(roster.measure(roster.days_of_table(table))[0], 1)

    def test_the_moves_keep_the_hard_rules(self):
        random.seed(1)
        genes = roster.random_roster()
        for move in (roster.replace, roster.balance) * 200:
            move(genes)
            self.assertEqual(roster.measure(roster.days_of_list(genes))[0], 0)

    def test_the_methods(self):
        self.assertLess(roster.run(1, "list, replace and balance")[-1], roster.OPTIMUM + 0.00001)
        self.assertGreater(roster.run(1, "table, cut between days")[-1], 20)
        self.assertLess(solutions.run_table(1), 10)
        self.assertGreater(solutions.run_with_rest(1, "greedy"), 15)


class YearOfRostersTestCase(unittest.TestCase):
    def small(self, genes):
        """The cost of a small roster that the original project scored: 6 people, 2 buildings, 1 gate, 4 days"""
        people = [("person", building, years)
                  for building, years in ((0, 20), (0, 5), (0, 12), (1, 8), (1, 15), (1, 3))]
        with patch.multiple(year, STAFF=people, BUILDING=[building for _, building, _ in people], DAYS=4, BUILDINGS=2,
                            POSTS=3, SENIOR={0, 2, 4}, RANK={0: 0, 4: 1, 2: 2}, WEEKEND={1, 2}, PUBLIC={0},
                            RELIGIOUS={3}, ABSENT_ON=[set(), set(), {5}, set()]):
            return year.cost(genes)

    def test_the_cost_of_the_original_project(self):
        self.assertAlmostEqual(self.small([0, 3, 1, 2, 4, 5, 0, 3, 1, 2, 4, 5]), 19.571068, 6)
        self.assertAlmostEqual(self.small([0, 3, 1, 2, 4, 0, 1, 3, 5, 2, 4, 0]), 3020.386751, 6)

    def test_the_rosters_of_the_original_project(self):
        self.assertAlmostEqual(year.random_cost(42), 124.999278, 6)
        self.assertAlmostEqual(year.greedy_cost(42), 26.147463, 6)

    def test_the_operators_keep_the_hard_rules(self):
        random.seed(1)
        genes = year.random_roster()
        for move in (year.replace, year.swap, year.balance) * 30:
            move(genes)
            self.assertEqual(year.measure(genes)[0], 0)
        mom, dad = (year.G1DList(year.DAYS * year.POSTS) for _ in range(2))
        for _ in range(10):
            mom.genomeList, dad.genomeList = year.random_roster(), year.random_roster()
            for child in year.swap_days(None, mom=mom, dad=dad, count=2):
                self.assertEqual(year.measure(child.genomeList)[0], 0)
        self.assertIsNone(year.swap_days(None, mom=mom, dad=dad, count=1)[1])

    def test_short_runs(self):
        greedy = year.greedy_cost(1)
        self.assertLess(year.hill_climbing(1, 400), greedy)
        self.assertLess(year.ga(1, 400), 30)

    def test_the_parts_of_the_cost(self):
        random.seed(2)
        genes = year.greedy_roster()
        self.assertAlmostEqual(sum(solutions.parts_of_the_cost(genes).values()), year.cost(genes))


class SeveralObjectivesTestCase(unittest.TestCase):
    def test_the_pareto_front(self):
        self.assertEqual(objectives.pareto_front({(1, 5), (2, 5), (2, 9), (3, 7), (0, 1)}), [(0, 1), (1, 5), (2, 9)])
        front = objectives.pareto_front(objectives.all_points())
        self.assertEqual((len(front), front[0], front[-1]), (13, (0, 450), (21, 5050)))

    def test_the_share_moves_the_bag(self):
        self.assertEqual([objectives.totals(objectives.best_bag(share))[1:] for share in (0, 0.55, 0.95)],
                         [(5050, 21), (4400, 10), (450, 0)])

    def test_no_share_finds_a_bag_below_the_line(self):
        front = objectives.pareto_front(objectives.all_points())
        found = solutions.best_of_all_shares(front, steps=100)
        self.assertFalse(found & {(8, 3850), (9, 4000), (18, 4900)})
        self.assertEqual(solutions.best_with_score(solutions.quiet_bag(9)), (9, 4000))
