"""Permutation crossovers reproduce the worked examples of the papers and tutorials cited in the docs.

The crossover pages (docs/source/crossovers/) say which examples the code reproduces; these tests keep that true.
"""

import random
from unittest import TestCase
from unittest.mock import patch

from pyevolve.perturbations import CrossoverG1DListTspPermutations as tsp
from pyevolve.perturbations import CrossoverG1DListTspPermutations2 as tsp2
from pyevolve.representations.G1DList import G1DList


def _genome(cities):
    genome = G1DList(len(cities))
    genome.genomeList = list(cities)
    return genome


def _cities(tour):
    """Cities as numbers: the integrity check sums them, so letters become their index in the alphabet."""
    return [ord(c.lower()) - ord("a") if isinstance(c, str) else c for c in tour]


def _cross(module, crossover, mom, dad, draws):
    """Return the (sister, brother) of ``crossover`` with its random draws fixed, both as lists of numbers."""
    with patch.object(module, "rand_randint", side_effect=draws):
        sister, brother = crossover(None, mom=_genome(_cities(mom)), dad=_genome(_cities(dad)), count=2)
    return sister.genomeList, brother.genomeList


def _pmx(mom, dad, c1, c2):
    return _cross(tsp, tsp.G1DListCrossoverPMX, mom, dad, [c1, c2])


class CXLiteratureTestCase(TestCase):
    """CX alternates the cycles, starting at position 0: the sister gets the first from mom, the next from dad, ..."""

    def test_apache_commons_math_cycle_crossover(self):
        p1, p2 = [8, 4, 7, 3, 6, 2, 5, 1, 9, 0], list(range(10))
        sister, brother = _cross(tsp, tsp.G1DListCrossoverCycle, p1, p2, [])
        self.assertEqual(sister, [8, 1, 2, 3, 4, 5, 6, 7, 9, 0])
        self.assertEqual(brother, [0, 4, 7, 3, 6, 2, 5, 1, 8, 9])

    def test_starkweather_1991_figure_6(self):
        # Two cycles; the figure's offspring takes the cycle through position 0 from Parent 2, so Parent 2 is mom.
        sister, _ = _cross(tsp, tsp.G1DListCrossoverCycle, "cfajhdigbe", "abcdefghij", [])
        self.assertEqual(sister, _cities("cbadefghij"))


class CX1LiteratureTestCase(TestCase):
    """CX1 exchanges the one cycle through a random position: the sister gets mom's cities on it, dad's elsewhere."""

    def test_cicirello_2023(self):
        # Any position of the cycle {0, 2, 4} gives the same children; Cicirello's c1 is our brother.
        p1, p2 = [0, 1, 2, 3, 4, 5], [2, 1, 4, 5, 0, 3]
        for start in (0, 2, 4):
            sister, brother = _cross(tsp, tsp.G1DListCrossoverCX1, p1, p2, [start])
            self.assertEqual(brother, [2, 1, 4, 3, 0, 5])
            self.assertEqual(sister, [0, 1, 2, 5, 4, 3])

    def test_starkweather_1991_figure_6(self):
        # The cycle starts at position 4 (counted from 1), the d of Parent 1.
        sister, _ = _cross(tsp, tsp.G1DListCrossoverCX1, "abcdefghij", "cfajhdigbe", [3])
        self.assertEqual(sister, _cities("cbadefghij"))

    def test_cx_random_cycle_parameter(self):
        mom, dad = _genome([0, 1, 2, 3, 4, 5]), _genome([2, 1, 4, 5, 0, 3])
        mom.setParams(cx_random_cycle=True)
        with patch.object(tsp, "rand_randint", side_effect=[0]):
            sister, brother = tsp.G1DListCrossoverCycle(None, mom=mom, dad=dad, count=2)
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

        with patch.object(tsp, "rand_choice", side_effect=choose):
            sister, _ = tsp.G1DListCrossoverEdge(
                None, mom=_genome(_cities("abcdefghij")), dad=_genome(_cities("cfajhdigbe")), count=1
            )
        self.assertEqual(sister.genomeList, expected)


def _coins(size, positions):
    """The coin flips (one per position) that choose ``positions`` for OX2 and POS."""
    return [int(i in positions) for i in range(size)]


class OX2LiteratureTestCase(TestCase):
    """OX2: the sister is dad with the cities mom has at the chosen positions put in mom's order."""

    def test_starkweather_1991_figure_3(self):
        # Key positions 3, 4, 7 and 9 (counted from 1); Parent 2's order is imposed on Parent 1, so Parent 1 is dad.
        sister, _ = _cross(tsp, tsp.G1DListCrossoverOX2, "cfajhdigbe", "abcdefghij", _coins(10, {2, 3, 6, 8}))
        self.assertEqual(sister, _cities("ajcdefghib"))

    def test_cicirello_2023(self):
        # Cicirello's c1 is p1 rearranged into p2's order, so p1 is dad: c1 is our sister.
        p1, p2 = [1, 0, 3, 2, 5, 4, 7, 6], [6, 7, 4, 5, 2, 3, 0, 1]
        sister, brother = _cross(tsp, tsp.G1DListCrossoverOX2, p2, p1, _coins(8, {1, 2, 6, 7}))
        self.assertEqual(sister, [7, 4, 3, 2, 5, 0, 1, 6])
        self.assertEqual(brother, [0, 3, 4, 5, 2, 7, 6, 1])


class POSLiteratureTestCase(TestCase):
    """POS: the sister gets dad's cities at the chosen positions, the other positions in mom's order."""

    def test_starkweather_1991_figure_7(self):
        # Positions 2, 3, 6 and 9 (counted from 1) come from Parent 1, the rest in Parent 2's order: our brother.
        _, brother = _cross(tsp, tsp.G1DListCrossoverPOS, "abcdefghij", "cfajhdigbe", _coins(10, {1, 2, 5, 8}))
        self.assertEqual(brother, _cities("abcjhfdgie"))

    def test_pos_is_ux_with_the_other_coins(self):
        # POS and UX (Syswerda's uniform order-based crossover) are the same operator: UX keeps a parent's cities
        # where its coin is 0, POS takes them where it is 1, and their sister and brother are swapped.
        generator = random.Random(3)
        for _ in range(200):
            size = generator.randint(2, 12)
            mom, dad = generator.sample(range(size), size), generator.sample(range(size), size)
            coins = [generator.randint(0, 1) for _ in range(size)]
            pos = _cross(tsp, tsp.G1DListCrossoverPOS, mom, dad, coins)
            ux = _cross(tsp2, tsp2.G1DListCrossoverUX, mom, dad, [1 - coin for coin in coins])
            self.assertEqual(pos, ux[::-1])


class OXLiteratureTestCase(TestCase):
    """OX: the sister gets dad's segment, the rest in mom's cyclic order from the second cut point."""

    def test_starkweather_1991_figure_2(self):
        sister, _ = _cross(tsp, tsp.G1DListCrossoverOX, "abcdefghij", "cfajhdigbe", [2, 7])
        self.assertEqual(sister, _cities("fgajhdibce"))

    def test_apache_commons_math_ordered_crossover(self):
        # The Javadoc's p1 donates the segment (positions 3 to 7), so it is dad; its c1 is our sister.
        p1, p2 = [8, 4, 7, 3, 6, 2, 5, 1, 9, 0], list(range(10))
        sister, _ = _cross(tsp, tsp.G1DListCrossoverOX, p2, p1, [3, 8])
        self.assertEqual(sister, [0, 4, 7, 3, 6, 2, 5, 1, 8, 9])


class OX6LiteratureTestCase(TestCase):
    def test_cicirello_2023_nwox(self):
        p1, p2 = [0, 1, 2, 3, 4, 5, 6, 7], [1, 2, 0, 5, 6, 7, 4, 3]
        sister, brother = _cross(tsp2, tsp2.G1DListCrossoverOX6, p1, p2, [2, 5])
        self.assertEqual(sister, [1, 0, 2, 3, 4, 5, 6, 7])
        self.assertEqual(brother, [1, 2, 0, 5, 6, 3, 4, 7])


class CutCrossfillLiteratureTestCase(TestCase):
    def test_davis_1985_modified_crossover(self):
        sister, _ = _cross(tsp, tsp.G1DListCrossoverCutCrossfill, [3, 1, 2, 6, 4, 5], [4, 1, 6, 5, 2, 3], [2])
        self.assertEqual(sister, [3, 1, 4, 6, 5, 2])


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
