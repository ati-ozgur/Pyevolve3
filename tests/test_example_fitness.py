"""Chapter 5: the fitness lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from itertools import permutations
from pathlib import Path
from unittest.mock import patch

from pyevolve.selections.Selectors import SelectorTournament

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    queens = importlib.import_module("pyevolve_ex05_1_problem_to_score")
    wheel = importlib.import_module("pyevolve_ex05_2_why_scaling")
    solutions = importlib.import_module("pyevolve_ex05_solutions")

SOLUTION = [4, 6, 1, 3, 7, 0, 2, 5]


class ProblemToScoreTestCase(unittest.TestCase):
    def test_the_scores(self):
        same_row = [0] * 8
        one_attack = [0, 4, 6, 1, 3, 7, 0, 2]
        for board, left in ((same_row, 28), (list(range(8)), 28)):
            self.assertEqual(queens.attacks(board), left)
            self.assertEqual((queens.solved_or_not(board), queens.peaceful_pairs(board)), (0, 0))
            self.assertEqual(solutions.free_queens(board), 0)
        self.assertEqual(queens.attacks(SOLUTION), 0)
        self.assertEqual((queens.solved_or_not(SOLUTION), queens.peaceful_pairs(SOLUTION)), (1, 28))
        self.assertEqual(solutions.free_queens(SOLUTION), 8)
        self.assertEqual(queens.solved_or_not(one_attack), 0)
        self.assertEqual(queens.peaceful_pairs(one_attack), 28 - queens.attacks(one_attack))

    def test_the_boards_of_the_picture(self):
        for board, left, score in ((queens.ONE_ATTACK, 1, 27), (queens.TEN_ATTACKS, 10, 18)):
            self.assertEqual((queens.attacks(board), queens.peaceful_pairs(board)), (left, score))

    def test_there_are_92_solutions(self):
        self.assertEqual(sum(queens.solved_or_not(rows) for rows in permutations(range(8))), 92)

    def test_only_the_pairs_lead_to_a_solution(self):
        results = queens.compare(queens.SCORES, seeds=range(1, 6))
        left = {name: [queens.attacks(board) for board in boards] for name, (boards, _) in results.items()}
        self.assertEqual(left["solved or not"].count(0), 0)
        self.assertGreaterEqual(left["pairs"].count(0), 3)
        for _, history in results.values():
            self.assertEqual(len(history), queens.GENERATIONS)

    def test_a_permutation_rescues_the_bad_score(self):
        board, _ = queens.run(1, queens.solved_or_not, make_genome=solutions.permutation_genome,
                              set_mutation=lambda ga: ga.setMutationRate(0.5))
        self.assertEqual(queens.attacks(board), 0)
        self.assertEqual(sorted(board), list(range(8)))

    def test_random_boards(self):
        self.assertIn(solutions.best_random_board(seed=1), (0, 1, 2, 3))


class WhyScalingTestCase(unittest.TestCase):
    def assert_chances(self, scores, name, expected):
        for chance, value in zip(wheel.chances(scores, wheel.SCALINGS[name]), expected):
            self.assertAlmostEqual(chance, value, delta=0.06)

    def test_the_table_of_chances(self):
        close, far = [1001, 1002, 1003, 1004, 1005], [1, 2, 3, 4, 5]
        self.assert_chances(far, "no scaling", [33.3, 26.7, 20.0, 13.3, 6.7])
        self.assert_chances(close, "no scaling", [20.0] * 5)
        for name, expected in (("linear", [24.0, 22.0, 20.0, 18.0, 16.0]),
                               ("sigma truncation", [32.6, 26.3, 20.0, 13.7, 7.4]),
                               ("rank", [30.9, 21.9, 17.9, 15.5, 13.8])):
            with self.subTest(scaling=name):
                self.assert_chances(close, name, expected)
                self.assert_chances(far, name, expected)

    def test_only_scaling_makes_progress(self):
        ends = {name: wheel.run(1, scaling)[-1] for name, scaling in wheel.SCALINGS.items()}
        self.assertLess(ends["no scaling"], 30)
        self.assertGreater(ends["sigma truncation"], 45)
        self.assertGreater(ends["rank"], 45)

    def test_a_tournament_does_not_see_the_extra_points(self):
        curves = [wheel.run(1, None, extra=extra, selector=SelectorTournament) for extra in (0, 1000)]
        self.assertEqual(curves[0], curves[1])
