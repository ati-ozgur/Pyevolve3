"""Permutation crossovers reproduce the worked examples of the papers and tutorials cited in the docs.

The crossover pages (docs/source/crossovers/) say which examples the code reproduces; these tests keep that true.
"""

import sys
from unittest import TestCase
from unittest.mock import patch

from pyevolve import Util
from pyevolve.perturbations import CrossoverG1DList, MutatorG1DListPermutations
from pyevolve.perturbations.permutation import cycle, edge, greedy, mapping, order, partition, subtour
from pyevolve.representations.G1DList import G1DList


def _genome(cities):
    genome = G1DList(len(cities))
    genome.genomeList = list(cities)
    return genome


def _cities(tour):
    """Cities as numbers: the integrity check sums them, so letters become their index in the alphabet."""
    return [ord(c.lower()) - ord("a") if isinstance(c, str) else c for c in tour]


def _cross(crossover, mom, dad, draws):
    """Return the (sister, brother) of ``crossover`` with its random draws fixed, both as lists of numbers."""
    with patch.object(sys.modules[crossover.__module__], "rand_randint", side_effect=draws):
        sister, brother = crossover(None, mom=_genome(_cities(mom)), dad=_genome(_cities(dad)), count=2)
    return sister.genomeList, brother.genomeList


def _pmx(mom, dad, c1, c2):
    return _cross(mapping.G1DListCrossoverPMX, mom, dad, [c1, c2])


class CXLiteratureTestCase(TestCase):
    """CX alternates the cycles, starting at position 0: the sister gets the first from mom, the next from dad, ..."""

    def test_apache_commons_math_cycle_crossover(self):
        p1, p2 = [8, 4, 7, 3, 6, 2, 5, 1, 9, 0], list(range(10))
        sister, brother = _cross(cycle.G1DListCrossoverCycle, p1, p2, [])
        self.assertEqual(sister, [8, 1, 2, 3, 4, 5, 6, 7, 9, 0])
        self.assertEqual(brother, [0, 4, 7, 3, 6, 2, 5, 1, 8, 9])

    def test_starkweather_1991_figure_6(self):
        # Two cycles; the figure's offspring takes the cycle through position 0 from Parent 2, so Parent 2 is mom.
        sister, _ = _cross(cycle.G1DListCrossoverCycle, "cfajhdigbe", "abcdefghij", [])
        self.assertEqual(sister, _cities("cbadefghij"))


class CX1LiteratureTestCase(TestCase):
    """CX1 exchanges the one cycle through a random position: the sister gets mom's cities on it, dad's elsewhere."""

    def test_cicirello_2023(self):
        # Any position of the cycle {0, 2, 4} gives the same children; Cicirello's c1 is our brother.
        p1, p2 = [0, 1, 2, 3, 4, 5], [2, 1, 4, 5, 0, 3]
        for start in (0, 2, 4):
            sister, brother = _cross(cycle.G1DListCrossoverCX1, p1, p2, [start])
            self.assertEqual(brother, [2, 1, 4, 3, 0, 5])
            self.assertEqual(sister, [0, 1, 2, 5, 4, 3])

    def test_starkweather_1991_figure_6(self):
        # The cycle starts at position 4 (counted from 1), the d of Parent 1.
        sister, _ = _cross(cycle.G1DListCrossoverCX1, "abcdefghij", "cfajhdigbe", [3])
        self.assertEqual(sister, _cities("cbadefghij"))

    def test_cx_random_cycle_parameter(self):
        mom, dad = _genome([0, 1, 2, 3, 4, 5]), _genome([2, 1, 4, 5, 0, 3])
        mom.setParams(cx_random_cycle=True)
        with patch.object(cycle, "rand_randint", side_effect=[0]):
            sister, brother = cycle.G1DListCrossoverCycle(None, mom=mom, dad=dad, count=2)
        self.assertEqual(sister.genomeList, [0, 1, 2, 5, 4, 3])
        self.assertEqual(brother.genomeList, [2, 1, 4, 3, 0, 5])


class ERXLiteratureTestCase(TestCase):
    def test_starkweather_1991_figure_1(self):
        # Every tie is broken as in the paper: rand_choice returns the paper's next city, which must be a candidate.
        expected = _cities("ajihdcfebg")
        steps = iter(expected[1:])

        def choose(candidates):
            city = next(steps)
            self.assertIn(city, candidates)
            return city

        with patch.object(edge, "rand_choice", side_effect=choose):
            sister, _ = edge.G1DListCrossoverEdge(
                None, mom=_genome(_cities("abcdefghij")), dad=_genome(_cities("cfajhdigbe")), count=1
            )
        self.assertEqual(sister.genomeList, expected)

    def _plain(self, mom, dad, steps):
        """The sister of ERX with ``erx_plain``; ``steps`` gives the next city at every choice, among the candidates."""
        steps = iter(steps)

        def choose(candidates):
            city = next(steps)
            self.assertIn(city, candidates)
            return city

        mom, dad = _genome(_cities(mom)), _genome(_cities(dad))
        mom.setParams(erx_plain=True)
        with patch.object(edge, "rand_choice", side_effect=choose):
            sister, _ = edge.G1DListCrossoverEdge(None, mom=mom, dad=dad, count=1)
        return sister.genomeList

    def test_chips_n_salsa_edge_recombination(self):
        # Cicirello's EdgeRecombination example: from 3, ties between 2 and 4, then 0 and 1, then 0 and 2.
        self.assertEqual(self._plain([3, 0, 2, 1, 4], [4, 3, 2, 1, 0], [4, 1, 0, 2]), [3, 4, 1, 0, 2])

    def test_wikipedia_plain_takes_c_after_f(self):
        # Wikipedia's example: after A B D F the plain version may take C (ERX takes E, the common edge E-F).
        sister = self._plain("ABCEFD", "CABDEF", _cities("BDFCE"))
        self.assertEqual(sister, _cities("ABDFCE"))


def _coins(size, positions):
    """The coin flips (one per position) that choose ``positions`` for OX2 and POS."""
    return [int(i in positions) for i in range(size)]


class OX2LiteratureTestCase(TestCase):
    """OX2: the sister is dad with the cities mom has at the chosen positions put in mom's order."""

    def test_starkweather_1991_figure_3(self):
        # Key positions 3, 4, 7 and 9 (counted from 1); Parent 2's order is imposed on Parent 1, so Parent 1 is dad.
        sister, _ = _cross(order.G1DListCrossoverOX2, "cfajhdigbe", "abcdefghij", _coins(10, {2, 3, 6, 8}))
        self.assertEqual(sister, _cities("ajcdefghib"))

    def test_cicirello_2023(self):
        # Cicirello's c1 is p1 rearranged into p2's order, so p1 is dad: c1 is our sister.
        p1, p2 = [1, 0, 3, 2, 5, 4, 7, 6], [6, 7, 4, 5, 2, 3, 0, 1]
        sister, brother = _cross(order.G1DListCrossoverOX2, p2, p1, _coins(8, {1, 2, 6, 7}))
        self.assertEqual(sister, [7, 4, 3, 2, 5, 0, 1, 6])
        self.assertEqual(brother, [0, 3, 4, 5, 2, 7, 6, 1])


class POSLiteratureTestCase(TestCase):
    """POS: the sister gets dad's cities at the chosen positions, the other positions in mom's order."""

    def test_starkweather_1991_figure_7(self):
        # Positions 2, 3, 6 and 9 (counted from 1) come from Parent 1, the rest in Parent 2's order: our brother.
        _, brother = _cross(order.G1DListCrossoverPOS, "abcdefghij", "cfajhdigbe", _coins(10, {1, 2, 5, 8}))
        self.assertEqual(brother, _cities("abcjhfdgie"))


class OXLiteratureTestCase(TestCase):
    """OX: the sister gets dad's segment, the rest in mom's cyclic order from the second cut point."""

    def test_starkweather_1991_figure_2(self):
        sister, _ = _cross(order.G1DListCrossoverOX, "abcdefghij", "cfajhdigbe", [2, 7])
        self.assertEqual(sister, _cities("fgajhdibce"))

    def test_apache_commons_math_ordered_crossover(self):
        # The Javadoc's p1 donates the segment (positions 3 to 7), so it is dad; its c1 is our sister.
        p1, p2 = [8, 4, 7, 3, 6, 2, 5, 1, 9, 0], list(range(10))
        sister, _ = _cross(order.G1DListCrossoverOX, p2, p1, [3, 8])
        self.assertEqual(sister, [0, 4, 7, 3, 6, 2, 5, 1, 8, 9])


class OXReadFromStartLiteratureTestCase(TestCase):
    """OX with ``ox_read_from_start``: the other parent is read from its start, not from the second cut point."""

    def test_cicirello_2023_and_chips_n_salsa(self):
        # p1 = 0 1 2 3 4 5 6 7 and p2 = 1 2 0 5 6 7 4 3 with the cross region at positions 2 to 4:
        # c1 = 6 7 2 3 4 1 0 5, our brother, and c2 = 4 7 0 5 6 1 2 3, our sister.
        mom, dad = _genome([0, 1, 2, 3, 4, 5, 6, 7]), _genome([1, 2, 0, 5, 6, 7, 4, 3])
        mom.setParams(ox_read_from_start=True)
        with patch.object(order, "rand_randint", side_effect=[2, 5]):
            sister, brother = order.G1DListCrossoverOX(None, mom=mom, dad=dad, count=2)
        self.assertEqual(brother.genomeList, [6, 7, 2, 3, 4, 1, 0, 5])
        self.assertEqual(sister.genomeList, [4, 7, 0, 5, 6, 1, 2, 3])


class OX6LiteratureTestCase(TestCase):
    def test_cicirello_2023_nwox(self):
        p1, p2 = [0, 1, 2, 3, 4, 5, 6, 7], [1, 2, 0, 5, 6, 7, 4, 3]
        sister, brother = _cross(order.G1DListCrossoverOX6, p1, p2, [2, 5])
        self.assertEqual(sister, [1, 0, 2, 3, 4, 5, 6, 7])
        self.assertEqual(brother, [1, 2, 0, 5, 6, 3, 4, 7])

    def test_rani_kumar_2014(self):
        # Rani and Kumar keep 3 4 5 at positions 2 to 4 and fill dad's other cities, 7 1 2 9 6 8, from the left.
        # They print 7 1 2 4 9 6 8 (the 4 not removed) and the child 7 1 3 4 5 2 4 9 8 (no 6).
        # Their mom is not given; any mom with 3 4 5 at positions 2 to 4 gives this sister.
        mom, dad = [1, 2, 3, 4, 5, 6, 7, 8, 9], [7, 1, 2, 4, 9, 3, 6, 8, 5]
        sister, _ = _cross(order.G1DListCrossoverOX6, mom, dad, [2, 5])
        self.assertEqual(sister, [7, 1, 3, 4, 5, 2, 9, 6, 8])


class CutCrossfillLiteratureTestCase(TestCase):
    def test_davis_1985_modified_crossover(self):
        sister, _ = _cross(order.G1DListCrossoverCutCrossfill, [3, 1, 2, 6, 4, 5], [4, 1, 6, 5, 2, 3], [2])
        self.assertEqual(sister, [3, 1, 4, 6, 5, 2])

    def test_eiben_2002_eight_queens(self):
        # Eiben, Introduction to EC II (EvoNet Summer School 2002), slide 18:
        # the second part is filled from the other parent "beginning after crossover point":
        # 1 3 5 | 2 6 4 7 8 and 8 7 6 | 5 4 3 2 1 give 1 3 5 4 2 8 7 6
        # and 8 7 6 2 4 1 3 5 (by default, scanning from the start as Davis does, 1 3 5 8 7 6 4 2 and 8 7 6 1 3 5 2 4).
        mom, dad = _genome([1, 3, 5, 2, 6, 4, 7, 8]), _genome([8, 7, 6, 5, 4, 3, 2, 1])
        for genome in (mom, dad):
            genome.setParams(cutcrossfill_after_cut=True)
        with patch.object(order, "rand_randint", side_effect=[3]):
            sister, brother = order.G1DListCrossoverCutCrossfill(None, mom=mom, dad=dad, count=2)
        self.assertEqual(sister.genomeList, [1, 3, 5, 4, 2, 8, 7, 6])
        self.assertEqual(brother.genomeList, [8, 7, 6, 2, 4, 1, 3, 5])
        davis = _cross(order.G1DListCrossoverCutCrossfill, [1, 3, 5, 2, 6, 4, 7, 8], [8, 7, 6, 5, 4, 3, 2, 1], [3])
        self.assertEqual(davis, ([1, 3, 5, 8, 7, 6, 4, 2], [8, 7, 6, 1, 3, 5, 2, 4]))


class PMXLiteratureTestCase(TestCase):
    def test_starkweather_1991_figure_4(self):
        sister, _ = _pmx("abcdefghij", "dijhagcebf", 2, 6)
        self.assertEqual(sister, _cities("hicdefjabg"))

    def test_starkweather_1991_figure_5(self):
        sister, _ = _pmx("abcdefghij", "cfajhdigbe", 2, 6)
        self.assertEqual(sister, _cities("ajcdefigbh"))

    def test_wikipedia(self):
        sister, _ = _pmx("ABCDEFGH", "CGEAFHBD", 3, 6)
        self.assertEqual(sister, _cities("CGHDEFBA"))

    def test_cicirello_2023_swaps(self):
        # Cicirello's c1 starts as p1 and swaps in p2's cross region, so it keeps p2's segment: our brother.
        p1, p2 = [0, 1, 2, 3, 4, 5, 6, 7], [1, 2, 0, 5, 6, 7, 4, 3]
        sister, brother = _pmx(p1, p2, 2, 5)
        self.assertEqual(brother, [2, 1, 0, 5, 6, 3, 4, 7])
        self.assertEqual(sister, [1, 0, 2, 3, 4, 7, 6, 5])


class IPMXLiteratureTestCase(TestCase):
    def test_sharma_2024(self):
        # Sharma, Chaudhary, Rathour and Mishra (2024): P1 = 1 2 | 3 4 5 6 | 7 8 and P2 = 2 7 | 5 8 4 1 | 6 3 give
        # O1 = 6 2 1 4 5 8 7 3 (P2's segment, sorted) and O2 = 2 7 3 4 5 6 1 8 (P1's); with mom = P1, O1 is the brother.
        mom, dad = _genome([1, 2, 3, 4, 5, 6, 7, 8]), _genome([2, 7, 5, 8, 4, 1, 6, 3])
        for genome in (mom, dad):
            genome.setParams(pmx_sorted_segment=True)
        with patch.object(mapping, "rand_randint", side_effect=[2, 6]):
            sister, brother = mapping.G1DListCrossoverPMX(None, mom=mom, dad=dad, count=2)
        self.assertEqual(brother.genomeList, [6, 2, 1, 4, 5, 8, 7, 3])
        self.assertEqual(sister.genomeList, [2, 7, 3, 4, 5, 6, 1, 8])
        # Plain PMX keeps the segments' order.
        plain = _pmx(mom.genomeList, dad.genomeList, 2, 6)
        self.assertEqual(plain, ([2, 7, 3, 4, 5, 6, 1, 8], [6, 2, 5, 8, 4, 1, 7, 3]))


class IGXLiteratureTestCase(TestCase):
    """IGX: the nearest of the current city's neighbours in both parents, with the visited cities removed."""

    # Ismkhan and Zamanifar (2012), figure 1, cities 1 to 8 (row and column 0 unused)
    DISTANCES = [
        [0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 12, 19, 31, 22, 17, 23, 12],
        [0, 12, 0, 15, 37, 21, 28, 35, 22],
        [0, 19, 15, 0, 50, 36, 35, 35, 21],
        [0, 31, 37, 50, 0, 20, 21, 37, 38],
        [0, 22, 21, 36, 20, 0, 25, 40, 33],
        [0, 17, 28, 35, 21, 25, 0, 16, 18],
        [0, 23, 35, 35, 37, 40, 16, 0, 14],
        [0, 12, 22, 21, 38, 33, 18, 14, 0],
    ]

    def test_ismkhan_zamanifar_2012_figure_3(self):
        # The father of figure 2 is our dad, the mother our mom; both children start at city 4 (mom[6], dad[0]).
        mom, dad = _genome([5, 1, 7, 3, 6, 2, 4, 8]), _genome([4, 5, 7, 3, 2, 1, 6, 8])
        mom.setParams(distance_matrix_list=self.DISTANCES)
        with patch.object(greedy, "rand_randint", side_effect=[6, 0]):
            sister, brother = greedy.G1DListCrossoverIGX(None, mom=mom, dad=dad, count=2)
        # The figure stops at 4 5 1 2; from 1, the father's 2 wins the tie with the mother's 8 (both 12).
        self.assertEqual(sister.genomeList[:4], [4, 5, 1, 2])
        # The rest: 3 (15), 7 (35, a tie with 6 that goes to dad's previous city), 8 (14), 6.
        self.assertEqual(sister.genomeList, [4, 5, 1, 2, 3, 7, 8, 6])
        self.assertEqual(brother.genomeList, sister.genomeList)


class GXVersionsLiteratureTestCase(TestCase):
    """The four-neighbour versions of GX, in the first steps of the example of Ismkhan and Zamanifar (2013)."""

    def test_ismkhan_zamanifar_2013_figure_3(self):
        # Figure 1 of the 2013 paper has the distances of figure 1 of the 2012 one.
        # The father is our dad, the mother our mom; the child starts at city 1 (mom[1]).
        # The four neighbours of 1 are 2, 6, 5 and 7, and 2 is the nearest (12), so every version goes to 2.
        # The neighbours of 2 are 3, 1, 6 and 4; the nearest, 1, is in the child.
        mom, dad = _genome([5, 1, 7, 3, 6, 2, 4, 8]), _genome([4, 5, 7, 3, 2, 1, 6, 8])
        for version in ("nearest", "neighbours", "sample", "very_greedy"):
            with self.subTest(version=version):
                mom.setParams(distance_matrix_list=IGXLiteratureTestCase.DISTANCES, gx_version=version)
                # the start position, then (for "nearest") a random city: index 4 of 5 8 7 3 6 4; the lowest later on
                draws = iter([1, 4] if version == "nearest" else [1])
                with patch.object(greedy, "rand_randint", side_effect=lambda a, b: next(draws, a)) as rand_mock:
                    sister, _ = greedy.G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=1)
                self.assertEqual(sister.genomeList[:2], [1, 2])
                self.assertEqual(sorted(sister.genomeList), list(range(1, 9)))
                if version == "nearest":
                    # GX [2] "selects next node randomly"
                    self.assertEqual(rand_mock.call_args_list[1].args, (0, 5))
                    self.assertEqual(sister.genomeList[2], 6)
                else:
                    # GX [3][4], GX [5] and VGX consider the other three neighbours: 3 (15) is the nearest
                    self.assertEqual(sister.genomeList[2], 3)


class UHXLiteratureTestCase(TestCase):
    """UHX: four pointers walk the parents from the start, and only the pointers on the nearest pointed city move on."""

    # Vahdati et al. (2009), table I: an asymmetric distance matrix, cities 1 to 8 (row and column 0 unused; row = from)
    DISTANCES = [
        [0] * 9,
        [0, 0, 14, 68, 75, 25, 46, 55, 80],
        [0, 25, 0, 45, 87, 37, 70, 95, 20],
        [0, 71, 45, 0, 50, 65, 82, 63, 74],
        [0, 75, 65, 47, 0, 27, 43, 57, 68],
        [0, 35, 24, 65, 27, 0, 56, 44, 71],
        [0, 23, 70, 82, 48, 56, 0, 25, 90],
        [0, 17, 95, 63, 57, 44, 25, 0, 34],
        [0, 54, 20, 74, 68, 71, 90, 71, 0],
    ]

    def test_vahdati_2009_figure_5(self):
        # Parent A (figure 2) is our mom, parent B our dad; child A starts at city 1 (mom[1]).
        mom, dad = _genome([7, 1, 2, 8, 6, 3, 5, 4]), _genome([3, 1, 5, 6, 2, 7, 4, 8])
        mom.setParams(distance_matrix_list=self.DISTANCES)
        # From 1 the pointers show 2, 7, 5 and 3: 2 (14); from 2: 8 (20), 7, 5, 3; from 8:
        # 6 (90), 7 (71), 5 (71), 3 (74), a tie between 7 and 5 that the paper settles for 7 (draw 0); from 7: 6 (25);
        # from 6: 3 (82), 4 (48), 5 (56), 3: 4; from 4: 3 (47), 5 (27), 5, 3: 5; then 3.
        with patch.object(greedy, "rand_randint", side_effect=[1, 0]) as rand_mock:
            sister, _ = greedy.G1DListCrossoverUHX(None, mom=mom, dad=dad, count=1)
        self.assertEqual(sister.genomeList, [1, 2, 8, 7, 6, 4, 5, 3])
        self.assertEqual([call.args for call in rand_mock.call_args_list], [(0, 7), (0, 1)])
        # Figure 5 prints the same tour backwards: CHILD_A 3 5 4 6 7 8 2 1.
        self.assertEqual(sister.genomeList[::-1], [3, 5, 4, 6, 7, 8, 2, 1])
        # The other side of the tie: 5; mom's left pointer still shows 7 (44), nearer than 6 (56)
        # and 3 (65), although 4 (27) is nearer still: it lies beyond 7, where no pointer has got yet; then 6, 4 and 3.
        with patch.object(greedy, "rand_randint", side_effect=[1, 1]):
            sister, _ = greedy.G1DListCrossoverUHX(None, mom=mom, dad=dad, count=1)
        self.assertEqual(sister.genomeList, [1, 2, 8, 5, 7, 6, 4, 3])


class SCXLiteratureTestCase(TestCase):
    """SCX: the cheaper of each parent's first unvisited city after the current one."""

    # Ahmed (2020), table I: an asymmetric cost matrix, cities 1 to 9 (row and column 0 unused; row = from)
    COSTS = [
        [0] * 10,
        [0, 999, 7, 15, 9, 10, 6, 8, 9, 10],
        [0, 11, 999, 8, 7, 11, 3, 6, 4, 3],
        [0, 15, 5, 999, 16, 12, 5, 8, 13, 4],
        [0, 2, 5, 11, 999, 9, 13, 14, 4, 2],
        [0, 8, 6, 3, 5, 999, 6, 7, 10, 9],
        [0, 6, 13, 8, 11, 5, 999, 5, 4, 5],
        [0, 5, 15, 3, 7, 12, 6, 999, 8, 9],
        [0, 9, 3, 9, 14, 3, 11, 8, 999, 10],
        [0, 11, 16, 3, 9, 10, 7, 9, 10, 999],
    ]

    def test_ahmed_2020_example(self):
        # P1 is our mom and P2 our dad; both start with city 1, so both children are the paper's offspring.
        mom, dad = _genome([1, 2, 3, 4, 6, 9, 5, 7, 8]), _genome([1, 3, 5, 7, 8, 9, 4, 2, 6])
        mom.setParams(distance_matrix_list=self.COSTS)
        sister, brother = greedy.G1DListCrossoverSequentialConstructive(None, mom=mom, dad=dad, count=2)
        self.assertEqual(sister.genomeList, [1, 2, 6, 9, 4, 5, 7, 8, 3])  # cost 72
        self.assertEqual(brother.genomeList, sister.genomeList)

    # Ahmed (2010), table 1: an asymmetric cost matrix, cities 1 to 7 (row and column 0 unused; row = from)
    COSTS_2010 = [
        [0] * 8,
        [0, 999, 75, 99, 9, 35, 63, 8],
        [0, 51, 999, 86, 46, 88, 29, 20],
        [0, 100, 5, 999, 16, 28, 35, 28],
        [0, 20, 45, 11, 999, 59, 53, 49],
        [0, 86, 63, 33, 65, 999, 76, 72],
        [0, 36, 53, 89, 31, 21, 999, 52],
        [0, 58, 31, 43, 67, 52, 60, 999],
    ]

    def _cross_2010(self, **params):
        mom, dad = _genome([1, 5, 7, 3, 6, 4, 2]), _genome([1, 6, 2, 4, 3, 5, 7])
        mom.setParams(distance_matrix_list=self.COSTS_2010, **params)
        sister, _ = greedy.G1DListCrossoverSequentialConstructive(None, mom=mom, dad=dad, count=2)
        return sister.genomeList

    def test_ahmed_2010_example_with_scx_lowest_city(self):
        # A parent with no unvisited city after the current one offers the lowest-numbered unvisited city.
        self.assertEqual(self._cross_2010(scx_lowest_city=True), [1, 5, 7, 2, 4, 3, 6])  # value 266

    def test_ahmed_2010_example_with_the_default_rule(self):
        # From 7, P2 offers its first unvisited city, 6 (60), instead of 2, so P1's 3 (43) wins: the child is P1 (312).
        self.assertEqual(self._cross_2010(), [1, 5, 7, 3, 6, 4, 2])


class CSOXLiteratureTestCase(TestCase):
    """CSOX: two OX children for each of the three sub-tours [0, r1), [r1, r2), [r2, n)."""

    def test_toathom_champrasert_2022_figure_2(self):
        # Cut points 2 and 5: sub-tours (a) [2, 5), (b) [0, 2), (c) [5, 9); offspring O1 to O6 of figure 2.
        children = subtour._csox_children([3, 5, 8, 2, 1, 9, 4, 6, 7], [8, 1, 5, 7, 3, 4, 6, 2, 9], 2, 5)
        self.assertEqual(children, [
            [7, 3, 8, 2, 1, 4, 6, 9, 5], [2, 1, 5, 7, 3, 9, 4, 6, 8],
            [3, 5, 7, 4, 6, 2, 9, 8, 1], [8, 1, 2, 9, 4, 6, 7, 3, 5],
            [8, 1, 5, 3, 2, 9, 4, 6, 7], [3, 5, 8, 1, 7, 4, 6, 2, 9],
        ])

    def test_the_crossover_keeps_the_two_shortest(self):
        # Unit costs except a free edge 7-3: O1, O2 and O4 have it and tie, and a tie keeps the paper's order.
        mom, dad = _genome([3, 5, 8, 2, 1, 9, 4, 6, 7]), _genome([8, 1, 5, 7, 3, 4, 6, 2, 9])
        costs = [[0 if a == b else 1 for b in range(10)] for a in range(10)]
        costs[7][3] = costs[3][7] = 0
        mom.setParams(distance_matrix_list=costs)
        with patch.object(subtour, "rand_randint", side_effect=[5, 2]):
            sister, brother = subtour.G1DListCrossoverCSOX(None, mom=mom, dad=dad, count=2)
        self.assertEqual(sister.genomeList, [7, 3, 8, 2, 1, 4, 6, 9, 5])
        self.assertEqual(brother.genomeList, [2, 1, 5, 7, 3, 9, 4, 6, 8])


class EPMXLiteratureTestCase(TestCase):
    """EPMX: one parent's match region, then the other's crossover region with the unshared cities paired in order."""

    def test_zhou_2008_example_3(self):
        # A = 1234567891 and B = 1428956371 (closed tours: the last 1 is the return to the start), cut after 5 cities.
        # Identical cities 1, 2, 4; the rest pair in order, 3 <-> 8 and 5 <-> 9: A'' = 12345|96871, B'' = 14289|67351.
        a, b = [1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 4, 2, 8, 9, 5, 6, 3, 7]
        sister, brother = _cross(mapping.G1DListCrossoverEPMX, a, b, [5])
        self.assertEqual(sister, [1, 2, 3, 4, 5, 9, 6, 8, 7])
        self.assertEqual(brother, [1, 4, 2, 8, 9, 6, 7, 3, 5])


class HXLiteratureTestCase(TestCase):
    """HX: the first half of one parent, the other cities in the other parent's order."""

    def test_osaba_2013(self):
        # P = (1 2 3 4 | 5 6 7 8) and M = (2 4 6 8 | 7 5 3 1) give P = (1 2 3 4 | 6 8 7 5) and M = (2 4 6 8 | 1 3 5 7).
        sister, brother = _cross(order.G1DListCrossoverHX, [1, 2, 3, 4, 5, 6, 7, 8], [2, 4, 6, 8, 7, 5, 3, 1], [])
        self.assertEqual(sister, [1, 2, 3, 4, 6, 8, 7, 5])
        self.assertEqual(brother, [2, 4, 6, 8, 1, 3, 5, 7])


class TPXLiteratureTestCase(TestCase):
    """TPX: one parent outside the cut points, the cities between them in the other parent's order."""

    def test_murata_ishibuchi_tanaka_1996_figure_1b(self):
        # Two-point crossover, version I: A B | C D E F | G H keeps A B and G H; C D E F in Parent 2's order, E D C F.
        sister, _ = _cross(order.G1DListCrossoverTPX, "abcdefgh", "ehadbcgf", [2, 6])
        self.assertEqual(sister, _cities("abedcfgh"))



class MPXLiteratureTestCase(TestCase):
    """MPX: a segment of the donor at the front of the child, the other cities in the receiver's order."""

    def test_larranaga_1999(self):
        # (1 2 3 4 5 6 7 8) and (2 4 6 8 7 5 3 1) with the substring (3 4 5) give (3 4 5 2 6 8 7 1).
        # The draws are the length 3 and the start 2; on 8 cities the code itself always takes 4 cities (n / 2).
        sister, _ = _cross(order.G1DListCrossoverMPX, [1, 2, 3, 4, 5, 6, 7, 8], [2, 4, 6, 8, 7, 5, 3, 1], [3, 2])
        self.assertEqual(sister, [3, 4, 5, 2, 6, 8, 7, 1])


class CSRXLiteratureTestCase(TestCase):
    """CSRX: one parent's first cities, then the other parent's cycle from the last copied city, forward or reversed."""

    @staticmethod
    def _octagon():
        # cities 0..7 on a circle, so 0 1 2 ... 7 is the shortest tour
        import math
        points = [(math.cos(2 * math.pi * i / 8), math.sin(2 * math.pi * i / 8)) for i in range(8)]
        return [[math.dist(a, b) for b in points] for a in points]

    def test_uray_wintersteller_huber_2023_figure_1(self):
        # CSX: pi1 = 0 1 2 3 4 5 7 6 and pi2 = 4 3 1 2 0 7 6 5 split after 4 cities give pi3 = 0 1 2 3 7 6 5 4.
        child = subtour._csx_child([0, 1, 2, 3, 4, 5, 7, 6], [4, 3, 1, 2, 0, 7, 6, 5], 4)
        self.assertEqual(child, [0, 1, 2, 3, 7, 6, 5, 4])

    def test_uray_wintersteller_huber_2023_figure_2(self):
        # pi1 = 0 1 2 3 4 5 6 7 and pi2 = 4 3 2 1 0 7 6 5 (pi1 reversed and shifted):
        # CSX with pi2 gives pi3 = 0 1 2 3 7 6 5 4, with pi2 reversed pi4 = 0 1 2 3 4 5 6 7;
        # CSRX keeps the fitter pi4, which restores pi1.
        pi1, pi2 = [0, 1, 2, 3, 4, 5, 6, 7], [4, 3, 2, 1, 0, 7, 6, 5]
        self.assertEqual(subtour._csx_child(pi1, pi2, 4), [0, 1, 2, 3, 7, 6, 5, 4])
        self.assertEqual(subtour._csx_child(pi1, pi2[::-1], 4), pi1)
        mom, dad = _genome(pi1), _genome(pi2)
        for genome in (mom, dad):
            genome.setParams(distance_matrix_list=self._octagon())
        with patch.object(subtour, "rand_randint", side_effect=[4]):
            sister, _ = subtour.G1DListCrossoverCSRX(None, mom=mom, dad=dad, count=2)
        self.assertEqual(sister.genomeList, pi1)


class PropMCLiteratureTestCase(TestCase):
    """PropMC: the PMX child and the OX child that keep dad's segment, with the same cut points."""

    def test_kumar_gopal_kumar_2013(self):
        # Parent1 4 3 6 2 5 1 9 7 8 and Parent2 6 4 7 1 5 2 9 8 3 with crossover sites 2 and 6:
        # PMX Child1 4 3 7 1 5 2 9 6 8 and OX Child1 3 6 7 1 5 2 9 8 4,
        # which are the children of the proposed crossover.
        sister, brother = _cross(mapping.G1DListCrossoverPropMC, [4, 3, 6, 2, 5, 1, 9, 7, 8],
                                 [6, 4, 7, 1, 5, 2, 9, 8, 3], [2, 6])
        self.assertEqual(sister, [4, 3, 7, 1, 5, 2, 9, 6, 8])
        self.assertEqual(brother, [3, 6, 7, 1, 5, 2, 9, 8, 4])

    def test_children_are_pmx_and_ox_children(self):
        # the paper's other children: PMX Child2 7 4 6 2 5 1 9 8 3
        # and OX Child2 4 7 6 2 5 1 9 8 3 come with the parents swapped,
        # and PMX's / OX's own children with the same cut points are the four of the paper
        p1, p2 = [4, 3, 6, 2, 5, 1, 9, 7, 8], [6, 4, 7, 1, 5, 2, 9, 8, 3]
        self.assertEqual(_pmx(p1, p2, 2, 6), ([7, 4, 6, 2, 5, 1, 9, 8, 3], [4, 3, 7, 1, 5, 2, 9, 6, 8]))
        self.assertEqual(_cross(order.G1DListCrossoverOX, p1, p2, [2, 6]),
                         ([3, 6, 7, 1, 5, 2, 9, 8, 4], [4, 7, 6, 2, 5, 1, 9, 8, 3]))
        self.assertEqual(_cross(mapping.G1DListCrossoverPropMC, p2, p1, [2, 6]),
                         ([7, 4, 6, 2, 5, 1, 9, 8, 3], [4, 7, 6, 2, 5, 1, 9, 8, 3]))


class ICXLiteratureTestCase(TestCase):
    """ICX of Hussain, Muhammad and Sajid (2018): the CX cycles, each listed in the order it is followed."""

    def test_hussain_2018_one_stage(self):
        # P1 = 3 4 8 2 7 1 6 5 and P2 = 4 2 5 1 6 8 3 7 give O1 = 4 2 1 8 5 7 6 3 and O2 = 3 6 7 5 8 1 2 4 (Figure 2).
        sister, brother = _cross(cycle.G1DListCrossoverICX, [3, 4, 8, 2, 7, 1, 6, 5], [4, 2, 5, 1, 6, 8, 3, 7], [])
        self.assertEqual(sister, [4, 2, 1, 8, 5, 7, 6, 3])
        self.assertEqual(brother, [3, 6, 7, 5, 8, 1, 2, 4])

    def test_hussain_2018_two_stages(self):
        # P1 = 1 2 3 4 5 6 7 8 and P2 = 6 8 4 3 1 2 5 7:
        # stage one gives 6 2 8 7 5 1, stage two on what is left (3 4 and 4 3) gives 4 3, so O1 = 6 2 8 7 5 1 4 3;
        # O2 = 1 5 7 8 2 6 3 4 (Figure 3).
        sister, brother = _cross(cycle.G1DListCrossoverICX, [1, 2, 3, 4, 5, 6, 7, 8], [6, 8, 4, 3, 1, 2, 5, 7], [])
        self.assertEqual(sister, [6, 2, 8, 7, 5, 1, 4, 3])
        self.assertEqual(brother, [1, 5, 7, 8, 2, 6, 3, 4])


class CX2LiteratureTestCase(TestCase):
    """CX2 of Hussain et al. (2017), also restated by Hussain, Muhammad and Sajid (2018) and Sharma et al. (2024)."""

    def test_hussain_2017_case_1(self):
        # P1 = 3 4 8 2 7 1 6 5 and P2 = 4 2 5 1 6 8 3 7 give O1 = 4 8 6 2 5 3 1 7 and O2 = 1 7 4 8 6 2 5 3 (one cycle).
        sister, brother = _cross(cycle.G1DListCrossoverCX2, [3, 4, 8, 2, 7, 1, 6, 5], [4, 2, 5, 1, 6, 8, 3, 7], [])
        self.assertEqual(sister, [4, 8, 6, 2, 5, 3, 1, 7])
        self.assertEqual(brother, [1, 7, 4, 8, 6, 2, 5, 3])

    def test_hussain_2017_case_2(self):
        # P1 = 1 2 3 4 5 6 7 8 and P2 = 2 7 5 8 4 1 6 3:
        # the first cycle gives 2 1 6 7 and 6 7 2 1, what is left (3 4 5 8 and 5 8 4 3) gives 5 3 8 4 and 8 4 5 3,
        # so O1 = 2 1 6 7 5 3 8 4 and O2 = 6 7 2 1 8 4 5 3.
        sister, brother = _cross(cycle.G1DListCrossoverCX2, [1, 2, 3, 4, 5, 6, 7, 8], [2, 7, 5, 8, 4, 1, 6, 3], [])
        self.assertEqual(sister, [2, 1, 6, 7, 5, 3, 8, 4])
        self.assertEqual(brother, [6, 7, 2, 1, 8, 4, 5, 3])


def _upmx(mom, dad, positions):
    """The (sister, brother) of UPMX with the default u = 1/3 and ``positions`` chosen (0 draws below u, 0.5 above)."""
    draws = [0.0 if k in positions else 0.5 for k in range(len(mom))]
    with patch.object(mapping, "rand_random", side_effect=draws):
        sister, brother = mapping.G1DListCrossoverUPMX(None, mom=_genome(mom), dad=_genome(dad), count=2)
    return sister.genomeList, brother.genomeList


class UPMXLiteratureTestCase(TestCase):
    """UPMX: the sister is dad with mom's city swapped into place at every chosen position."""

    def test_cicirello_smith_2000(self):
        # Chromosomes 5 2 3 4 1 6 and 1 4 6 2 5 3, crossed at points 1 and 3 (counted from 1):
        # they give 1 2 6 4 5 3, our brother (mom with dad's cities at the points), and 5 4 3 2 1 6.
        sister, brother = _upmx([5, 2, 3, 4, 1, 6], [1, 4, 6, 2, 5, 3], {0, 2})
        self.assertEqual(brother, [1, 2, 6, 4, 5, 3])
        self.assertEqual(sister, [5, 4, 3, 2, 1, 6])

    def test_chips_n_salsa_uniform_partially_matched_crossover(self):
        # p1 = 7 6 5 4 3 2 1 0 and p2 = 1 2 0 5 6 4 7 3 with cross sites 3, 1 and 6 (in any order):
        # c1 = 1 2 4 5 3 6 7 0, our brother, and c2 = 7 6 0 4 2 5 1 3, our sister.
        sister, brother = _upmx([7, 6, 5, 4, 3, 2, 1, 0], [1, 2, 0, 5, 6, 4, 7, 3], {1, 3, 6})
        self.assertEqual(brother, [1, 2, 4, 5, 3, 6, 7, 0])
        self.assertEqual(sister, [7, 6, 0, 4, 2, 5, 1, 3])


class PPXLiteratureTestCase(TestCase):
    """PPX, two-point: mom's cities, then dad's from the first to the second drawn position, then mom's again."""

    def test_cicirello_2023_and_chips_n_salsa(self):
        # p1 = 7 6 5 4 3 2 1 0 and p2 = 0 1 2 3 4 5 6 7 with i = 3 and j = 5:
        # c1 = 7 6 5 0 1 2 4 3, our sister, and c2 = 0 1 2 7 6 5 3 4, our brother.
        for draws in ([3, 5], [5, 3]):
            sister, brother = _cross(order.G1DListCrossoverPPX, [7, 6, 5, 4, 3, 2, 1, 0], list(range(8)), draws)
            self.assertEqual(sister, [7, 6, 5, 0, 1, 2, 4, 3])
            self.assertEqual(brother, [0, 1, 2, 7, 6, 5, 3, 4])


    def test_bierwirth_1996_figure_4(self):
        # Job numbers repeat once per operation: the k-th occurrence of job j becomes city 10 * j + k.
        # Parent 1 3 2 2 2 3 1 1 1 3, parent 2 1 1 3 2 2 1 2 3 3 and the vector 1 1 2 2 2 2 1 1 1 (steps 2 to 5):
        # the offspring is 3 2 1 1 2 1 2 3 3.
        def operations(jobs):
            return [10 * job + jobs[:k + 1].count(job) for k, job in enumerate(jobs)]

        mom, dad = operations([3, 2, 2, 2, 3, 1, 1, 1, 3]), operations([1, 1, 3, 2, 2, 1, 2, 3, 3])
        sister, _ = _cross(order.G1DListCrossoverPPX, mom, dad, [2, 5])
        self.assertEqual([city // 10 for city in sister], [3, 2, 1, 1, 2, 1, 2, 3, 3])


def _uppx(mom, dad, own_steps, count=2):
    """The children of UPPX as lists of numbers, with u = 0.5 and the child's own parent at ``own_steps``."""
    draws = [0.0 if k in own_steps else 0.9 for k in range(len(mom))]
    with patch.object(order, "rand_random", side_effect=draws):
        children = order.G1DListCrossoverUPPX(None, mom=_genome(_cities(mom)), dad=_genome(_cities(dad)), count=count)
    return [None if child is None else child.genomeList for child in children]


class UPPXLiteratureTestCase(TestCase):
    """UPPX: at each step a child appends the first city it does not have yet of its own parent or of the other."""

    def test_cicirello_2023_and_chips_n_salsa(self):
        # p1 = 7 6 5 4 3 2 1 0 and p2 = 0 1 2 3 4 5 6 7 with the array 0 1 0 0 0 1 0 1 (1: the child's own parent):
        # c1 = 0 7 1 2 3 6 4 5, our sister, and c2 = 7 0 6 5 4 1 3 2, our brother.
        sister, brother = _uppx([7, 6, 5, 4, 3, 2, 1, 0], list(range(8)), {1, 5, 7})
        self.assertEqual(sister, [0, 7, 1, 2, 3, 6, 4, 5])
        self.assertEqual(brother, [7, 0, 6, 5, 4, 1, 3, 2])

    def test_chen_1999_figure_2(self):
        # Parent 1 b a c e f d, Parent 2 a b c d e f and the mask 0 1 1 0 1 0 (0: Parent 1) give b a c e d f.
        sister, _ = _uppx("bacefd", "abcdef", {0, 3, 5}, count=1)
        self.assertEqual(sister, _cities("bacedf"))


def _pbx(mom, dad, traversal, swapped):
    """The children of PBX as lists of numbers, with the cities in the order ``traversal`` and ``swapped`` chosen."""
    traversal, swapped = _cities(traversal), set(_cities(swapped))
    draws = [0.0 if city in swapped else 0.9 for city in traversal]
    parents = {"mom": _genome(_cities(mom)), "dad": _genome(_cities(dad))}
    sample = patch.object(order, "rand_sample", return_value=traversal)
    with sample, patch.object(order, "rand_random", side_effect=draws):
        sister, brother = order.G1DListCrossoverPBX(None, count=2, **parents)
    return sister.genomeList, brother.genomeList


class PBXLiteratureTestCase(TestCase):
    """PBX: a chosen city goes to its position in the other parent, the others stay, and collisions are placed last."""

    def test_barecke_detyniecki_2007_figure_1(self):
        # P1 = 1 3 4 2 5 and P2 = 4 1 2 3 5, the list shuffled to 3 1 5 2 4 with 3, 1 and 4 selected:
        # child A = 4 1 2 3 5, our sister, and child B = 1 3 2 4 5, our brother.
        sister, brother = _pbx([1, 3, 4, 2, 5], [4, 1, 2, 3, 5], [3, 1, 5, 2, 4], [3, 1, 4])
        self.assertEqual(sister, [4, 1, 2, 3, 5])
        self.assertEqual(brother, [1, 3, 2, 4, 5])

    def test_chips_n_salsa_position_based_crossover(self):
        # p1 = 2 5 1 4 3 0 and p2 = 5 4 3 2 1 0, the elements in the order 3 5 0 2 1 4 with 5 and 1 chosen:
        # c1 = 5 2 1 4 3 0, our sister, and c2 = 4 5 3 2 1 0, our brother.
        sister, brother = _pbx([2, 5, 1, 4, 3, 0], [5, 4, 3, 2, 1, 0], [3, 5, 0, 2, 1, 4], [5, 1])
        self.assertEqual(sister, [5, 2, 1, 4, 3, 0])
        self.assertEqual(brother, [4, 5, 3, 2, 1, 0])


def _dpx(start, near):
    """The DPX sister of the parents of Freisleben and Merz (1996), Fig. 2, from fragment end ``start``.

    The papers give no coordinates, only which city is nearest; ``near`` lists the pairs of cities at distance 1, all other pairs are at distance 100.
    """  # noqa: E501
    distances = [[100] * 10 for _ in range(10)]
    for a, b in near:
        distances[a][b] = distances[b][a] = 1
    mom, dad = _genome([5, 3, 9, 1, 2, 8, 0, 6, 7, 4]), _genome([1, 2, 5, 3, 9, 4, 8, 6, 0, 7])
    mom.setParams(distance_matrix_list=distances)
    # the fragments of mom are 5 3 9 - 1 2 - 8 - 0 6 - 7 - 4, so the fragment ends are 5 9 1 2 8 0 6 7 4
    with patch.object(greedy, "rand_randint", return_value=[5, 9, 1, 2, 8, 0, 6, 7, 4].index(start)):
        sister, _ = greedy.G1DListCrossoverDPX(None, mom=mom, dad=dad, count=1)
    return sister.genomeList


class DPXLiteratureTestCase(TestCase):
    """DPX keeps the shared edges and joins the fragments by the nearest fragment end not linked to it in a parent."""

    def test_freisleben_merz_1996_figure_2(self):
        # From city 6: 0 is joined to 5 (8 and 7 are its neighbours in the parents),
        # then 9 to 8 (of 2, 8, 7), and so on.
        self.assertEqual(_dpx(6, [(0, 5), (9, 8), (8, 7)]), [6, 0, 5, 3, 9, 8, 7, 2, 1, 4])

    def test_merz_freisleben_2001_closing_edge_from_a_parent(self):
        # Edges (2, 0), (6, 4), (7, 8), (7, 9) and (1, 8) are inserted, and the closing edge (4, 5) is one of parent A:
        # the one-pass DPX keeps it, so the child is at distance 5 from parent A and 6 from parent B.
        self.assertEqual(_dpx(5, [(9, 7), (7, 8), (2, 0)]), [5, 3, 9, 7, 8, 1, 2, 0, 6, 4])

    def test_every_join_in_a_parent(self):
        # From 4 only 8 is left, and (4, 8) is an edge of parent 2: it is taken anyway.
        self.assertEqual(_dpx(7, [(7, 9), (5, 6), (0, 1)]), [7, 9, 3, 5, 6, 0, 1, 2, 4, 8])


def _gsx(first, second, start, version, rest=None):
    """The GSX sister of parent ``first`` and parent ``second`` from city ``start``, as letters, read from its first letter.

    ``rest`` is the random order GSX-0 gives the remaining cities.
    """  # noqa: E501
    mom, dad = _genome(_cities(first)), _genome(_cities(second))
    mom.setParams(gsx_version=version)

    def fixed_order(cities):
        cities[:] = _cities(rest or "")

    shuffle = patch.object(subtour, "rand_shuffle", side_effect=fixed_order)
    with shuffle, patch.object(subtour, "rand_randint", return_value=first.index(start)):
        sister, _ = subtour.G1DListCrossoverGSX(None, mom=mom, dad=dad, count=1)
    return "".join(chr(ord("A") + city) for city in sister.genomeList)


def _from(tour, city):
    """The closed tour ``tour`` read from ``city``."""
    return tour[tour.index(city):] + tour[:tour.index(city)]


class GSXLiteratureTestCase(TestCase):
    """GSX grows the child from a random city with mom to the right and dad to the left; the rest follow dad."""

    # Figures 1 to 3 of Nguyen, Yoshihara, Yamamori and Yasunaga (2002), crossover city B
    PARENT_1, PARENT_2 = "DCIBAHGEFKLMNOJ", "GFLOMKNEDJICBHA"

    def test_nguyen_2002_figure_1_gsx0(self):
        # Both parents add cities until dad's E is already in the child: D J I C B A H G E F, the rest at random.
        child = _gsx(self.PARENT_1, self.PARENT_2, "B", 0, rest="LNMKO")
        self.assertEqual(_from(child, "M"), "MKODJICBAHGEFLN")

    def test_nguyen_2002_figure_2_gsx1(self):
        # The rest in the order dad goes on to the left after E: N K M O L.
        self.assertEqual(_from(_gsx(self.PARENT_1, self.PARENT_2, "B", 1), "M"), "MKNDJICBAHGEFLO")

    def test_nguyen_2002_figure_3_gsx2(self):
        # B A H G of parent 1 and B H A G of parent 2 are exchangeable: it stops after G, and dad goes on from J.
        self.assertEqual(_from(_gsx(self.PARENT_1, self.PARENT_2, "B", 2), "K"), "KNEDJICBAHGFLOM")

    def test_sengoku_yoshihara_1998_figure_3(self):
        # ga = D H B A C F G E and gb = B C D G H F E A, town C, child H B A C D G and then E, F at random.
        # The paper grows ga to the left and gb to the right; with both parents reversed GSX grows them the same way.
        child = _gsx("DHBACFGE"[::-1], "BCDGHFEA"[::-1], "C", 0, rest="EF")
        self.assertEqual(_from(child[::-1], "H"), "HBACDGFE")

    def test_nguyen_2002_reversed_subtour(self):
        # Parent 1 has A B C and parent 2 C B A, crossover city B:
        # GSX-1 stops after B C, as parent 2's C is taken, and the rest follow parent 2,
        # so the child is mostly parent 2; GSX-2 reads parent 2 to the right.
        self.assertEqual(_gsx("ABCDEFG", "GFEDCBA", "B", 1), "AGFEDBC")
        self.assertEqual(_from(_gsx("ABCDEFG", "GFEDCBA", "B", 2), "A"), "ABCDEFG")


class SokeBingul2004LiteratureTestCase(TestCase):
    """The six crossovers of Söke and Bingül (2004), on their parents: father (Baba) 1-10, mother (Anne) as below.

    The paper builds one child from the father and the mother; under their names: OBX is CutCrossfill, CX is CX (and CX1 from position 0), LX is OX6, PMX is PMX, UX is OX2 and SJX is MPX with ``mpx_sjx``.
    """  # noqa: E501

    FATHER, MOTHER = list(range(1, 11)), [9, 10, 1, 3, 2, 4, 6, 8, 7, 5]

    def test_figure_1_obx_is_cutcrossfill(self):
        # Cut point 4: the father's first genes 1 2 3 4, then the mother's other genes in her order.
        sister, _ = _cross(order.G1DListCrossoverCutCrossfill, self.FATHER, self.MOTHER, [4])
        self.assertEqual(sister, [1, 2, 3, 4, 9, 10, 6, 8, 7, 5])

    def test_figure_2_cx(self):
        # The cycle from the father's first gene takes 1, 9, 7, 6, 4, 3 at their places, the rest come from the mother.
        # The figure is garbled in the PDF; the text gives the genes.
        for crossover, draws in ((cycle.G1DListCrossoverCycle, []), (cycle.G1DListCrossoverCX1, [0])):
            sister, _ = _cross(crossover, self.FATHER, self.MOTHER, draws)
            self.assertEqual(sister, [1, 10, 3, 4, 2, 6, 7, 8, 9, 5])

    def test_figure_3_lx_is_ox6(self):
        # Cut points 3 and 6: the father's 4 5 6 in place, the mother's other genes in her order around them.
        sister, _ = _cross(order.G1DListCrossoverOX6, self.FATHER, self.MOTHER, [3, 6])
        self.assertEqual(sister, [9, 10, 1, 4, 5, 6, 3, 2, 8, 7])

    def test_figure_4_pmx(self):
        # Cut points 2 and 6: the father's 3 4 5 6, the mother's genes elsewhere, her 6 and 5 replaced by 1 and 2.
        sister, _ = _cross(mapping.G1DListCrossoverPMX, self.FATHER, self.MOTHER, [2, 6])
        self.assertEqual(sister, [9, 10, 3, 4, 5, 6, 1, 8, 7, 2])

    def test_figure_5_ux_is_ox2(self):
        # The father's genes at positions 1, 4, 7, 8, 9 (counted from 1) are rewritten in the mother's order.
        # OX2 keeps dad and chooses positions of mom: the father is dad, and mom's positions of those genes are chosen.
        chosen = {self.MOTHER.index(gene) for gene in (1, 4, 7, 8, 9)}
        coins = [int(position in chosen) for position in range(10)]
        sister, _ = _cross(order.G1DListCrossoverOX2, self.MOTHER, self.FATHER, coins)
        self.assertEqual(sister, [9, 2, 3, 1, 5, 6, 4, 8, 7, 10])

    def test_figure_6_sjx_is_mpx_sjx(self):
        # p = 2 and q = 4: the father's 4 genes from his third, 3 4 5 6, then the mother's other genes in her order.
        mom, dad = _genome(self.FATHER), _genome(self.MOTHER)
        mom.setParams(mpx_sjx=True)
        with patch.object(order, "rand_randint", side_effect=[2, 4]) as randint:
            sister, _ = order.G1DListCrossoverMPX(None, mom=mom, dad=dad, count=1)
        self.assertEqual(sister.genomeList, [3, 4, 5, 6, 9, 10, 1, 2, 8, 7])
        self.assertEqual([call.args for call in randint.call_args_list], [(0, 9), (1, 8)])


class YilmazKuvvetli2024LiteratureTestCase(TestCase):
    """The operators of Yılmaz and Kuvvetli (2024), figures 2 to 4: one-point crossover, order crossover and swap mutation."""  # noqa: E501

    def test_figure_2_one_point_crossover(self):
        # Cut after the fourth gene: each child keeps its parent's first four genes and takes the other's last two.
        mom, dad = _genome([1, 1, 0, 1, 0, 0]), _genome([0, 1, 0, 0, 1, 1])
        with patch.object(CrossoverG1DList, "rand_randint", return_value=4):
            sister, brother = CrossoverG1DList.G1DListCrossoverSinglePoint(None, mom=mom, dad=dad, count=2)
        self.assertEqual(sister.genomeList, [1, 1, 0, 1, 1, 1])
        self.assertEqual(brother.genomeList, [0, 1, 0, 0, 0, 0])

    def test_figure_3_order_crossover(self):
        # Cut points 2 and 5: children 7 1 3 4 5 6 8 2 (parent 1's segment 3 4 5) and 4 5 2 7 1 6 8 3.
        # OX puts dad's segment into the sister, so the paper's first child is our brother.
        sister, brother = _cross(order.G1DListCrossoverOX, [1, 2, 3, 4, 5, 6, 7, 8], [5, 8, 2, 7, 1, 4, 6, 3], [2, 5])
        self.assertEqual(brother, [7, 1, 3, 4, 5, 6, 8, 2])
        self.assertEqual(sister, [4, 5, 2, 7, 1, 6, 8, 3])

    def test_figure_4_random_selection_mutation_is_swap(self):
        # The genes at positions 1 and 7 (2 and 8) are exchanged.
        genome = _genome([1, 2, 3, 4, 5, 6, 7, 8])
        with patch.object(Util, "randomFlipCoin", return_value=True), \
                patch.object(MutatorG1DListPermutations, "rand_randint", side_effect=[1, 7]):
            mutations = MutatorG1DListPermutations.G1DListMutatorSwap(genome, pmut=1.0)
        self.assertEqual(mutations, 1)
        self.assertEqual(genome.genomeList, [1, 8, 3, 4, 5, 6, 7, 2])



class Tinos2020LiteratureTestCase(TestCase):
    """GPX2 of Tinós, Whitley and Ochoa (2020): the AB cycles of Figure 4 and their portals in Table 1.

    The parents are P1 = 1 2 ... 15 and P2 = 1 3 6 5 7 4 8 2 9 15 13 14 11 12 10; the cities without a common edge get a ghost (``9'``).
    The forward scan of P2 finds cycles 1 to 3, the reverse scan cycles 4 to 7.
    """  # noqa: E501

    FORWARD = (
        ({"1", "10'", "11", "14", "15", "9'", "10", "12", "13", "15'"}, {"1", "9'"}),
        ({"1'", "2", "8'", "9", "2'", "3"}, {"1'", "3", "8'", "9"}),
        ({"3'", "4", "7'", "8", "4'", "5", "7", "6"}, {"3'", "8"}),
    )
    REVERSE = (
        ({"1", "3'", "4", "8'", "9", "15'"}, {"1", "3'", "4", "8'", "9", "15'"}),
        ({"1'", "2", "9'", "10"}, {"1'", "2", "9'", "10"}),
        ({"2'", "3", "6", "7", "4'", "5", "7'", "8"}, {"2'", "3", "4'", "8"}),
        ({"10'", "11", "14", "15", "13", "12"}, {"10'", "15"}),
    )

    def test_figure_4_ab_cycles_and_table_1_portals(self):
        size = 15
        graph = partition._Partition(size, [city - 1 for city in (1, 3, 6, 5, 7, 4, 8, 2, 9, 15, 13, 14, 11, 12, 10)])

        def label(vertex):
            return f"{vertex % size + 1}'" if vertex >= size else str(vertex + 1)

        self.assertEqual([city + 1 for city in range(size) if graph.split[city]], [1, 2, 3, 4, 7, 8, 9, 10, 15])
        for scan, expected in ((partition._FORWARD, self.FORWARD), (partition._REVERSE, self.REVERSE)):
            found = []
            for cycle_vertices in graph._cycles(scan):
                inside = set(cycle_vertices)
                portals = {label(vertex) for vertex in cycle_vertices if graph.partner[vertex] not in inside}
                found.append(({label(vertex) for vertex in cycle_vertices}, portals))
            self.assertCountEqual(found, expected)
