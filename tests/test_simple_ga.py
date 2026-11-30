from unittest import TestCase

from pyevolve import GSimpleGA
from pyevolve.representations import G1DList


class GSimpleGATestCase(TestCase):
    def setUp(self):
        self.genome = G1DList.G1DList(2)
        self.genome.evaluator.set(lambda _: 0)
        self.ga = GSimpleGA.GSimpleGA(self.genome)

    def test_works_fine(self):
        self.ga.evolve(freq_stats=1)
        self.assertTrue(self.ga.bestIndividual())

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
