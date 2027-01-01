import random
from unittest import TestCase

from pyevolve import Consts, GSimpleGA
from pyevolve.representations import G1DList


class GSimpleGATestCase(TestCase):
    def setUp(self):
        self.genome = G1DList.G1DList(2)
        self.genome.evaluator.set(lambda _: 0)
        self.ga = GSimpleGA.GSimpleGA(self.genome)

    def test_works_fine(self):
        self.ga.evolve(freq_stats=1)
        self.assertTrue(self.ga.bestIndividual())

    def test_seed_zero_seeds_random(self):
        draws = []
        for _ in range(2):
            random.random()  # disturb the state, so only the seed can make the draws equal
            GSimpleGA.GSimpleGA(self.genome, seed=0)
            draws.append(random.random())
        self.assertEqual(draws[0], draws[1])

    def test_works_fine_with_elitism(self):
        self.ga.setElitismReplacement(2)
        self.ga.evolve(freq_stats=1)
        self.assertTrue(self.ga.bestIndividual())

    def test_get_different_results_for_different_evaluators(self):
        self.ga.evolve(freq_stats=1)
        result1 = self.ga.bestIndividual()
        self.genome.evaluator.set(lambda _: 100)
        self.ga = GSimpleGA.GSimpleGA(self.genome)
        self.ga.evolve(freq_stats=1)
        result2 = self.ga.bestIndividual()
        self.assertNotEqual(result1, result2)

    def test_fails_with_negative_evaluator(self):
        self.genome.evaluator.set(lambda _: -1)
        self.ga = GSimpleGA.GSimpleGA(self.genome)
        self.assertRaises(ValueError, self.ga.evolve, {'freq_stats': 1})

    def test_stem_call_replaces_internal_pop(self):
        self.ga.initialize()
        pop1 = self.ga.internalPop
        self.ga.step()
        pop2 = self.ga.internalPop
        self.assertFalse(pop1 is pop2)

    def test_exception_no_wrong_mutation_rate_size(self):
        self.assertRaises(BaseException, self.ga.setMutationRate, [2])
        # self.assertRaises(ValueError, self.ga.setMutationRate, [2])

    def test_repr(self):
        ga = self.ga
        ga_repr = ga.__repr__()
        for param in [
            ga.internalPop.popSize,
            ga.nGenerations,
            ga.currentGeneration,
            ga.pMutation,
            ga.pCrossover,
            ga.elitism,
            ga.nElitismReplacement,
            ga.dbAdapter,
        ]:
            self.assertIn(str(param), ga_repr)


class GSimpleGAOddPopulationTestCase(TestCase):
    """The last child of an odd-sized population is created by a one-child crossover."""

    def _ga(self, crossover_rate):
        genome = G1DList.G1DList(4)
        genome.evaluator.set(lambda chromosome: sum(chromosome) + 1)
        self.mutated = []
        genome.mutator.set(lambda genome, **args: self.mutated.append(genome) or 0)
        ga = GSimpleGA.GSimpleGA(genome)
        ga.setPopulationSize(5)
        ga.setCrossoverRate(crossover_rate)
        ga.setElitism(False)
        ga.initialize()
        ga.internalPop.evaluate()
        ga.internalPop.sort()
        self.mutated.clear()
        return ga

    def test_every_child_is_mutated(self):
        # with crossover always applied, the one-child crossover's child used to skip mutation
        for crossover_rate in (1.0, 0.0):
            with self.subTest(crossover_rate=crossover_rate):
                ga = self._ga(crossover_rate)
                ga.step()
                new_children = {id(individual) for individual in ga.getPopulation().internalPop}
                self.assertEqual(len(self.mutated), 5)
                self.assertEqual({id(individual) for individual in self.mutated}, new_children)

    def test_empty_crossover_slot(self):
        # the odd child used to call the empty crossover slot and raise
        ga = self._ga(1.0)
        for individual in ga.getPopulation():
            individual.crossover.clear()
        ga.step()
        self.assertEqual(len(ga.getPopulation()), 5)
        self.assertEqual(len(self.mutated), 5)


class GSimpleGAElitismRawSortTestCase(TestCase):
    """With the raw sort type, the elitism compares the old best with the best child and replaces the worst child."""

    def _step(self, old_best, children):
        genome = G1DList.G1DList(1)
        genome.evaluator.set(lambda chromosome: chromosome[0])
        values = iter(children)
        genome.mutator.set(lambda genome, **args: genome.genomeList.__setitem__(0, next(values)) or 0)
        ga = GSimpleGA.GSimpleGA(genome, seed=1)
        ga.setPopulationSize(len(children))
        ga.setCrossoverRate(0.0)
        ga.setMinimax(Consts.minimaxType["minimize"])
        ga.setSortType(Consts.sortType["raw"])
        ga.initialize()
        for individual in ga.getPopulation():
            individual.genomeList = [old_best + 10]
        ga.getPopulation()[0].genomeList = [old_best]
        ga.internalPop.evaluate()
        ga.internalPop.sort()
        ga.step()
        return [individual.score for individual in ga.getPopulation()]

    def test_no_elite_when_a_child_is_better(self):
        # the first child (7) used to be taken as the best one, so the old best (4) replaced the last child (5)
        self.assertEqual(self._step(4, [7, 3, 9, 5]), [3, 5, 7, 9])

    def test_elite_replaces_the_worst_child(self):
        # the old best (2) used to replace the last child (5) instead of the worst one (9)
        self.assertEqual(self._step(2, [7, 3, 9, 5]), [2, 3, 5, 7])


class GSimpleGADBAdapterTestCase(TestCase):
    def _dumped_generations(self, generations, frequency):
        import os
        import sqlite3
        import tempfile
        from pyevolve import DBAdapters

        genome = G1DList.G1DList(2)
        genome.evaluator.set(lambda _: 0)
        ga = GSimpleGA.GSimpleGA(genome)
        ga.setGenerations(generations)
        with tempfile.TemporaryDirectory() as tmp:
            dbname = os.path.join(tmp, "test.db")
            ga.setDBAdapter(DBAdapters.DBSQLite(dbname=dbname, identify="run", resetDB=True, frequency=frequency))
            ga.evolve()
            connection = sqlite3.connect(dbname)
            rows = connection.execute("select generation from statistics order by generation").fetchall()
            connection.close()
        return [generation for (generation,) in rows]

    def test_last_generation_is_dumped_once(self):
        self.assertEqual(self._dumped_generations(4, 1), [0, 1, 2, 3, 4])
        self.assertEqual(self._dumped_generations(6, 3), [0, 3, 6])
        self.assertEqual(self._dumped_generations(7, 3), [0, 3, 6, 7])


class GSimpleGAElitismReevaluationTestCase(TestCase):
    """setElitismReevaluation(True) costs one evaluation per elite and generation, and changes nothing else."""

    def _run(self, reevaluation=None):
        calls = []

        def evaluator(chromosome):
            calls.append(1)
            return sum(chromosome)

        genome = G1DList.G1DList(3)
        genome.evaluator.set(evaluator)
        ga = GSimpleGA.GSimpleGA(genome, seed=5, interactiveMode=False)
        ga.setPopulationSize(10)
        ga.setGenerations(7)
        ga.setElitismReplacement(3)
        if reevaluation is not None:
            ga.setElitismReevaluation(reevaluation)
        ga.evolve()
        return len(calls), [(individual.genomeList, individual.score) for individual in ga.getPopulation()]

    def test_default_does_not_reevaluate(self):
        self.assertFalse(GSimpleGA.GSimpleGA(G1DList.G1DList(2)).elitismReevaluation)
        self.assertEqual(self._run(), self._run(False))

    def test_counts_the_evaluations(self):
        with_calls, with_population = self._run(True)
        without_calls, without_population = self._run(False)
        # initial population 10, then per generation 10 children and 3 elites
        self.assertEqual(with_calls, 10 + 7 * (10 + 3))
        self.assertEqual(without_calls, 10 + 7 * 10)
        self.assertEqual(with_population, without_population)

    def test_flag_must_be_bool(self):
        with self.assertRaises(TypeError):
            GSimpleGA.GSimpleGA(G1DList.G1DList(2)).setElitismReevaluation(1)

    def test_repr(self):
        ga = GSimpleGA.GSimpleGA(G1DList.G1DList(2))
        self.assertIn("Elitism Reevaluation:\t False", repr(ga))
        ga.setElitismReevaluation(True)
        self.assertIn("Elitism Reevaluation:\t True", repr(ga))
