"""The default mutator of G1DList and G2DList only swaps genes: the engine warns if the genome is not a permutation"""
import random
import warnings
from unittest import TestCase

from pyevolve.GSimpleGA import GSimpleGA
from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorIntegerRange, G1DListMutatorSwap
from pyevolve.perturbations.permutation import G1DListCrossoverOX
from pyevolve.perturbations.MutatorG2DList import G2DListMutatorIntegerRange, G2DListMutatorSwap
from pyevolve.representations.G1DList import G1DList
from pyevolve.representations.G2DList import G2DList


def own_permutation(genome, **args):
    genome.genomeList = random.sample(range(8), 8)


class DefaultMutatorWarningTestCase(TestCase):
    def warnings_of(self, prepare=lambda genome, ga: None, genome=None):
        genome = genome or G1DList(8)
        genome.evaluator.set(lambda individual: sum(map(sum, individual)) if isinstance(individual, G2DList)
                             else sum(individual))
        ga = GSimpleGA(genome, seed=1)
        ga.setPopulationSize(10)
        ga.setGenerations(2)
        prepare(genome, ga)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            ga.evolve()
        return [warning for warning in caught if "DListMutatorSwap" in str(warning.message)]

    def test_a_list_of_numbers_with_the_default_mutator_warns_once(self):
        caught = self.warnings_of()
        self.assertEqual(len(caught), 1)
        self.assertEqual(caught[0].filename, __file__)  # the line of the user's program, not of the library

    def test_a_chosen_mutator_does_not_warn(self):
        for mutator in (G1DListMutatorIntegerRange, G1DListMutatorSwap):
            with self.subTest(mutator=mutator.__name__):
                self.assertEqual(self.warnings_of(lambda genome, ga, chosen=mutator: genome.mutator.set(chosen)), [])

    def test_an_added_mutator_does_not_warn(self):
        def add(genome, ga):
            genome.mutator += G1DListMutatorIntegerRange
        self.assertEqual(self.warnings_of(add), [])

    def test_permutations_do_not_warn(self):
        for initializator in (G1DListTSPInitializatorRandom, own_permutation):
            def prepare(genome, ga, chosen=initializator):
                genome.initializator.set(chosen)
                genome.crossover.set(G1DListCrossoverOX)
            with self.subTest(initializator=initializator.__name__):
                self.assertEqual(self.warnings_of(prepare), [])

    def test_no_mutation_does_not_warn(self):
        self.assertEqual(self.warnings_of(lambda genome, ga: ga.setMutationRate(0.0)), [])
        self.assertEqual(self.warnings_of(lambda genome, ga: ga.setGenomeMutationCount(0)), [])

    def test_a_table_of_numbers_warns_too(self):
        caught = self.warnings_of(genome=G2DList(3, 4))
        self.assertEqual(len(caught), 1)
        self.assertIn("This G2DList uses its default mutator, G2DListMutatorSwap", str(caught[0].message))

    def test_a_table_with_a_chosen_mutator_or_with_a_permutation_does_not_warn(self):
        def permutation(genome, **args):
            genes = random.sample(range(12), 12)
            genome.genomeList = [genes[:4], genes[4:8], genes[8:]]
        for mutator in (G2DListMutatorIntegerRange, G2DListMutatorSwap):
            self.assertEqual(self.warnings_of(lambda genome, ga, chosen=mutator: genome.mutator.set(chosen),
                                              G2DList(3, 4)), [])

        def prepare(genome, ga):
            genome.initializator.set(permutation)
            genome.crossover.clear()
        self.assertEqual(self.warnings_of(prepare, G2DList(3, 4)), [])
