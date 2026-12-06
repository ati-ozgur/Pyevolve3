from unittest import TestCase
from unittest.mock import patch

from pyevolve.perturbations.permutation import (
    G1DListCrossoverCSOX,
    G1DListCrossoverCSRX,
    G1DListCrossoverCX2,
    G1DListCrossoverICX,
    G1DListCrossoverOX6,
    G1DListCrossoverPBX,
    G1DListCrossoverPPX,
    G1DListCrossoverSRX,
    G1DListCrossoverTPX,
    G1DListCrossoverUPMX,
    G1DListCrossoverUPPX,
)
from pyevolve.representations.G1DList import G1DList

from .test_crossovers import CrossoverTestCase


class G1DListCrossoverOX6TestCase(CrossoverTestCase):
    def setUp(self):
        self.mom = G1DList(6)
        self.mom.genomeList = [1, 2, 3, 4, 5, 6]
        self.dad = G1DList(6)
        self.dad.genomeList = [3, 6, 1, 5, 2, 4]

    @patch('pyevolve.perturbations.permutation.order.rand_randint')
    def test_ox6_one_child(self, rand_mock):
        rand_mock.side_effect = [1, 4]
        self.assertCrossoverResultsEqual(
            G1DListCrossoverOX6,
            [6, 2, 3, 4, 1, 5],
            None,
            crossover_extra_kwargs={'count': 1}
        )

    @patch('pyevolve.perturbations.permutation.order.rand_randint')
    def test_ox6_two_children(self, rand_mock):
        rand_mock.side_effect = [1, 4]
        self.assertCrossoverResultsEqual(
            G1DListCrossoverOX6,
            [6, 2, 3, 4, 1, 5],
            [2, 6, 1, 5, 3, 4],
            crossover_extra_kwargs={'count': 2}
        )

    @patch('pyevolve.perturbations.permutation.order.rand_randint')
    def test_ox6_equal_cut_points_redrawn_and_swapped(self, rand_mock):
        # c1 == c2 forces a redraw of c2; c1 > c2 is then swapped to (1, 4)
        rand_mock.side_effect = [4, 4, 1]
        self.assertCrossoverResultsEqual(
            G1DListCrossoverOX6,
            [6, 2, 3, 4, 1, 5],
            [2, 6, 1, 5, 3, 4],
            crossover_extra_kwargs={'count': 2}
        )

    @patch('pyevolve.perturbations.permutation.order.rand_randint')
    def test_ox6_whole_tour_redrawn_and_last_position_can_be_kept(self, rand_mock):
        # 6 and 0 would keep the whole tour, so c2 is drawn again; 6 and 3 keep positions 3 to 5, the last included
        rand_mock.side_effect = [6, 0, 3]
        self.assertCrossoverResultsEqual(
            G1DListCrossoverOX6,
            [3, 1, 2, 4, 5, 6],
            [1, 3, 6, 5, 2, 4],
            crossover_extra_kwargs={'count': 2}
        )
        self.assertEqual(rand_mock.call_count, 3)

    def test_ox6_copies_one_city_tours(self):
        mom, dad = G1DList(1), G1DList(1)
        mom.genomeList, dad.genomeList = [0], [0]
        sister, brother = G1DListCrossoverOX6(None, mom=mom, dad=dad, count=2)
        self.assertEqual((sister.genomeList, brother.genomeList), ([0], [0]))

    def test_ox6_children_are_valid_tours(self):
        for _ in range(50):
            sister, brother = G1DListCrossoverOX6(None, mom=self.mom, dad=self.dad, count=2)
            self.assertEqual(sorted(sister.genomeList), [1, 2, 3, 4, 5, 6])
            self.assertEqual(sorted(brother.genomeList), [1, 2, 3, 4, 5, 6])
            self.assertIsNot(brother, self.dad)


class PermutationCrossoversTestCase(CrossoverTestCase):
    """Hand-worked examples for the TPX and CSOX permutation crossovers."""

    def setUp(self):
        self.mom = G1DList(6)
        self.mom.genomeList = [1, 2, 3, 4, 5, 6]
        self.dad = G1DList(6)
        self.dad.genomeList = [3, 6, 1, 5, 2, 4]

    @patch('pyevolve.perturbations.permutation.order.rand_randint')
    def test_tpx_reorders_the_middle_segment(self, rand_mock):
        # cut points 1 and 4: the sister keeps mom's 1 | . . . | 5 6 and puts 2 3 4 in dad's order (3 2 4)
        rand_mock.side_effect = [4, 1]
        self.assertCrossoverResultsEqual(
            G1DListCrossoverTPX,
            [1, 3, 2, 4, 5, 6],
            [3, 1, 5, 6, 2, 4],
            crossover_extra_kwargs={'count': 2}
        )

    @patch('pyevolve.perturbations.permutation.order.rand_randint')
    def test_tpx_whole_tour_redrawn_and_last_position_can_be_reordered(self, rand_mock):
        # 6 and 0 would reorder the whole tour, so c2 is drawn again; 6 and 3 reorder positions 3 to 5, the last one too
        rand_mock.side_effect = [6, 0, 3]
        self.assertCrossoverResultsEqual(
            G1DListCrossoverTPX,
            [1, 2, 3, 6, 5, 4],
            [3, 6, 1, 2, 4, 5],
            crossover_extra_kwargs={'count': 2}
        )
        self.assertEqual(rand_mock.call_count, 3)

    @patch('pyevolve.perturbations.permutation.subtour.rand_randint')
    def test_csox_returns_the_two_shortest_of_six(self, rand_mock):
        # Cities on a line at their own number.
        # Cut points 2 and 4 give the sub-tours [0, 2), [2, 4), [4, 6) and the six OX children (tour length):
        # [1, 5, 3, 4, 2, 6] (18), [3, 4, 1, 5, 6, 2] (14),
        # [1, 2, 5, 4, 3, 6] (14), [3, 6, 4, 5, 1, 2] (12), [3, 1, 2, 4, 5, 6] (10), [1, 3, 5, 6, 2, 4] (14)
        distances = [[abs(a - b) for b in range(7)] for a in range(7)]
        self.mom.setParams(distance_matrix_list=distances)
        self.dad.setParams(distance_matrix_list=distances)
        rand_mock.side_effect = [4, 2]
        self.assertCrossoverResultsEqual(
            G1DListCrossoverCSOX,
            [3, 1, 2, 4, 5, 6],
            [3, 6, 4, 5, 1, 2],
            crossover_extra_kwargs={'count': 2}
        )

    @patch('pyevolve.perturbations.permutation.subtour.rand_randint')
    def test_csox_draws_two_different_cut_points(self, rand_mock):
        distances = [[abs(a - b) for b in range(7)] for a in range(7)]
        self.mom.setParams(distance_matrix_list=distances)
        rand_mock.side_effect = [2, 2, 4]  # the second draw equals the first, so it is drawn again
        sister, brother = G1DListCrossoverCSOX(None, mom=self.mom, dad=self.dad, count=2)
        self.assertEqual((sister.genomeList, brother.genomeList), ([3, 1, 2, 4, 5, 6], [3, 6, 4, 5, 1, 2]))
        self.assertEqual(rand_mock.call_count, 3)

    def test_csox_copies_tours_too_short_for_three_sub_tours(self):
        for mom_list, dad_list in (([0], [0]), ([0, 1], [1, 0]), ([0, 1, 2], [2, 0, 1])):
            mom, dad = G1DList(len(mom_list)), G1DList(len(dad_list))
            mom.genomeList, dad.genomeList = mom_list, dad_list
            mom.setParams(distance_matrix_list=[[0, 1, 1], [1, 0, 1], [1, 1, 0]])
            sister, brother = G1DListCrossoverCSOX(None, mom=mom, dad=dad, count=2)
            self.assertEqual((sister.genomeList, brother.genomeList), (mom_list, dad_list))

    def test_csox_needs_a_distance_matrix(self):
        with self.assertRaises(ValueError):
            G1DListCrossoverCSOX(None, mom=self.mom, dad=self.dad, count=2)


class G1DListCrossoverSRXTestCase(TestCase):
    """SRX on the running example of the docs (docs/source/crossovers/srx.qmd)."""

    COORDINATES = {1: (0, 0), 2: (2, 0), 3: (4, 1), 4: (5, 3), 5: (3, 4), 6: (1, 4), 7: (0, 2), 8: (2, 2)}

    def _genome(self, cities):
        distances = [[0] * 9 for _ in range(9)]
        for a, (xa, ya) in self.COORDINATES.items():
            for b, (xb, yb) in self.COORDINATES.items():
                distances[a][b] = round(10 * ((xa - xb) ** 2 + (ya - yb) ** 2) ** 0.5)
        genome = G1DList(len(cities))
        genome.genomeList = list(cities)
        genome.setParams(distance_matrix_list=distances)
        return genome

    @patch('pyevolve.perturbations.permutation.subtour.rand_randint')
    def test_running_example(self, rand_mock):
        # sister: mom's 2 3 4 (from 3), dad's 1 6 8 (from 6), mom's 5, dad's 7; joined 2 3 4 5 8 6 1 7
        # brother: dad's 7 5 1 (from 5), mom's 2 3 4 (from 2), dad's 6 8; joined 7 5 1 2 3 4 8 6
        # The draws index the cities not yet copied.
        rand_mock.side_effect = [2, 3, 0, 0, 2, 2, 1]
        sister, brother = G1DListCrossoverSRX(None, mom=self._genome([1, 2, 3, 4, 5, 6, 7, 8]),
                                              dad=self._genome([3, 7, 5, 1, 6, 8, 2, 4]), count=2)
        self.assertEqual(sister.genomeList, [2, 3, 4, 5, 8, 6, 1, 7])
        self.assertEqual(brother.genomeList, [7, 5, 1, 2, 3, 4, 8, 6])

    def test_needs_distances(self):
        mom, dad = G1DList(4), G1DList(4)
        mom.genomeList, dad.genomeList = [0, 1, 2, 3], [3, 2, 1, 0]
        with self.assertRaises(ValueError):
            G1DListCrossoverSRX(None, mom=mom, dad=dad, count=2)


class G1DListCrossoverCSRXTestCase(TestCase):
    """CSRX on the running example of the docs (docs/source/crossovers/csrx.qmd)."""

    COORDINATES = G1DListCrossoverSRXTestCase.COORDINATES
    _genome = G1DListCrossoverSRXTestCase._genome

    @patch('pyevolve.perturbations.permutation.subtour.rand_randint')
    def test_running_example(self, rand_mock):
        # cut 3: the sister continues after 3 in dad reversed (194, against 251 along dad),
        # the brother after 5 along mom (231, against 253 against mom)
        rand_mock.side_effect = [3]
        sister, brother = G1DListCrossoverCSRX(None, mom=self._genome([1, 2, 3, 4, 5, 6, 7, 8]),
                                               dad=self._genome([3, 7, 5, 1, 6, 8, 2, 4]), count=2)
        self.assertEqual(sister.genomeList, [1, 2, 3, 4, 8, 6, 5, 7])
        self.assertEqual(brother.genomeList, [3, 7, 5, 6, 8, 1, 2, 4])
        self.assertEqual([c.args for c in rand_mock.call_args_list], [(1, 7)])

    def test_needs_distances(self):
        mom, dad = G1DList(4), G1DList(4)
        mom.genomeList, dad.genomeList = [0, 1, 2, 3], [3, 2, 1, 0]
        with self.assertRaises(ValueError):
            G1DListCrossoverCSRX(None, mom=mom, dad=dad, count=2)

    def test_shifted_or_reversed_parent_is_one_of_the_candidates(self):
        # If dad is mom shifted or reversed, one of the two candidates of the sister is mom itself (and of the brother
        # dad), so a child is never longer than that parent, and equal to it when no other candidate is shorter.
        import math
        import random
        rng = random.Random(5)
        points = [(rng.random(), rng.random()) for _ in range(30)]
        distances = [[math.dist(a, b) for b in points] for a in points]

        def length(tour):
            return sum(distances[tour[i - 1]][tour[i]] for i in range(len(tour)))

        for seed in range(50):
            mom_list = rng.sample(range(30), 30)
            shift = rng.randint(0, 29)
            for dad_list in (mom_list[shift:] + mom_list[:shift], (mom_list[shift:] + mom_list[:shift])[::-1]):
                with self.subTest(seed=seed, dad=dad_list):
                    mom, dad = G1DList(30), G1DList(30)
                    mom.genomeList, dad.genomeList = list(mom_list), list(dad_list)
                    for genome in (mom, dad):
                        genome.setParams(distance_matrix_list=distances)
                    random.seed(seed)
                    sister, brother = G1DListCrossoverCSRX(None, mom=mom, dad=dad, count=2)
                    self.assertLessEqual(length(sister.genomeList), length(mom_list) + 1e-9)
                    self.assertLessEqual(length(brother.genomeList), length(dad_list) + 1e-9)


class G1DListCrossoverICXTestCase(TestCase):
    @staticmethod
    def _genome(cities):
        genome = G1DList(len(cities))
        genome.genomeList = list(cities)
        return genome

    @staticmethod
    def _staged(first, second):
        """ICX as Hussain et al. describe it: a cycle from the first positions, then again without its cities."""
        first, second, child = list(first), list(second), []
        while first:
            positions = {city: position for position, city in enumerate(first)}
            city = second[0]
            while True:
                child.append(city)
                if city == first[0]:
                    break
                city = second[positions[city]]
            placed = set(child)
            first = [city for city in first if city not in placed]
            second = [city for city in second if city not in placed]
        return child

    def test_same_children_as_the_staged_description(self):
        import random
        rng = random.Random(7)
        for _ in range(300):
            size = rng.randint(1, 30)
            mom_list, dad_list = rng.sample(range(size), size), rng.sample(range(size), size)
            with self.subTest(mom=mom_list, dad=dad_list):
                sister, brother = G1DListCrossoverICX(None, mom=self._genome(mom_list), dad=self._genome(dad_list),
                                                      count=2)
                self.assertEqual(sister.genomeList, self._staged(mom_list, dad_list))
                self.assertEqual(brother.genomeList, self._staged(dad_list, mom_list))

    def test_identical_parents_give_copies(self):
        tour = [4, 0, 3, 1, 2]
        sister, brother = G1DListCrossoverICX(None, mom=self._genome(tour), dad=self._genome(tour), count=2)
        self.assertEqual(sister.genomeList, tour)
        self.assertEqual(brother.genomeList, tour)

    def test_count_1_builds_only_the_sister(self):
        sister, brother = G1DListCrossoverICX(None, mom=self._genome([0, 1, 2, 3]), dad=self._genome([2, 0, 3, 1]),
                                              count=1)
        self.assertEqual(sister.genomeList, [2, 3, 1, 0])  # 2, dad at mom's position of 2 is 3, then 1, then 0
        self.assertIsNone(brother)

    def test_draws_no_random_numbers(self):
        with patch("pyevolve.perturbations.permutation.cycle.rand_randint") as draw:
            G1DListCrossoverICX(None, mom=self._genome([0, 1, 2, 3]), dad=self._genome([1, 3, 0, 2]), count=2)
        draw.assert_not_called()


class G1DListCrossoverCX2TestCase(TestCase):
    _genome = staticmethod(G1DListCrossoverICXTestCase._genome)

    @staticmethod
    def _staged(first, second, brother):
        """CX2 as Hussain et al. describe it, each child removing its own cities from both parents after a stage."""
        first, second, child = list(first), list(second), []
        while first:
            positions = {city: position for position, city in enumerate(first)}

            def move(city):
                return second[positions[city]]

            sister_part, brother_part, city = [], [], second[0]
            while True:
                sister_part.append(city)
                brother_part.append(move(move(city)))
                if brother_part[-1] == first[0]:
                    break
                city = move(brother_part[-1])
            part = brother_part if brother else sister_part
            child += part
            placed = set(part)
            first = [city for city in first if city not in placed]
            second = [city for city in second if city not in placed]
        return child

    def test_same_children_as_the_staged_description(self):
        import random
        rng = random.Random(11)
        for _ in range(300):
            size = rng.randint(1, 30)
            mom_list, dad_list = rng.sample(range(size), size), rng.sample(range(size), size)
            with self.subTest(mom=mom_list, dad=dad_list):
                sister, brother = G1DListCrossoverCX2(None, mom=self._genome(mom_list), dad=self._genome(dad_list),
                                                      count=2)
                self.assertEqual(sister.genomeList, self._staged(mom_list, dad_list, False))
                self.assertEqual(brother.genomeList, self._staged(mom_list, dad_list, True))

    def test_cycle_length_a_multiple_of_3(self):
        # the cycle 1 -> 2 -> 3 has three cities: the first stage gives the sister 2 and the brother 1,
        # so each child goes on with the parents without its own cities
        sister, brother = G1DListCrossoverCX2(None, mom=self._genome([1, 2, 3, 4, 5, 6]),
                                              dad=self._genome([2, 3, 1, 5, 6, 4]), count=2)
        self.assertEqual(sister.genomeList, [2, 3, 1, 5, 6, 4])
        self.assertEqual(brother.genomeList, [1, 2, 3, 4, 5, 6])

    def test_identical_parents_give_copies(self):
        tour = [4, 0, 3, 1, 2]
        sister, brother = G1DListCrossoverCX2(None, mom=self._genome(tour), dad=self._genome(tour), count=2)
        self.assertEqual(sister.genomeList, tour)
        self.assertEqual(brother.genomeList, tour)

    def test_count_1_builds_only_the_sister(self):
        sister, brother = G1DListCrossoverCX2(None, mom=self._genome([3, 4, 8, 2, 7, 1, 6, 5]),
                                              dad=self._genome([4, 2, 5, 1, 6, 8, 3, 7]), count=1)
        self.assertEqual(sister.genomeList, [4, 8, 6, 2, 5, 3, 1, 7])
        self.assertIsNone(brother)

    def test_draws_no_random_numbers(self):
        with patch("pyevolve.perturbations.permutation.cycle.rand_randint") as draw:
            G1DListCrossoverCX2(None, mom=self._genome([0, 1, 2, 3]), dad=self._genome([1, 3, 0, 2]), count=2)
        draw.assert_not_called()


class G1DListCrossoverUPMXTestCase(TestCase):
    _genome = staticmethod(G1DListCrossoverICXTestCase._genome)

    def _cross(self, draws, count=2, **params):
        mom, dad = self._genome([1, 2, 3, 4, 5, 6, 7, 8]), self._genome([3, 7, 5, 1, 6, 8, 2, 4])
        mom.setParams(**params)
        with patch("pyevolve.perturbations.permutation.mapping.rand_random", side_effect=draws):
            children = G1DListCrossoverUPMX(None, mom=mom, dad=dad, count=count)
        return [None if child is None else child.genomeList for child in children]

    def test_running_example(self):
        # Positions 1, 4 and 6 (draws below 1/3): mom's 2 and 5 are swapped into dad; 7 is already at position 6.
        draws = [0.5, 0.1, 0.5, 0.5, 0.1, 0.5, 0.1, 0.5]
        self.assertEqual(self._cross(draws), [[3, 2, 6, 1, 5, 8, 7, 4], [1, 7, 3, 4, 6, 5, 2, 8]])
        self.assertEqual(self._cross(draws, count=1), [[3, 2, 6, 1, 5, 8, 7, 4], None])

    def test_upmx_u_sets_the_probability(self):
        # A draw of 0.4 chooses a position with u = 0.5, not with the default 1/3.
        self.assertEqual(self._cross([0.4] * 8), [[3, 7, 5, 1, 6, 8, 2, 4], [1, 2, 3, 4, 5, 6, 7, 8]])
        self.assertEqual(self._cross([0.4] * 8, upmx_u=0.5), [[1, 2, 3, 4, 5, 6, 7, 8], [3, 7, 5, 1, 6, 8, 2, 4]])

    def test_upmx_u_must_be_a_probability(self):
        for u in (0, 1, -0.5, 1.5):
            with self.subTest(u=u), self.assertRaises(ValueError):
                self._cross([0.5] * 8, upmx_u=u)


class G1DListCrossoverPPXTestCase(TestCase):
    _genome = staticmethod(G1DListCrossoverICXTestCase._genome)

    def _cross(self, draws, count=2):
        mom, dad = self._genome([1, 2, 3, 4, 5, 6, 7, 8]), self._genome([3, 7, 5, 1, 6, 8, 2, 4])
        with patch("pyevolve.perturbations.permutation.order.rand_randint", side_effect=draws):
            children = G1DListCrossoverPPX(None, mom=mom, dad=dad, count=count)
        return [None if child is None else child.genomeList for child in children]

    def test_running_example(self):
        # Positions 2 to 4: the sister takes mom's 1 2, dad's next three 3 7 5, then mom's 4 6 8.
        self.assertEqual(self._cross([2, 4]), [[1, 2, 3, 7, 5, 4, 6, 8], [3, 7, 1, 2, 4, 5, 6, 8]])
        self.assertEqual(self._cross([4, 2], count=1), [[1, 2, 3, 7, 5, 4, 6, 8], None])

    def test_equal_positions_take_one_city_from_the_other_parent(self):
        self.assertEqual(self._cross([4, 4]), [[1, 2, 3, 4, 7, 5, 6, 8], [3, 7, 5, 1, 2, 6, 8, 4]])

    def test_all_positions_give_the_other_parent(self):
        self.assertEqual(self._cross([0, 7]), [[3, 7, 5, 1, 6, 8, 2, 4], [1, 2, 3, 4, 5, 6, 7, 8]])


class G1DListCrossoverUPPXTestCase(TestCase):
    _genome = staticmethod(G1DListCrossoverICXTestCase._genome)

    def _cross(self, draws, count=2, **params):
        mom, dad = self._genome([1, 2, 3, 4, 5, 6, 7, 8]), self._genome([3, 7, 5, 1, 6, 8, 2, 4])
        mom.setParams(**params)
        with patch("pyevolve.perturbations.permutation.order.rand_random", side_effect=draws):
            children = G1DListCrossoverUPPX(None, mom=mom, dad=dad, count=count)
        return [None if child is None else child.genomeList for child in children]

    def test_running_example(self):
        # Draws below 0.5 (own parent) at steps 0, 1, 4 and 6: the sister takes mom, mom, dad, dad, mom, dad, mom, dad.
        draws = [0.1, 0.1, 0.9, 0.9, 0.1, 0.9, 0.1, 0.9]
        self.assertEqual(self._cross(draws), [[1, 2, 3, 7, 4, 5, 6, 8], [3, 7, 1, 2, 5, 4, 6, 8]])
        self.assertEqual(self._cross(draws, count=1), [[1, 2, 3, 7, 4, 5, 6, 8], None])

    def test_uppx_u_sets_the_probability(self):
        # A draw of 0.6 takes the other parent with the default u = 0.5, the own parent with u = 0.7.
        self.assertEqual(self._cross([0.6] * 8), [[3, 7, 5, 1, 6, 8, 2, 4], [1, 2, 3, 4, 5, 6, 7, 8]])
        self.assertEqual(self._cross([0.6] * 8, uppx_u=0.7), [[1, 2, 3, 4, 5, 6, 7, 8], [3, 7, 5, 1, 6, 8, 2, 4]])

    def test_uppx_u_must_be_a_probability(self):
        for u in (0, 1, -0.5, 1.5):
            with self.subTest(u=u), self.assertRaises(ValueError):
                self._cross([0.5] * 8, uppx_u=u)


class G1DListCrossoverPBXTestCase(TestCase):
    _genome = staticmethod(G1DListCrossoverICXTestCase._genome)

    def _cross(self, traversal, swapped, count=2):
        mom, dad = self._genome([1, 2, 3, 4, 5, 6, 7, 8]), self._genome([3, 7, 5, 1, 6, 8, 2, 4])
        draws = [0.0 if city in swapped else 0.9 for city in traversal]
        with patch("pyevolve.perturbations.permutation.order.rand_sample", return_value=traversal), patch(
            "pyevolve.perturbations.permutation.order.rand_random", side_effect=draws
        ):
            children = G1DListCrossoverPBX(None, mom=mom, dad=dad, count=count)
        return [None if child is None else child.genomeList for child in children]

    def test_running_example(self):
        # The sister puts 2, 1 and 7 at their positions in dad, the others at theirs in mom.
        # 4 finds its position in mom taken by 1 and its position in dad by 8, so it fills the empty position 0.
        traversal = [5, 2, 8, 1, 6, 3, 7, 4]
        self.assertEqual(self._cross(traversal, {2, 1, 7}), [[4, 7, 3, 1, 5, 6, 2, 8], [1, 2, 5, 3, 6, 8, 7, 4]])
        self.assertEqual(self._cross(traversal, {2, 1, 7}, count=1), [[4, 7, 3, 1, 5, 6, 2, 8], None])

    def test_a_city_whose_position_is_taken_tries_the_other_parents(self):
        # 3 and 7 find their positions in dad taken by 1 and 2, so the sister puts them back at their positions in mom.
        traversal = [1, 2, 3, 4, 5, 6, 7, 8]
        self.assertEqual(self._cross(traversal, {3, 7}), [[1, 2, 3, 4, 5, 6, 7, 8], [5, 7, 3, 1, 6, 8, 2, 4]])

    def test_no_city_or_every_city_chosen_gives_the_parents(self):
        traversal = [5, 2, 8, 1, 6, 3, 7, 4]
        parents = [[1, 2, 3, 4, 5, 6, 7, 8], [3, 7, 5, 1, 6, 8, 2, 4]]
        self.assertEqual(self._cross(traversal, set()), parents)
        self.assertEqual(self._cross(traversal, set(traversal)), parents[::-1])

