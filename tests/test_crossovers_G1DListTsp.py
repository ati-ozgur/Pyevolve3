import random
import unittest

import pytest
from unittest.mock import patch

from pyevolve.perturbations.permutation import (
    G1DListCrossoverCutCrossfill,
    G1DListCrossoverCycle,
    G1DListCrossoverEdge,
    G1DListCrossoverGreedy,
    G1DListCrossoverIGX,
    G1DListCrossoverMPX,
    G1DListCrossoverOX,
    G1DListCrossoverOX2,
    G1DListCrossoverPMX,
    G1DListCrossoverPOS,
    G1DListCrossoverSequentialConstructive,
    G1DListCrossoverUHX,
)

from pyevolve.representations.G1DList import G1DList


from .test_crossovers import CrossoverTestCase


class G1DListCrossoversTspTestCase(CrossoverTestCase):
    def setUp(self):
        self.mom = G1DList(3)
        self.mom.genomeList = [1, 2, 3]
        self.dad = G1DList(3)
        self.dad.genomeList = [3, 1, 2]

    @pytest.mark.skip(reason='fails because of https://github.com/perone/Pyevolve/issues/26')
    @patch('pyevolve.perturbations.CrossoverG1DList.rand_randint')
    def test_order_crossover(self, rand_mock):
        rand_mock.side_effect = [1, 2]
        self.assertCrossoverResultsEqual(
            G1DListCrossoverOX,
            [1, 2, 3],
            None,
            crossover_extra_kwargs={'count': 1}
        )
        self.assertCrossoverResultsEqual(
            G1DListCrossoverOX,
            [1, 2, 3],
            [4, 5, 6],
            crossover_extra_kwargs={'count': 2}
        )

    @patch('pyevolve.perturbations.permutation.order.rand_randint')
    def test_crossfill_crossover(self, rand_mock):
        rand_mock.return_value = 1
        self.assertCrossoverResultsEqual(
            G1DListCrossoverCutCrossfill,
            [1, 3, 2],
            None,
            crossover_extra_kwargs={'count': 1}
        )
        self.assertCrossoverResultsEqual(
            G1DListCrossoverCutCrossfill,
            [1, 3, 2],
            [3, 1, 2],
            crossover_extra_kwargs={'count': 2}
        )

    @patch('pyevolve.perturbations.permutation.order.rand_randint')
    def test_crossfill_cut_crossover(self, rand_mock):
        rand_mock.return_value = 1
        self.assertCrossoverResultsEqual(
            G1DListCrossoverCutCrossfill,
            [1, 3, 2],
            None,
            crossover_extra_kwargs={'count': 1}
        )
        self.assertCrossoverResultsEqual(
            G1DListCrossoverCutCrossfill,
            [1, 3, 2],
            [3, 1, 2],
            crossover_extra_kwargs={'count': 2}
        )

    @patch('pyevolve.perturbations.permutation.edge.rand_choice')
    def test_edge_crossover(self, rand_mock):
        rand_mock.side_effect = lambda u: u[0]
        # Mom and dad are the same cycle, so every edge is common; each child follows its parent from its first city
        self.assertCrossoverResultsEqual(
            G1DListCrossoverEdge,
            [1, 2, 3],
            [3, 1, 2],
            crossover_extra_kwargs={'count': 2}
        )

    @patch('pyevolve.perturbations.permutation.greedy.rand_randint')
    def test_greedy_crossover_takes_a_random_city_when_both_next_cities_are_placed(self, rand_mock):
        # Cities on a line at their own number.
        # From 0: mom's 1 is nearer than dad's 3; from 1: dad's 2 is nearer than mom's 3;
        # from 2 both parents go back to 0, so a random unvisited city is drawn (index 0 of the unvisited list 4 5 3);
        # from 4 both go to 5; from 5 both next cities are placed again, and 3 is left.
        rand_mock.side_effect = [0, 0, 0]  # start position, then the two random cities
        self.mom = G1DList(6)
        self.mom.genomeList = [0, 1, 3, 4, 5, 2]
        self.dad = G1DList(6)
        self.dad.genomeList = [0, 3, 4, 5, 1, 2]
        self.mom.setParams(distance_matrix_list=[[abs(a - b) for b in range(6)] for a in range(6)])
        sister, _ = G1DListCrossoverGreedy(None, mom=self.mom, dad=self.dad, count=1)
        self.assertEqual(sister.genomeList, [0, 1, 2, 4, 5, 3])
        self.assertEqual([call.args for call in rand_mock.call_args_list], [(0, 5), (0, 2), (0, 0)])

    @patch('pyevolve.perturbations.permutation.greedy.rand_randint')
    def test_very_greedy_crossover(self, rand_mock):
        # gx_very_greedy (VGX).
        # Cities on a line at their own number.
        # The sister starts at mom's 0; its neighbours in both parents are 2, 3, 5 and 6, and 2 is the nearest;
        # from 2 the unvisited neighbours are 4 and 5 (4 is nearer); from 4, 1 and 5 (5);
        # 5's neighbours 0, 2 and 4 are all visited, so the nearest unvisited city is taken, 6;
        # then 3 (nearer than 1), then 1.
        # The brother starts at dad's city at the same position, 0 again.
        # The numpy search for the nearest city (when numpy is installed) and the pure Python one agree.
        from pyevolve.perturbations.permutation import greedy
        for numpy_module in {greedy._numpy, None}:
            with self.subTest(numpy=numpy_module is not None), patch.object(greedy, '_numpy', numpy_module):
                rand_mock.side_effect = [0]
                mom, dad = G1DList(7), G1DList(7)
                mom.genomeList = [0, 3, 6, 1, 4, 2, 5]
                dad.genomeList = [0, 2, 5, 4, 1, 3, 6]
                mom.setParams(distance_matrix_list=[[abs(a - b) for b in range(7)] for a in range(7)],
                              gx_very_greedy=True)
                sister, brother = G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=2)
                self.assertEqual(sister.genomeList, [0, 2, 4, 5, 6, 3, 1])
                self.assertEqual(brother.genomeList, [0, 2, 4, 5, 6, 3, 1])
                rand_mock.side_effect = [1]  # position 1: the sister starts at mom's 3, the brother at dad's 2
                sister, brother = G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=2)
                self.assertEqual(sister.genomeList[0], 3)
                self.assertEqual(brother.genomeList[0], 2)

    def _neighbour_parents(self, **params):
        # The parents of test_very_greedy_crossover; the neighbours of each city in both parents are
        # 0: 2 3 5 6, 1: 3 4 6, 2: 0 4 5, 3: 0 1 6, 4: 1 2 5, 5: 0 2 4, 6: 0 1 3.
        mom, dad = G1DList(7), G1DList(7)
        mom.genomeList = [0, 3, 6, 1, 4, 2, 5]
        dad.genomeList = [0, 2, 5, 4, 1, 3, 6]
        mom.setParams(distance_matrix_list=[[abs(a - b) for b in range(7)] for a in range(7)], **params)
        return mom, dad

    @patch('pyevolve.perturbations.permutation.greedy.rand_randint')
    def test_greedy_crossover_version_nearest(self, rand_mock):
        # gx_version="nearest" (Grefenstette et al. 1985 as Ismkhan and Zamanifar read it).
        # From 0 the nearest neighbour is 2; from 2 it is 0, placed,
        # so a random unvisited city is drawn (index 0 of 5 3 6 1 4: 5); from 5 the nearest is 4;
        # from 4 it is 5, placed: index 1 of 1 3 6, 3;
        # from 3 the nearest is 1; from 1 it is 3, placed, and 6 is left.
        rand_mock.side_effect = [0, 0, 1, 0]
        mom, dad = self._neighbour_parents(gx_version="nearest")
        sister, brother = G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=1)
        self.assertEqual(sister.genomeList, [0, 2, 5, 4, 3, 1, 6])
        self.assertIsNone(brother)
        self.assertEqual([call.args for call in rand_mock.call_args_list], [(0, 6), (0, 4), (0, 2), (0, 0)])

    @patch('pyevolve.perturbations.permutation.greedy.rand_randint')
    def test_greedy_crossover_version_neighbours(self, rand_mock):
        # gx_version="neighbours" (Liepins et al. 1987, Suh and Van Gucht 1987): as VGX up to 0 2 4 5;
        # 5's neighbours are all placed, so a random unvisited city is drawn (index 0 of 1 3 6: 1),
        # where VGX takes the nearest, 6; then 3 (nearer than 6), then 6.
        rand_mock.side_effect = [0, 0]
        mom, dad = self._neighbour_parents(gx_version="neighbours")
        sister, _ = G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=1)
        self.assertEqual(sister.genomeList, [0, 2, 4, 5, 1, 3, 6])
        self.assertEqual([call.args for call in rand_mock.call_args_list], [(0, 6), (0, 2)])

    @patch('pyevolve.perturbations.permutation.greedy.rand_randint')
    def test_greedy_crossover_version_sample(self, rand_mock):
        # gx_version="sample" (Jog et al. 1989) with gx_sample_size=2: as "neighbours" up to 0 2 4 5;
        # then 2 random unvisited cities of 1 3 6 are drawn by a partial shuffle (indices 0 and 1: 1 and 3),
        # and the nearer to 5 is taken, 3 (VGX would take 6); then 1 (nearer than 6), then 6.
        rand_mock.side_effect = [0, 0, 1]
        mom, dad = self._neighbour_parents(gx_version="sample", gx_sample_size=2)
        sister, _ = G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=1)
        self.assertEqual(sister.genomeList, [0, 2, 4, 5, 3, 1, 6])
        self.assertEqual([call.args for call in rand_mock.call_args_list], [(0, 6), (0, 2), (1, 2)])
        # Drawing index 2 first puts 6 into the sample: 6 and 3, and 6 is the nearer.
        rand_mock.reset_mock()
        rand_mock.side_effect = [0, 2, 1]
        sister, _ = G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=1)
        self.assertEqual(sister.genomeList, [0, 2, 4, 5, 6, 3, 1])

    @patch('pyevolve.perturbations.permutation.greedy.rand_randint')
    def test_greedy_crossover_versions_start_the_brother_at_dad(self, rand_mock):
        for version in ("nearest", "neighbours", "sample", "very_greedy"):
            with self.subTest(version=version):
                # position 1: the sister starts at mom's 3, the brother at dad's 2
                rand_mock.side_effect = [1] + [0] * 20
                mom, dad = self._neighbour_parents(gx_version=version)
                sister, brother = G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=2)
                self.assertEqual(sister.genomeList[0], 3)
                self.assertEqual(brother.genomeList[0], 2)

    def test_greedy_crossover_refuses_unknown_versions(self):
        for params in ({"gx_version": "fastest"}, {"gx_version": "nearest", "gx_very_greedy": True},
                       {"gx_version": "sample", "gx_sample_size": 0}):
            with self.subTest(params=params):
                mom, dad = self._neighbour_parents(**params)
                with self.assertRaises(ValueError):
                    G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=2)
        # gx_very_greedy=True and gx_version="very_greedy" agree
        mom, dad = self._neighbour_parents(gx_version="very_greedy", gx_very_greedy=True)
        G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=2)

    @patch('pyevolve.perturbations.permutation.greedy.rand_randint')
    def test_uhx(self, rand_mock):
        # Cities on a line at their own number; mom 0 1 2 3 4 5, dad 0 5 1 4 2 3.
        # The sister starts at mom[0] = 0: the pointers show 1, 5 (mom) and 5, 3 (dad): 1;
        # then mom's right pointer shows 2, the others 5, 5, 3: 2; then 3 (mom right, and dad left), 4 (mom right), 5.
        # Two pointers on the same city are no tie, so no number is drawn after the start.
        rand_mock.side_effect = [0, 2, 0]
        mom, dad = G1DList(6), G1DList(6)
        mom.genomeList = [0, 1, 2, 3, 4, 5]
        dad.genomeList = [0, 5, 1, 4, 2, 3]
        mom.setParams(distance_matrix_list=[[abs(a - b) for b in range(6)] for a in range(6)])
        sister, brother = G1DListCrossoverUHX(None, mom=mom, dad=dad, count=2)
        self.assertEqual(sister.genomeList, [0, 1, 2, 3, 4, 5])
        # The brother starts at dad[2] = 1: mom shows 2 and 0, dad 4 and 5;
        # 2 and 0 tie (1 away), and draw 0 takes 2 (mom right comes before mom left);
        # from 2 the pointers show 3, 0, 4, 5: 3; then 4;
        # from 4 dad's right pointer has passed 2 and 3 and wrapped round to 0, mom's shows 5: 5, then 0.
        self.assertEqual(brother.genomeList, [1, 2, 3, 4, 5, 0])
        self.assertEqual([call.args for call in rand_mock.call_args_list], [(0, 5), (0, 5), (0, 1)])

    def test_uhx_needs_distances_and_handles_one_city(self):
        mom, dad = G1DList(3), G1DList(3)
        mom.genomeList, dad.genomeList = [0, 1, 2], [2, 1, 0]
        with self.assertRaises(ValueError):
            G1DListCrossoverUHX(None, mom=mom, dad=dad, count=2)
        mom, dad = G1DList(1), G1DList(1)
        mom.genomeList, dad.genomeList = [0], [0]
        mom.setParams(distance_matrix_list=[[0]])
        sister, brother = G1DListCrossoverUHX(None, mom=mom, dad=dad, count=2)
        self.assertEqual((sister.genomeList, brother.genomeList), ([0], [0]))

    @patch('pyevolve.perturbations.permutation.greedy.rand_randint')
    def test_greedy_crossover_uses_zero_based_distance_matrix(self, rand_mock):
        class NonNegativeMatrix(list):
            def __getitem__(self, index):
                if index < 0:
                    raise AssertionError("Distance matrix indices must be non-negative")
                return super().__getitem__(index)

        rand_mock.return_value = 0
        self.mom.genomeList = [0, 1, 2]
        self.dad.genomeList = [2, 1, 0]
        self.mom.setParams(
            distance_matrix_list=NonNegativeMatrix(
                NonNegativeMatrix(row) for row in (
                    [0, 1, 2],
                    [1, 0, 3],
                    [2, 3, 0],
                )
            )
        )

        sister, brother = G1DListCrossoverGreedy(
            None,
            mom=self.mom,
            dad=self.dad,
            count=2,
        )

        self.assertEqual(set(sister.genomeList), {0, 1, 2})
        self.assertEqual(set(brother.genomeList), {0, 1, 2})

    def test_sequential_constructive_crossover_without_depot_gene(self):
        self.mom.genomeList = [1, 2, 3]
        self.dad.genomeList = [3, 1, 2]
        self.mom.setParams(
            distance_matrix_list=[
                [0, 1, 2, 3],
                [1, 0, 4, 5],
                [2, 4, 0, 6],
                [3, 5, 6, 0],
            ]
        )

        sister, brother = G1DListCrossoverSequentialConstructive(
            None,
            mom=self.mom,
            dad=self.dad,
            count=2,
        )

        self.assertEqual(set(sister.genomeList), {1, 2, 3})
        self.assertEqual(set(brother.genomeList), {1, 2, 3})


def _tour(cities):
    genome = G1DList(len(cities))
    genome.genomeList = list(cities)
    return genome


class G1DListCrossoversTspMappingTestCase(CrossoverTestCase):
    """Fixed-input results for PMX, OX2, POS and MPX on an 8-city tour.

    The mocked ``rand_randint`` values pick the cut points / positions, so each expected child can be checked by hand against the operator's definition.
    """  # noqa: E501

    def setUp(self):
        self.mom = _tour([0, 1, 2, 3, 4, 5, 6, 7])
        self.dad = _tour([3, 7, 5, 1, 6, 0, 2, 4])

    def assertBothCounts(self, crossover, rand_mock, rand_values, expected_sister, expected_brother):
        rand_mock.side_effect = list(rand_values)
        self.assertCrossoverResultsEqual(crossover, expected_sister, None, crossover_extra_kwargs={'count': 1})
        rand_mock.side_effect = list(rand_values)
        self.assertCrossoverResultsEqual(
            crossover, expected_sister, expected_brother, crossover_extra_kwargs={'count': 2})
        # Parents must not be modified
        self.assertEqual(self.mom.genomeList, [0, 1, 2, 3, 4, 5, 6, 7])
        self.assertEqual(self.dad.genomeList, [3, 7, 5, 1, 6, 0, 2, 4])

    @patch('pyevolve.perturbations.permutation.mapping.rand_randint')
    def test_pmx_crossover(self, rand_mock):
        # cut points c1=2, c2=5
        self.assertBothCounts(G1DListCrossoverPMX, rand_mock, [2, 5],
                              [1, 7, 2, 3, 4, 0, 5, 6], [0, 3, 5, 1, 6, 2, 4, 7])

    @patch('pyevolve.perturbations.permutation.order.rand_randint')
    def test_ox2_crossover(self, rand_mock):
        # one coin per position: positions 1, 4, 6
        self.assertBothCounts(G1DListCrossoverOX2, rand_mock, [0, 1, 0, 0, 1, 0, 1, 0],
                              [3, 7, 5, 1, 4, 0, 2, 6], [0, 1, 7, 3, 4, 5, 6, 2])

    @patch('pyevolve.perturbations.permutation.order.rand_randint')
    def test_pos_crossover(self, rand_mock):
        # one coin per position: positions 1, 4, 6
        self.assertBothCounts(G1DListCrossoverPOS, rand_mock, [0, 1, 0, 0, 1, 0, 1, 0],
                              [0, 7, 1, 3, 6, 4, 2, 5], [3, 1, 7, 5, 4, 0, 6, 2])

    @patch('pyevolve.perturbations.permutation.order.rand_randint')
    def test_ox_read_from_start(self, rand_mock):
        # Cut points 2 and 5: the sister keeps dad's 5 1 6.
        # Mom from her start without them, 0 2 3 4 7, fills positions 5, 6, 7, 0 and 1.
        # The default would read mom from position 5: 7 0 2 3 4.
        self.mom.setParams(ox_read_from_start=True)
        self.assertBothCounts(G1DListCrossoverOX, rand_mock, [2, 5],
                              [4, 7, 5, 1, 6, 0, 2, 3], [6, 0, 2, 3, 4, 7, 5, 1])

    def test_ox2_and_pos_u(self):
        # With u = 0.3 a position is chosen when its draw is below 0.3: positions 1, 4, 6 again, as in the tests above.
        draws = [0.5, 0.1, 0.3, 0.5, 0.2, 0.9, 0.29, 0.4]
        cases = ((G1DListCrossoverOX2, "ox2_u", [3, 7, 5, 1, 4, 0, 2, 6], [0, 1, 7, 3, 4, 5, 6, 2]),
                 (G1DListCrossoverPOS, "pos_u", [0, 7, 1, 3, 6, 4, 2, 5], [3, 1, 7, 5, 4, 0, 6, 2]))
        for crossover, param, sister, brother in cases:
            with self.subTest(param=param):
                self.mom.setParams(**{param: 0.3})
                with patch('pyevolve.perturbations.permutation.order.rand_random') as random_mock:
                    self.assertBothCounts(crossover, random_mock, draws, sister, brother)

    @patch('pyevolve.perturbations.permutation.order.rand_randint')
    def test_ox2_and_pos_u_one_half_keeps_the_coin(self, rand_mock):
        # u = 0.5, given or not, draws one coin per position, so the children recorded before u stay the same.
        for crossover, param in ((G1DListCrossoverOX2, "ox2_u"), (G1DListCrossoverPOS, "pos_u")):
            with self.subTest(param=param):
                self.mom.setParams(**{param: 0.5})
                rand_mock.side_effect = [0, 1, 0, 0, 1, 0, 1, 0]
                with patch('pyevolve.perturbations.permutation.order.rand_random', side_effect=AssertionError):
                    crossover(None, mom=self.mom, dad=self.dad, count=2)

    def test_ox2_and_pos_u_must_be_a_probability(self):
        for crossover, param in ((G1DListCrossoverOX2, "ox2_u"), (G1DListCrossoverPOS, "pos_u")):
            for u in (0, 1, -0.5, 1.5):
                with self.subTest(param=param, u=u), self.assertRaises(ValueError):
                    self.mom.setParams(**{param: u})
                    crossover(None, mom=self.mom, dad=self.dad, count=2)

    @patch('pyevolve.perturbations.permutation.order.rand_randint')
    def test_mpx_crossover(self, rand_mock):
        # length 4 (n // 2 on 8 cities), start 2 -> copied segment is positions 2..5
        self.assertBothCounts(G1DListCrossoverMPX, rand_mock, [4, 2],
                              [2, 3, 4, 5, 7, 1, 6, 0], [5, 1, 6, 0, 2, 3, 4, 7])
        rand_mock.side_effect = [4, 2]
        G1DListCrossoverMPX(None, mom=self.mom, dad=self.dad, count=2)
        self.assertEqual([c.args for c in rand_mock.call_args_list[-2:]], [(4, 4), (0, 4)])

    @patch('pyevolve.perturbations.permutation.order.rand_randint')
    def test_mpx_segment_length_follows_the_paper(self, rand_mock):
        # Muhlenbein et al. (1988): from 10 to n / 2 cities; the start may be the first or the last possible position
        mom, dad = _tour(list(range(40))), _tour(list(range(39, -1, -1)))
        rand_mock.side_effect = [20, 20]
        sister, _ = G1DListCrossoverMPX(None, mom=mom, dad=dad, count=1)
        self.assertEqual(sister.genomeList, list(range(20, 40)) + list(range(19, -1, -1)))
        self.assertEqual([c.args for c in rand_mock.call_args_list], [(10, 20), (0, 20)])
        rand_mock.reset_mock()
        rand_mock.side_effect = [10, 0]
        sister, _ = G1DListCrossoverMPX(None, mom=mom, dad=dad, count=1)
        self.assertEqual(sister.genomeList, list(range(10)) + list(range(39, 9, -1)))
        self.assertEqual([c.args for c in rand_mock.call_args_list], [(10, 20), (0, 30)])

    def test_mpx_short_tours(self):
        # two cities used to hang: both cut points could only be 1
        for size in (1, 2, 3):
            mom, dad = _tour(list(range(size))), _tour(list(range(size - 1, -1, -1)))
            sister, brother = G1DListCrossoverMPX(None, mom=mom, dad=dad, count=2)
            self.assertEqual(sorted(sister.genomeList), list(range(size)))
            self.assertEqual(sorted(brother.genomeList), list(range(size)))

    def test_cycle_crossover_alternates_parents_per_cycle(self):
        # Three cycles by position: {0, 3, 6, 7}, {1, 2, 4}, {5}.
        # Sister takes them from mom, dad, mom; brother is the complement (dad, mom, dad).
        # An odd cycle count used to make the brother a copy of the sister.
        self.dad = _tour([7, 4, 1, 0, 2, 5, 3, 6])
        self.assertCrossoverResultsEqual(
            G1DListCrossoverCycle, [0, 4, 1, 3, 2, 5, 6, 7], None, crossover_extra_kwargs={'count': 1})
        self.assertCrossoverResultsEqual(
            G1DListCrossoverCycle, [0, 4, 1, 3, 2, 5, 6, 7], [7, 1, 2, 0, 4, 5, 3, 6],
            crossover_extra_kwargs={'count': 2})
        # Parents must not be modified (count=1 used to leave them swapped)
        self.assertEqual(self.mom.genomeList, [0, 1, 2, 3, 4, 5, 6, 7])
        self.assertEqual(self.dad.genomeList, [7, 4, 1, 0, 2, 5, 3, 6])


class G1DListCrossoversTspInvariantsTestCase(unittest.TestCase):
    """Seeded sweep over random tours checking properties every run must satisfy."""

    CROSSOVERS = (G1DListCrossoverPMX, G1DListCrossoverOX2, G1DListCrossoverPOS, G1DListCrossoverMPX,
                  G1DListCrossoverCycle)
    SEEDS = range(200)

    @staticmethod
    def _parents(seed):
        rng = random.Random(seed)
        size = rng.randint(3, 30)
        mom, dad = list(range(size)), list(range(size))
        rng.shuffle(mom)
        rng.shuffle(dad)
        return _tour(mom), _tour(dad)

    def _cross(self, crossover, mom, dad, count, seed):
        random.seed(seed)
        return crossover(None, mom=mom, dad=dad, count=count)

    def test_invariants(self):
        for crossover in self.CROSSOVERS:
            for seed in self.SEEDS:
                with self.subTest(crossover=crossover.__name__, seed=seed):
                    mom, dad = self._parents(seed)
                    mom_list, dad_list = list(mom.genomeList), list(dad.genomeList)

                    sister, brother = self._cross(crossover, mom, dad, 2, seed)
                    only_sister, no_brother = self._cross(crossover, mom, dad, 1, seed)
                    # Same random draws with parents swapped: the sister must be this run's brother
                    swapped_sister, _ = self._cross(crossover, dad, mom, 1, seed)

                    self.assertEqual(sorted(sister.genomeList), sorted(mom_list))
                    self.assertEqual(sorted(brother.genomeList), sorted(mom_list))
                    self.assertIsNone(no_brother)
                    self.assertEqual(only_sister.genomeList, sister.genomeList)
                    self.assertEqual(swapped_sister.genomeList, brother.genomeList)
                    self.assertEqual(mom.genomeList, mom_list)
                    self.assertEqual(dad.genomeList, dad_list)


class G1DListCrossoversTspDistanceInvariantsTestCase(unittest.TestCase):
    """Seeded sweep for the distance-aware Greedy and IGX crossovers."""

    CROSSOVERS = (G1DListCrossoverGreedy, G1DListCrossoverIGX)
    SEEDS = range(100)

    @staticmethod
    def _parents(seed):
        rng = random.Random(seed)
        size = rng.randint(4, 25)
        points = [(rng.random(), rng.random()) for _ in range(size)]
        distances = [[((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 for b in points] for a in points]
        parents = []
        for _ in range(2):
            cities = list(range(size))
            rng.shuffle(cities)
            genome = _tour(cities)
            genome.setParams(distance_matrix_list=distances)
            parents.append(genome)
        return parents

    def test_invariants(self):
        for crossover in self.CROSSOVERS:
            for seed in self.SEEDS:
                with self.subTest(crossover=crossover.__name__, seed=seed):
                    mom, dad = self._parents(seed)
                    mom_list, dad_list = list(mom.genomeList), list(dad.genomeList)

                    random.seed(seed)
                    only_sister, no_brother = crossover(None, mom=mom, dad=dad, count=1)
                    random.seed(seed)
                    sister, brother = crossover(None, mom=mom, dad=dad, count=2)

                    self.assertEqual(sorted(sister.genomeList), sorted(mom_list))
                    self.assertEqual(sorted(brother.genomeList), sorted(mom_list))
                    self.assertIsNone(no_brother)
                    self.assertEqual(only_sister.genomeList, sister.genomeList)
                    # Greedy used to reverse both parents in place when building the brother
                    self.assertEqual(mom.genomeList, mom_list)
                    self.assertEqual(dad.genomeList, dad_list)


class G1DListCrossoverIGXTestCase(unittest.TestCase):
    # Cities on a line: 0 at 0, 1 at 10, 2 at 11, 3 at 30, 4 at 31
    POSITIONS = [0, 10, 11, 30, 31]

    @patch('pyevolve.perturbations.permutation.greedy.rand_randint')
    def test_first_step_picks_nearest_neighbour_for_both_children(self, rand_mock):
        rand_mock.side_effect = [2, 1]  # both children start at city 2: mom[2] and dad[1]
        mom = _tour([0, 1, 2, 3, 4])  # neighbours of 2: 1 (distance 1), 3 (19)
        dad = _tour([3, 2, 4, 0, 1])  # neighbours of 2: 3 (19), 4 (20)
        mom.setParams(distance_matrix_list=[[abs(a - b) for b in self.POSITIONS] for a in self.POSITIONS])

        sister, brother = G1DListCrossoverIGX(None, mom=mom, dad=dad, count=2)

        self.assertEqual(sister.genomeList[:2], [2, 1])
        # The brother used to take the farthest neighbour (4) on its first step
        self.assertEqual(brother.genomeList[:2], [2, 1])


class G1DListCrossoverGreedyTestCase(unittest.TestCase):
    # Cities on a line: 0 at 0, 1 at 10, 2 at 11, 3 at 30, 4 at 31
    POSITIONS = [0, 10, 11, 30, 31]

    @patch('pyevolve.perturbations.permutation.greedy.rand_randint')
    def test_sister_follows_shorter_parent_edge(self, rand_mock):
        rand_mock.return_value = 0  # sister starts at mom[0] = city 2
        mom = _tour([2, 3, 4, 0, 1])  # mom's edge from 2 goes to 3 (distance 19)
        dad = _tour([4, 2, 1, 0, 3])  # dad's edge from 2 goes to 1 (distance 1)
        mom.setParams(distance_matrix_list=[[abs(a - b) for b in self.POSITIONS] for a in self.POSITIONS])

        sister, brother = G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=2)

        # The sister used to follow the longer edge (2 -> 3)
        self.assertEqual(sister.genomeList[:2], [2, 1])
        self.assertEqual(sorted(brother.genomeList), [0, 1, 2, 3, 4])
