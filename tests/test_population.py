from unittest import TestCase

from pyevolve import Consts
from pyevolve.GPopulation import GPopulation
from pyevolve.representations.G1DList import G1DList


def reversed_fitness(population):
    """A scaling whose fitness order is the opposite of the raw score order."""
    for individual in population:
        individual.fitness = 100.0 - individual.score


class GPopulationSortTestCase(TestCase):
    SCORES = [3, 7, 1, 7, 5, 1]

    def _population(self, minimax, sort_type):
        population = GPopulation(G1DList(1))
        population.setMinimax(Consts.minimaxType[minimax])
        population.setSortType(Consts.sortType[sort_type])
        population.scaleMethod.set(reversed_fitness)
        individuals = []
        for index, score in enumerate(self.SCORES):
            individual = G1DList(1)
            individual.score = score
            individual.label = index
            individuals.append(individual)
        population.internalPop = individuals
        population.sorted = False
        population.sort()
        return population

    def test_raw_sort(self):
        # best first; individuals with equal scores keep their order (stable sort)
        self.assertEqual([i.label for i in self._population("maximize", "raw").internalPop], [1, 3, 4, 0, 2, 5])
        self.assertEqual([i.label for i in self._population("minimize", "raw").internalPop], [2, 5, 0, 4, 1, 3])

    def test_scaled_sort(self):
        population = self._population("maximize", "scaled")
        # by fitness (100 - score), and internalPopRaw by raw score
        self.assertEqual([i.label for i in population.internalPop], [2, 5, 0, 4, 1, 3])
        self.assertEqual([i.label for i in population.internalPopRaw], [1, 3, 4, 0, 2, 5])
        self.assertEqual(population.bestRaw().label, 1)
        self.assertEqual(population.bestFitness().label, 2)

    def test_sorted_population_is_not_sorted_again(self):
        population = self._population("maximize", "raw")
        population.internalPop.reverse()
        population.sort()  # already marked sorted: a no-op
        self.assertEqual([i.label for i in population.internalPop], [5, 2, 0, 4, 3, 1])

    def test_compare_functions_are_removed(self):
        from pyevolve import Util
        self.assertFalse(hasattr(Util, "cmp_individual_raw"))  # removed in 0.8: use GPopulation.key_raw_score
        self.assertFalse(hasattr(Util, "cmp_individual_scaled"))
