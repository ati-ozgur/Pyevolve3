"""Chapter 3: the two OneMax programs and the solutions, in short seeded runs."""
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    by_hand = importlib.import_module("pyevolve_ex03_4_onemax_by_hand")
    with_pyevolve = importlib.import_module("pyevolve_ex03_5_onemax_pyevolve")
    solutions = importlib.import_module("pyevolve_ex03_solutions")


class OneMaxTestCase(unittest.TestCase):
    def test_both_programs_find_all_ones(self):
        for module in (by_hand, with_pyevolve):
            for seed in (1, 2, 3):
                with self.subTest(module=module.__name__, seed=seed):
                    generations, best = module.run(seed)
                    self.assertEqual(sum(best), by_hand.BITS)
                    self.assertLess(generations, by_hand.MAX_GENERATIONS)

    def test_a_generation_keeps_the_size_and_never_loses_the_best(self):
        by_hand.random.seed(1)
        population = [[by_hand.random.randint(0, 1) for _ in range(by_hand.BITS)]
                      for _ in range(by_hand.POPULATION_SIZE)]
        for _ in range(20):
            best = max(map(sum, population))
            population = by_hand.next_generation(population)
            self.assertEqual(len(population), by_hand.POPULATION_SIZE)
            self.assertTrue(all(len(bits) == by_hand.BITS for bits in population))
            self.assertGreaterEqual(max(map(sum, population)), best)

    def test_crossover_keeps_the_genes_of_both_parents(self):
        mom, dad = [0] * by_hand.BITS, [1] * by_hand.BITS
        for seed in range(10):
            by_hand.random.seed(seed)
            sister, brother = by_hand.crossover(mom, dad)
            self.assertTrue(all(a + b == 1 for a, b in zip(sister, brother)))


class SolutionsTestCase(unittest.TestCase):
    def test_without_mutation_the_simple_ga_gets_stuck(self):
        ga = solutions.no_mutation(seed=1)
        ga.evolve(freq_stats=0)
        self.assertLess(ga.bestIndividual().score, solutions.GENES)

    def test_the_callback_stops_at_the_optimum(self):
        ga = solutions.stop_from_callback(seed=1)
        ga.evolve(freq_stats=0)
        self.assertEqual(ga.bestIndividual().score, solutions.GENES)
        self.assertLess(ga.getCurrentGeneration(), ga.getGenerations())

    def test_the_settings_are_put_back(self):
        with patch("builtins.print"), patch.object(solutions, "SEEDS", [1]):
            solutions.report_onemax("test", TOURNAMENT_SIZE=5)
        self.assertEqual(by_hand.TOURNAMENT_SIZE, 2)
