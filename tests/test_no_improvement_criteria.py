from unittest import TestCase

from pyevolve import Consts, GSimpleGA
from pyevolve.representations.G1DList import G1DList


class NoImprovementCriteriaTestCase(TestCase):
    """Runs whose best score follows a script: every individual of generation i gets scores[i], then the last score."""

    def make_ga(self, scores, patience=None, minimax="maximize", generations=40):
        genome = G1DList(4)
        ga = GSimpleGA.GSimpleGA(genome)

        def scripted_score(_):
            # The children are evaluated before the engine counts their generation
            index = ga.getCurrentGeneration() + (1 if self.started else 0)
            return scores[min(index, len(scores) - 1)]

        def mark_started(_):
            self.started = True
            return False

        self.started = False
        ga.stepCallback.set(mark_started)
        genome.evaluator.set(scripted_score)
        ga.setPopulationSize(4)
        ga.setGenerations(generations)
        ga.setMinimax(Consts.minimaxType[minimax])
        ga.setElitism(False)
        ga.terminationCriteria.set(GSimpleGA.NoImprovementCriteria)
        if patience is not None:
            ga.setParams(noimprovement_generations=patience)
        return ga

    def stop_generation(self, *args, **kwargs):
        ga = self.make_ga(*args, **kwargs)
        ga.evolve(freq_stats=0)
        return ga.getCurrentGeneration()

    def test_stops_after_patience_generations_without_improvement(self):
        self.assertEqual(self.stop_generation([5], patience=3), 3)

    def test_an_improvement_restarts_the_count(self):
        self.assertEqual(self.stop_generation([5, 5, 6], patience=3), 5)

    def test_minimize(self):
        self.assertEqual(self.stop_generation([5, 4, 3], patience=3, minimax="minimize"), 5)
        self.assertEqual(self.stop_generation([5, 6, 7], patience=3, minimax="minimize"), 3)

    def test_a_recovery_to_the_old_best_is_no_improvement(self):
        self.assertEqual(self.stop_generation([9, 5, 6, 7, 8, 9], patience=4), 4)

    def test_default_patience(self):
        self.assertEqual(self.stop_generation([5], generations=500), Consts.CDefGANoImprovementGenerations)

    def test_the_number_of_generations_remains_the_limit(self):
        reference = self.make_ga([5], generations=6)
        reference.terminationCriteria.clear()
        reference.evolve(freq_stats=0)
        self.assertEqual(self.stop_generation([5], patience=30, generations=6), reference.getCurrentGeneration())

    def test_a_second_evolve_starts_a_new_count(self):
        ga = self.make_ga([5], patience=3)
        ga.evolve(freq_stats=0)
        first = ga.getCurrentGeneration()
        ga.evolve(freq_stats=0)
        self.assertEqual(ga.getCurrentGeneration(), first + 3)

    def test_invalid_patience(self):
        for patience in (0, -1, 2.5, True, "10"):
            with self.subTest(patience=patience):
                self.assertRaises(ValueError, self.make_ga([5], patience=patience).evolve, freq_stats=0)
