"""Permutation crossovers reproduce the worked examples of the papers and tutorials cited in the docs.

The crossover pages (docs/source/crossovers/) say which examples the code reproduces; these tests keep that true.
"""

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
