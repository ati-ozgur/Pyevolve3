"""The default mutator of G1DList only swaps genes: the engine warns if the genome is not a permutation"""
import random
import warnings
from unittest import TestCase

from pyevolve.GSimpleGA import GSimpleGA
from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorIntegerRange, G1DListMutatorSwap
from pyevolve.perturbations.permutation import G1DListCrossoverOX
from pyevolve.representations.G1DList import G1DList


def own_permutation(genome, **args):
    genome.genomeList = random.sample(range(8), 8)


class DefaultMutatorWarningTestCase(TestCase):
    def warnings_of(self, prepare=lambda genome, ga: None):
        genome = G1DList(8)
        genome.evaluator.set(sum)
        ga = GSimpleGA(genome, seed=1)
        ga.setPopulationSize(10)
        ga.setGenerations(2)
        prepare(genome, ga)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            ga.evolve()
        return [warning for warning in caught if "G1DListMutatorSwap" in str(warning.message)]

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
