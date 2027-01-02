import math
import unittest
from unittest.mock import patch

from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.representations.G2DBinaryString import G2DBinaryString
from pyevolve.perturbations import MutatorBinary, MutatorG1DList
from pyevolve import Consts, GSimpleGA
from pyevolve.representations.G1DList import G1DList
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorReal


class G1DBinaryStringMutatorsTestCase(unittest.TestCase):
    def setUp(self):
        self.genome = G1DBinaryString(3)
        self.genome.append(1)
        self.genome.append(0)
        self.genome.append(0)

    @patch('pyevolve.Util.randomFlipCoin')
    def test_swap_mutator_small_pmut(self, coin_flip_mock):
        coin_flip_mock.return_value = 0
        expected_result = [1, 0, 0]
        MutatorBinary.G1DBinaryStringMutatorSwap(self.genome, pmut=0.1)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.perturbations.MutatorBinary.rand_randint')
    def test_swap_mutator_large_pmut(self, rand_mock):
        rand_mock.return_value = 0
        expected_result = [1, 0, 0]
        MutatorBinary.G1DBinaryStringMutatorSwap(self.genome, pmut=0.5)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.Util.randomFlipCoin')
    def test_flip_mutator_small_pmut(self, coin_flip_mock):
        coin_flip_mock.return_value = 1
        expected_result = [0, 1, 1]
        MutatorBinary.G1DBinaryStringMutatorFlip(self.genome, pmut=0.1)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.perturbations.MutatorBinary.rand_randint')
    def test_flip_mutator_large_pmut(self, rand_mock):
        rand_mock.return_value = 0
        expected_result = [1, 0, 0]
        MutatorBinary.G1DBinaryStringMutatorFlip(self.genome, pmut=0.5)
        self.assertEqual(self.genome.genomeList, expected_result)


class G2DBinaryStringMutatorsTestCase(unittest.TestCase):
    def setUp(self):
        self.genome = G2DBinaryString(2, 3)
        self.genome.genomeString = [[1, 0, 0], [0, 1, 0]]

    @patch('pyevolve.Util.randomFlipCoin')
    def test_flip_mutator_small_pmut(self, coin_flip_mock):
        coin_flip_mock.side_effect = [1, 0, 0, 0, 0, 1]
        self.assertEqual(MutatorBinary.G2DBinaryStringMutatorFlip(self.genome, pmut=0.1), 2)
        self.assertEqual(self.genome.genomeString, [[0, 0, 0], [0, 1, 1]])

    @patch('pyevolve.perturbations.MutatorBinary.rand_randint')
    def test_flip_mutator_large_pmut(self, rand_mock):
        rand_mock.side_effect = [2, 0, 1, 1]  # column 2 of row 0, then column 1 of row 1
        self.assertEqual(MutatorBinary.G2DBinaryStringMutatorFlip(self.genome, pmut=0.34), 2)
        self.assertEqual(self.genome.genomeString, [[1, 0, 1], [0, 0, 0]])


class G1DListMutatorsTestCase(unittest.TestCase):
    def setUp(self):
        self.genome = G1DList(3)
        self.genome.genomeList = [1, 2, 3]

    @patch('pyevolve.Util.randomFlipCoin')
    @patch('pyevolve.perturbations.MutatorG1DList.rand_randint')
    def test_range_mutator_small_pmut(self, rand_mock, coin_flip_mock):
        coin_flip_mock.return_value = 1
        rand_mock.side_effect = [0, 2, 4]
        expected_result = [0, 2, 4]
        MutatorG1DList.G1DListMutatorIntegerRange(self.genome, pmut=0.1)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.perturbations.MutatorG1DList.rand_randint')
    def test_range_mutator_large_pmut(self, rand_mock):
        rand_mock.return_value = 0
        expected_result = [0, 2, 3]
        MutatorG1DList.G1DListMutatorIntegerRange(self.genome, pmut=0.5)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.Util.randomFlipCoin')
    @patch('pyevolve.perturbations.MutatorG1DList.rand_uniform')
    def test_real_range_mutator_small_pmut(self, rand_mock, coin_flip_mock):
        coin_flip_mock.return_value = 1
        rand_mock.side_effect = [0, 2, 4]
        expected_result = [0, 2, 4]
        MutatorG1DList.G1DListMutatorRealRange(self.genome, pmut=0.1)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.perturbations.MutatorG1DList.rand_randint')
    @patch('pyevolve.perturbations.MutatorG1DList.rand_uniform')
    def test_real_range_mutator_large_pmut(self, rand_uniform_mock, rand_mock):
        rand_mock.return_value = 0
        rand_uniform_mock.return_value = Consts.CDefRangeMin
        expected_result = [0, 2, 3]
        MutatorG1DList.G1DListMutatorRealRange(self.genome, pmut=0.5)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.Util.randomFlipCoin')
    @patch('pyevolve.perturbations.MutatorG1DList.rand_gauss')
    def test_integer_gauss_grad_mutator_small_pmut(self, rand_mock, coin_flip_mock):
        coin_flip_mock.return_value = 1
        rand_mock.side_effect = [0, 2, 4]
        expected_result = [0, 4, 12]
        MutatorG1DList.G1DListMutatorIntegerGaussianGradient(self.genome, pmut=0.1)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.perturbations.MutatorG1DList.rand_randint')
    @patch('pyevolve.perturbations.MutatorG1DList.rand_gauss')
    def test_integer_gauss_grad_mutator_large_pmut(self, rand_gauss_mock, rand_mock):
        rand_mock.return_value = 0
        rand_gauss_mock.return_value = Consts.CDefRangeMin
        expected_result = [0, 2, 3]
        MutatorG1DList.G1DListMutatorIntegerGaussianGradient(self.genome, pmut=0.5)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.Util.randomFlipCoin', return_value=1)
    @patch('pyevolve.perturbations.MutatorG1DList.rand_gauss', side_effect=[0.6, -0.6, 0.4])
    def test_integer_gauss_mutator_rounds_the_step(self, _gauss_mock, _coin_flip_mock):
        self.genome.setParams(rangemin=-10)
        before = list(self.genome.genomeList)
        MutatorG1DList.G1DListMutatorIntegerGaussian(self.genome, pmut=0.1)
        self.assertEqual([new - old for new, old in zip(self.genome.genomeList, before)], [1, -1, 0])

    @patch('pyevolve.Util.randomFlipCoin')
    @patch('pyevolve.perturbations.MutatorG1DList.rand_gauss')
    def test_integer_gauss_mutator_small_pmut(self, rand_mock, coin_flip_mock):
        coin_flip_mock.return_value = 1
        rand_mock.side_effect = [0, 2, 4]
        expected_result = [1, 4, 7]
        MutatorG1DList.G1DListMutatorIntegerGaussian(self.genome, pmut=0.1)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.perturbations.MutatorG1DList.rand_randint')
    @patch('pyevolve.perturbations.MutatorG1DList.rand_gauss')
    def test_integer_gauss_mutator_large_pmut(self, rand_gauss_mock, rand_mock):
        rand_mock.return_value = 0
        rand_gauss_mock.return_value = Consts.CDefRangeMin
        expected_result = [1, 2, 3]
        MutatorG1DList.G1DListMutatorRealGaussian(self.genome, pmut=0.5)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.Util.randomFlipCoin')
    @patch('pyevolve.perturbations.MutatorG1DList.rand_gauss')
    def test_real_gauss_mutator_small_pmut(self, rand_mock, coin_flip_mock):
        coin_flip_mock.return_value = 1
        rand_mock.side_effect = [0, 2, 4]
        expected_result = [1, 4, 7]
        MutatorG1DList.G1DListMutatorRealGaussian(self.genome, pmut=0.1)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.perturbations.MutatorG1DList.rand_randint')
    @patch('pyevolve.perturbations.MutatorG1DList.rand_gauss')
    def test_real_gauss_mutator_large_pmut(self, rand_gauss_mock, rand_mock):
        rand_mock.return_value = 0
        rand_gauss_mock.return_value = Consts.CDefRangeMin
        expected_result = [1, 2, 3]
        MutatorG1DList.G1DListMutatorRealGaussian(self.genome, pmut=0.5)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.Util.randomFlipCoin')
    @patch('pyevolve.perturbations.MutatorG1DList.rand_gauss')
    def test_real_gauss_grad_mutator_small_pmut(self, rand_mock, coin_flip_mock):
        coin_flip_mock.return_value = 1
        rand_mock.side_effect = [0, 2, 4]
        expected_result = [0, 4, 12]
        MutatorG1DList.G1DListMutatorRealGaussianGradient(self.genome, pmut=0.1)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.perturbations.MutatorG1DList.rand_randint')
    @patch('pyevolve.perturbations.MutatorG1DList.rand_gauss')
    def test_real_gauss_grad_mutator_large_pmut(self, rand_gauss_mock, rand_mock):
        rand_mock.return_value = 0
        rand_gauss_mock.return_value = Consts.CDefRangeMin
        expected_result = [0, 2, 3]
        MutatorG1DList.G1DListMutatorRealGaussianGradient(self.genome, pmut=0.5)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.Util.randomFlipCoin')
    def test_binary_mutator_small_pmut(self, coin_flip_mock):
        coin_flip_mock.return_value = 1
        expected_result = [0, 2, 3]
        MutatorG1DList.G1DListMutatorIntegerBinary(self.genome, pmut=0.1)
        self.assertEqual(self.genome.genomeList, expected_result)

    @patch('pyevolve.perturbations.MutatorG1DList.rand_randint')
    def test_binary_mutator_large_pmut(self, rand_mock):
        rand_mock.return_value = 0
        expected_result = [1, 2, 3]
        MutatorG1DList.G1DListMutatorIntegerBinary(self.genome, pmut=0.5)
        self.assertEqual(self.genome.genomeList, expected_result)


class G1DListMutatorRealGaussianSpreadTestCase(unittest.TestCase):
    """The step of the spread mutator follows the mean distance of the parent population to its best individual."""

    def _ga(self, points, minimax="minimize", sort_type="scaled"):
        genome = G1DList(2)
        genome.setParams(rangemin=-100.0, rangemax=100.0)
        genome.initializator.set(G1DListInitializatorReal)
        genome.evaluator.set(lambda chromosome: math.hypot(chromosome[0], chromosome[1]))
        ga = GSimpleGA.GSimpleGA(genome, seed=1)
        ga.setPopulationSize(len(points))
        ga.setMinimax(Consts.minimaxType[minimax])
        ga.setSortType(Consts.sortType[sort_type])
        ga.initialize()
        for individual, point in zip(ga.getPopulation(), points):
            individual.genomeList = list(point)
        ga.internalPop.evaluate()
        ga.internalPop.sort()
        return ga

    def _sigmas(self, ga, genome=None, **params):
        genome = genome or ga.getPopulation()[0].clone()
        genome.setParams(**params)
        sigmas = []
        with patch('pyevolve.perturbations.MutatorG1DList.rand_gauss',
                   side_effect=lambda mu, sigma: sigmas.append((mu, sigma)) or 0.0):
            changed = MutatorG1DList.G1DListMutatorRealGaussianSpread(genome, pmut=1.0, ga_engine=ga)
        return changed, sigmas

    def setUp(self):
        # distances to the best (0, 0): 0, 5, 10, so the spread is 5
        self.ga = self._ga([(0.0, 0.0), (3.0, 4.0), (6.0, 8.0)])

    def test_step_is_the_spread(self):
        changed, sigmas = self._sigmas(self.ga)
        self.assertEqual(changed, 2)
        self.assertEqual(sigmas, [(0.0, 5.0), (0.0, 5.0)])

    def test_best_raw_when_maximizing(self):
        # the best is now (6, 8): distances 10, 5, 0
        ga = self._ga([(0.0, 0.0), (3.0, 4.0), (6.0, 8.0)], minimax="maximize")
        self.assertEqual(self._sigmas(ga)[1][0], (0.0, 5.0))
        ga = self._ga([(0.0, 0.0), (6.0, 8.0), (6.0, 8.0)], minimax="maximize", sort_type="raw")
        self.assertAlmostEqual(self._sigmas(ga)[1][0][1], 10.0 / 3.0)

    def test_factor_and_limits(self):
        self.assertEqual(self._sigmas(self.ga, gauss_sigma_factor=2.0)[1][0][1], 10.0)
        self.assertEqual(self._sigmas(self.ga, gauss_sigma_factor=0.001, gauss_sigma_min=0.5)[1][0][1], 0.5)
        self.assertEqual(self._sigmas(self.ga, gauss_sigma_factor=10.0, gauss_sigma_max=7.0)[1][0][1], 7.0)

    def test_default_limits(self):
        ga = self._ga([(1.0, 1.0)] * 3)
        self.assertEqual(self._sigmas(ga)[1][0][1], Consts.CDefG1DListMutRealSpreadSigmaMin)

    def test_all_genes_change_and_are_clipped_to_the_range(self):
        genome = self.ga.getPopulation()[0].clone()
        genome.genomeList = [50.0, -50.0]
        with patch('pyevolve.perturbations.MutatorG1DList.rand_gauss', side_effect=[1000.0, -1000.0]) as gauss:
            changed = MutatorG1DList.G1DListMutatorRealGaussianSpread(genome, pmut=1.0, ga_engine=self.ga)
        self.assertEqual(gauss.call_count, 2)
        self.assertEqual(changed, 2)
        self.assertEqual(genome.genomeList, [100.0, -100.0])

    def test_pmut_is_per_genome(self):
        genome = self.ga.getPopulation()[1].clone()
        for pmut in (0.0, -1.0):
            with self.subTest(pmut=pmut):
                with patch('pyevolve.perturbations.MutatorG1DList.rand_gauss') as gauss:
                    self.assertEqual(MutatorG1DList.G1DListMutatorRealGaussianSpread(genome, pmut=pmut), 0)
                gauss.assert_not_called()
        with patch('pyevolve.Util.rand_random', return_value=0.5) as coin, \
                patch('pyevolve.perturbations.MutatorG1DList.rand_gauss', return_value=0.0) as gauss:
            self.assertEqual(MutatorG1DList.G1DListMutatorRealGaussianSpread(genome, pmut=0.4, ga_engine=self.ga), 0)
            self.assertEqual(MutatorG1DList.G1DListMutatorRealGaussianSpread(genome, pmut=0.6, ga_engine=self.ga), 2)
        self.assertEqual(coin.call_count, 2)
        self.assertEqual(gauss.call_count, 2)
        self.assertEqual(genome.genomeList, [3.0, 4.0])

    def test_spread_once_per_generation(self):
        population = self.ga.getPopulation()
        with patch.object(population, 'bestRaw', wraps=population.bestRaw) as best:
            for _ in range(10):
                self._sigmas(self.ga)
            self.assertEqual(best.call_count, 1)
            # the next generation measures again
            self.ga.currentGeneration += 1
            for individual in population:
                individual.genomeList = [2 * gene for gene in individual.genomeList]
            self.assertEqual(self._sigmas(self.ga)[1][0][1], 10.0)
            self.assertEqual(best.call_count, 2)

    def test_new_run_measures_again(self):
        # evolve() starts again at generation 0 with new individuals in the same population object
        self._sigmas(self.ga)
        self.ga.currentGeneration = 0
        self.ga.initialize()
        for individual, point in zip(self.ga.getPopulation(), [(0.0, 0.0), (0.0, 1.0), (0.0, 2.0)]):
            individual.genomeList = list(point)
        self.ga.internalPop.evaluate()
        self.ga.internalPop.sort()
        self.assertEqual(self._sigmas(self.ga)[1][0][1], 1.0)

    def test_once_per_generation_in_a_run(self):
        computed = []
        spread = MutatorG1DList._population_spread
        genome = G1DList(2)
        genome.setParams(rangemin=0.0, rangemax=10.0)
        genome.initializator.set(G1DListInitializatorReal)
        genome.evaluator.set(lambda chromosome: chromosome[0] + chromosome[1])
        genome.mutator.set(MutatorG1DList.G1DListMutatorRealGaussianSpread)
        ga = GSimpleGA.GSimpleGA(genome, seed=2, interactiveMode=False)
        ga.setPopulationSize(20)
        ga.setGenerations(4)
        ga.setMutationRate(1.0)
        ga.setCrossoverRate(0.0)

        def counting_spread(ga_engine):
            computed.append(MutatorG1DList._spread_cache.get(ga_engine.getPopulation()))
            return spread(ga_engine)

        with patch('pyevolve.perturbations.MutatorG1DList._population_spread', side_effect=counting_spread):
            ga.evolve()
        self.assertEqual(len(computed), 4 * 20)
        # a new parent population every generation, measured by its first mutated child only
        self.assertEqual(sum(cached is None for cached in computed), 4)

    def test_needs_the_engine(self):
        genome = self.ga.getPopulation()[0].clone()
        with self.assertRaisesRegex(ValueError, "ga_engine"):
            MutatorG1DList.G1DListMutatorRealGaussianSpread(genome, pmut=1.0)
