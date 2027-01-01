"""Chapter 12: the lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    queens = importlib.import_module("pyevolve_ex12_1_n_queens")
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
