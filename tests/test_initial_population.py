"""The individuals given with ``GPopulation.setInitialPopulation`` are in the initial population of the GA."""
import random
from unittest import TestCase

from pyevolve.GSimpleGA import GSimpleGA
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorReal
from pyevolve.representations.G1DList import G1DList


class InitialPopulationTestCase(TestCase):
    def setUp(self):
        random.seed(1)
        self.genome = G1DList(3)
        self.genome.setParams(rangemin=0, rangemax=1)
        self.genome.initializator.set(G1DListInitializatorReal)
        self.genome.evaluator.set(lambda chromosome: sum(chromosome))
        self.ga = GSimpleGA(self.genome, seed=1)
        self.ga.setPopulationSize(6)

    def individuals(self, *values):
        result = []
        for value in values:
            individual = self.genome.clone()
            individual.setInternalList([value] * 3)
            result.append(individual)
        return result

    def genes(self):
        return [individual.getInternalList() for individual in self.ga.getPopulation()]

    def assertRandom(self, genes):
        self.assertTrue(all(0 <= gene <= 1 for individual in genes for gene in individual))
        self.assertEqual(len({tuple(individual) for individual in genes}), len(genes))

    def test_given_individuals_stay_and_the_rest_is_random(self):
        self.ga.getPopulation().setInitialPopulation(self.individuals(7, 8))
        self.ga.initialize()
        self.assertEqual(self.genes()[:2], [[7] * 3, [8] * 3])
        self.assertEqual(len(self.genes()), 6)
        self.assertRandom(self.genes()[2:])

    def test_without_full_diversity(self):
        self.genome.setParams(full_diversity=False)
        self.ga = GSimpleGA(self.genome, seed=1)
        self.ga.setPopulationSize(6)
        self.ga.getPopulation().setInitialPopulation(self.individuals(7))
        self.ga.initialize()
        self.assertEqual(self.genes()[0], [7] * 3)
        self.assertRandom(self.genes()[1:])

    def test_equal_individuals_and_a_full_population(self):
        self.ga.getPopulation().setInitialPopulation(self.individuals(7, 7, 7, 7, 7, 7))
        self.ga.initialize()
        self.assertEqual(self.genes(), [[7] * 3] * 6)

    def test_initialize_twice_keeps_them(self):
        self.ga.getPopulation().setInitialPopulation(self.individuals(7))
        self.ga.initialize()
        self.ga.initialize()  # evolve() calls it again
        self.assertEqual(self.genes()[0], [7] * 3)
        self.assertEqual(len(self.genes()), 6)

    def test_the_list_of_the_caller_is_not_changed(self):
        given = self.individuals(7, 9, 8, 6, 5, 4)
        before = list(given)
        self.ga.getPopulation().setInitialPopulation(given)
        self.ga.setGenerations(2)
        self.ga.evolve()
        self.assertEqual([id(individual) for individual in given], [id(individual) for individual in before])
        self.assertEqual([individual[0] for individual in given], [7, 9, 8, 6, 5, 4])

    def test_the_run_starts_from_them(self):
        self.ga.getPopulation().setInitialPopulation(self.individuals(7))
        best = []
        self.ga.stepCallback.set(lambda engine: best.append(engine.bestIndividual().getRawScore()))
        self.ga.setGenerations(2)
        self.ga.evolve()
        self.assertEqual(best[0], 21)

    def test_without_given_individuals_all_are_random(self):
        self.ga.initialize()
        self.assertEqual(len(self.genes()), 6)
        self.assertRandom(self.genes())
