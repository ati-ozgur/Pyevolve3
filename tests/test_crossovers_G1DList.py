import random
import unittest
from unittest.mock import patch

from pyevolve.representations.G1DList import G1DList

from pyevolve.perturbations.CrossoverG1DList import (
    G1DListCrossoverRealArithmetic,
    G1DListCrossoverRealSBX,
    G1DListCrossoverSinglePoint,
    G1DListCrossoverTwoPoint,
    G1DListCrossoverUniform,
)

from .test_crossovers import CrossoverTestCase


class G1DListCrossoversTestCase(CrossoverTestCase):
    def setUp(self):
        self.mom = G1DList(3)
        self.mom.genomeList = [1, 2, 3]
        self.dad = G1DList(3)
        self.dad.genomeList = [4, 5, 6]

    @patch('pyevolve.perturbations.CrossoverG1DList.rand_randint')
    def test_single_point(self, rand_mock):
        rand_mock.return_value = 1
        self.assertCrossoverResultsEqual(
            G1DListCrossoverSinglePoint,
            [1, 5, 6],
            None,
            crossover_extra_kwargs={'count': 1}
        )
        self.assertCrossoverResultsEqual(
            G1DListCrossoverSinglePoint,
            [1, 5, 6],
            [4, 2, 3],
            crossover_extra_kwargs={'count': 2}
        )

    @patch('pyevolve.perturbations.CrossoverG1DList.rand_randint')
    def test_two_points(self, rand_mock):
        rand_mock.return_value = 1
        self.assertCrossoverResultsEqual(
            G1DListCrossoverTwoPoint,
            [1, 2, 3],
            None,
            crossover_extra_kwargs={'count': 1}
        )
        self.assertCrossoverResultsEqual(
            G1DListCrossoverTwoPoint,
            [1, 2, 3],
            [4, 5, 6],
            crossover_extra_kwargs={'count': 2}
        )

    @patch('pyevolve.Util.randomFlipCoin')
    def test_uniform(self, coin_flip_mock):
        coin_flip_mock.return_value = [1, 0, 0]
        self.assertCrossoverResultsEqual(
            G1DListCrossoverUniform,
            [4, 5, 6],
            [1, 2, 3],
        )

    @patch('pyevolve.perturbations.CrossoverG1DList.rand_random')
    def test_crossfill_crossover_sbx(self, rand_mock):
        rand_mock.return_value = 0.6
        self.mom.setParams(sbx_gene_rate=1.0)
        self.assertCrossoverResultsEqual(
            G1DListCrossoverRealSBX,
            [0.9696386870268516, 1.9692699516972016, 2.9692611909097177],
            [4.030739398252697, 5.030739398252697, 6.030739398252697],
        )


class G1DListCrossoverRealSBXParentsTestCase(CrossoverTestCase):
    """Up to version 0.8 SBX swapped the genes of its parents in place where mom[i] > dad[i]."""

    def setUp(self):
        self.mom = G1DList(2)
        self.mom.genomeList = [900.0, 100.0]
        self.dad = G1DList(2)
        self.dad.genomeList = [200.0, 700.0]
        for genome in (self.mom, self.dad):
            genome.setParams(rangemin=0.0, rangemax=1000.0)

    def test_parents_unchanged(self):
        random.seed(1)
        G1DListCrossoverRealSBX(None, mom=self.mom, dad=self.dad, count=2)
        self.assertEqual(self.mom.genomeList, [900.0, 100.0])
        self.assertEqual(self.dad.genomeList, [200.0, 700.0])

    def test_children_and_draws_as_before_the_fix(self):
        # recorded with the code of version 0.8 (commit edc573c), which crossed every gene
        self.mom.setParams(sbx_gene_rate=1.0)
        random.seed(1)
        self.assertCrossoverResultsEqual(
            G1DListCrossoverRealSBX,
            [239.50799343397375, 721.139740008344],
            [859.6874415141024, 80.75983116586696],
            crossover_extra_kwargs={'count': 2},
        )
        self.assertEqual(random.random(), 0.49543508709194095)


class G1DListCrossoverRealSBXSettingsTestCase(unittest.TestCase):
    """sbx_gene_rate (0.5 as in Deb and Agrawal 1995) and sbx_eta"""

    def children(self, genes=2000, **params):
        mom, dad = G1DList(genes), G1DList(genes)
        mom.genomeList, dad.genomeList = [20.0] * genes, [60.0] * genes
        mom.setParams(rangemin=-1000, rangemax=1000, **params)
        random.seed(1)
        return [list(child) for child in G1DListCrossoverRealSBX(None, mom=mom, dad=dad, count=2)]

    def test_half_of_the_genes_are_crossed(self):
        sister, brother = self.children()
        kept = [s == 20 and b == 60 for s, b in zip(sister, brother)]
        self.assertAlmostEqual(sum(kept) / len(kept), 0.5, delta=0.045)  # 4 standard errors
        for s, b in zip(sister, brother):
            self.assertAlmostEqual(s + b, 80, places=3)  # the same distance to the middle

    def test_the_rate_sets_the_share(self):
        self.assertEqual(self.children(sbx_gene_rate=0), [[20.0] * 2000, [60.0] * 2000])
        self.assertFalse({20.0, 60.0} & set(self.children(sbx_gene_rate=1)[0]))

    def test_a_single_gene_is_always_crossed(self):
        for _ in range(20):
            self.assertNotIn(self.children(genes=1)[0][0], (20.0, 60.0))
        self.assertEqual(self.children(genes=1, sbx_gene_rate=0), [[20.0], [60.0]])

    def test_a_larger_index_keeps_the_children_closer(self):
        near, far = (sum(min(abs(gene - 20), abs(gene - 60)) for gene in self.children(sbx_eta=eta)[0])
                     for eta in (50, 2))
        self.assertLess(near * 3, far)

    def test_wrong_settings(self):
        for params in ({"sbx_gene_rate": 1.1}, {"sbx_gene_rate": -0.1}, {"sbx_eta": -1}):
            with self.subTest(**params), self.assertRaises(ValueError):
                self.children(**params)


class G1DListCrossoverRealArithmeticTestCase(CrossoverTestCase):
    def setUp(self):
        self.mom = G1DList(3)
        self.mom.genomeList = [0.0, 10.0, 4.0]
        self.dad = G1DList(3)
        self.dad.genomeList = [10.0, 0.0, 4.0]

    @patch('pyevolve.perturbations.CrossoverG1DList.rand_random')
    def test_children(self, rand_mock):
        # one weight per child, the same for all its genes: child = w * mom + (1 - w) * dad
        rand_mock.side_effect = [0.25, 0.75]
        self.assertCrossoverResultsEqual(
            G1DListCrossoverRealArithmetic,
            [7.5, 2.5, 4.0],
            [2.5, 7.5, 4.0],
            crossover_extra_kwargs={'count': 2},
        )
        self.assertEqual(rand_mock.call_count, 2)

    @patch('pyevolve.perturbations.CrossoverG1DList.rand_random')
    def test_count_one(self, rand_mock):
        rand_mock.side_effect = [0.25]
        self.assertCrossoverResultsEqual(
            G1DListCrossoverRealArithmetic,
            [7.5, 2.5, 4.0],
            None,
            crossover_extra_kwargs={'count': 1},
        )
        self.assertEqual(rand_mock.call_count, 1)

    def test_children_between_parents_parents_unchanged(self):
        random.seed(3)
        for _ in range(50):
            sister, brother = G1DListCrossoverRealArithmetic(None, mom=self.mom, dad=self.dad, count=2)
            for child in (sister, brother):
                weight = child[1] / 10.0
                for m, d, c in zip(self.mom, self.dad, child):
                    self.assertAlmostEqual(c, weight * m + (1 - weight) * d)
            self.assertIsNot(sister, self.mom)
            self.assertEqual(self.mom.genomeList, [0.0, 10.0, 4.0])
            self.assertEqual(self.dad.genomeList, [10.0, 0.0, 4.0])

    def test_children_stats_reset(self):
        self.mom.score = self.dad.score = 5.0
        sister, brother = G1DListCrossoverRealArithmetic(None, mom=self.mom, dad=self.dad, count=2)
        self.assertEqual((sister.score, brother.score), (0.0, 0.0))
