"""Seeded sweeps checking that every permutation operator keeps tours valid.

Each crossover and mutator for TSP-style permutations runs over many random tours of random size.
The children must be permutations of the parents' cities, the parents must stay unchanged, and ``count=1`` (used by ``GSimpleGA`` for the last child of an odd-sized population) must work.
"""  # noqa: E501
import random
import unittest

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations import CrossoverG1DListTspPermutations as tsp
from pyevolve.perturbations import CrossoverG1DListTspPermutations2 as tsp2
from pyevolve.perturbations import MutatorG1DListPermutations as mutators
from pyevolve.perturbations.G1DListCrossoverSRX_Helper import connect_sub_tours, generate_genome
from pyevolve.planning.tsp_helper import DISTANCE_AWARE_CROSSOVERS, CROSSOVERS
from pyevolve.representations.G1DList import G1DList

PERMUTATION_CROSSOVERS = (
    tsp.G1DListCrossoverOX,
    tsp.G1DListCrossoverEdge,
    tsp.G1DListCrossoverCutCrossfill,
    tsp.G1DListCrossoverPMX,
    tsp.G1DListCrossoverCycle,
    tsp.G1DListCrossoverCX1,
    tsp.G1DListCrossoverOX2,
    tsp.G1DListCrossoverPOS,
    tsp.G1DListCrossoverMPX,
    tsp.G1DListCrossoverEPMX,
    tsp.G1DListCrossoverGreedy,
    tsp.G1DListCrossoverIGX,
    tsp.G1DListCrossoverSequentialConstructive,
    tsp2.G1DListCrossoverOX6,
    tsp2.G1DListCrossoverHX,
    tsp2.G1DListCrossoverSRX,
    tsp2.G1DListCrossoverPropMC,
    tsp2.G1DListCrossoverTPX,
    tsp2.G1DListCrossoverCSOX,
)

# These return a brother even for count=1. GSimpleGA ignores it; returning None instead would skip the brother's
# random draws and change the random stream of recorded experiments, so it is only required to be a valid tour.
EXTRA_BROTHER_FOR_COUNT_1 = (tsp.G1DListCrossoverEPMX,)

PERMUTATION_MUTATORS = (
    mutators.G1DListMutatorSwap,
    mutators.G1DListMutatorSimpleInversion,
    mutators.G1DListMutatorScramble,
    mutators.G1DListMutatorDisplacement,
    mutators.G1DListMutatorInversion,
    mutators.G1DListMutatorInsertion,
)


def _distances(points):
    return [[((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 for b in points] for a in points]


def _random_parents(seed, min_size=4, max_size=30):
    """Two random tours over the same cities, with a Euclidean distance matrix for the distance-aware crossovers."""
    rng = random.Random(seed)
    size = rng.randint(min_size, max_size)
    distances = _distances([(rng.random(), rng.random()) for _ in range(size)])
    parents = []
    for _ in range(2):
        cities = list(range(size))
        rng.shuffle(cities)
        genome = G1DList(size)
        genome.genomeList = cities
        genome.setParams(distance_matrix_list=distances)
        parents.append(genome)
    return parents


class PermutationCrossoverInvariantsTestCase(unittest.TestCase):
    SEEDS = range(150)

    def test_children_are_tours_and_parents_unchanged(self):
        for crossover in PERMUTATION_CROSSOVERS:
            for seed in self.SEEDS:
                with self.subTest(crossover=crossover.__name__, seed=seed):
                    mom, dad = _random_parents(seed)
                    mom_list, dad_list = list(mom.genomeList), list(dad.genomeList)
                    cities = sorted(mom_list)

                    random.seed(seed)
                    sister, brother = crossover(None, mom=mom, dad=dad, count=2)

                    self.assertEqual(sorted(sister.genomeList), cities)
                    self.assertEqual(sorted(brother.genomeList), cities)
                    self.assertIsNot(sister, mom)
                    self.assertIsNot(brother, dad)
                    self.assertEqual(mom.genomeList, mom_list)
                    self.assertEqual(dad.genomeList, dad_list)

    def test_count_one_gives_the_sister_of_count_two(self):
        for crossover in PERMUTATION_CROSSOVERS:
            for seed in self.SEEDS:
                with self.subTest(crossover=crossover.__name__, seed=seed):
                    mom, dad = _random_parents(seed)
                    random.seed(seed)
                    sister, _ = crossover(None, mom=mom, dad=dad, count=2)
                    random.seed(seed)
                    only_sister, brother = crossover(None, mom=mom, dad=dad, count=1)

                    self.assertEqual(only_sister.genomeList, sister.genomeList)
                    if crossover in EXTRA_BROTHER_FOR_COUNT_1:
                        self.assertEqual(sorted(brother.genomeList), sorted(mom.genomeList))
                    else:
                        self.assertIsNone(brother)

    def test_smallest_tours(self):
        # The size-dependent operators (cut points, sqrt(N) sub-tours, half tours) at their lower edge
        for crossover in PERMUTATION_CROSSOVERS:
            for size in (4, 5):
                for seed in range(30):
                    with self.subTest(crossover=crossover.__name__, size=size, seed=seed):
                        mom, dad = _random_parents(seed, min_size=size, max_size=size)
                        random.seed(seed)
                        sister, brother = crossover(None, mom=mom, dad=dad, count=2)
                        self.assertEqual(sorted(sister.genomeList), list(range(size)))
                        self.assertEqual(sorted(brother.genomeList), list(range(size)))


class VeryGreedyInvariantsTestCase(unittest.TestCase):
    """GX with ``gx_very_greedy`` (VGX) is not in the registry; the same invariants, with and without numpy."""

    def test_children_are_tours_and_both_searches_agree(self):
        from unittest.mock import patch
        for seed in range(150):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                mom.setParams(gx_very_greedy=True)  # the parents share their params dict
                mom_list, dad_list = list(mom.genomeList), list(dad.genomeList)
                children = []
                for numpy_module in (tsp._numpy, None):
                    with patch.object(tsp, "_numpy", numpy_module):
                        random.seed(seed)
                        sister, brother = tsp.G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=2)
                        random.seed(seed)
                        only_sister, no_brother = tsp.G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=1)
                    children.append((sister.genomeList, brother.genomeList))
                    self.assertEqual(sorted(sister.genomeList), sorted(mom_list))
                    self.assertEqual(sorted(brother.genomeList), sorted(mom_list))
                    self.assertEqual(only_sister.genomeList, sister.genomeList)
                    self.assertIsNone(no_brother)
                    self.assertEqual((mom.genomeList, dad.genomeList), (mom_list, dad_list))
                self.assertEqual(children[0], children[1])


class CrossoverRegistryTestCase(unittest.TestCase):
    def test_old_registry_name_is_removed(self):
        from pyevolve import planning
        from pyevolve.planning import tsp_helper
        self.assertFalse(hasattr(planning, "dict_crossoever_operators"))  # renamed to CROSSOVERS in 0.8
        self.assertFalse(hasattr(tsp_helper, "dict_crossoever_operators"))
        self.assertIs(planning.CROSSOVERS, tsp_helper.CROSSOVERS)

    def test_registry_has_every_permutation_crossover(self):
        self.assertEqual(len(CROSSOVERS), len(PERMUTATION_CROSSOVERS))
        self.assertEqual(set(CROSSOVERS.values()), set(PERMUTATION_CROSSOVERS))

    def test_distance_aware_crossovers(self):
        # exactly the crossovers of DISTANCE_AWARE_CROSSOVERS refuse to run without a distance matrix
        for name, crossover in CROSSOVERS.items():
            with self.subTest(crossover=name):
                mom, dad = _random_parents(seed=3, min_size=8, max_size=8)
                for parent in (mom, dad):
                    parent.internalParams.pop("distance_matrix_list")
                if name in DISTANCE_AWARE_CROSSOVERS:
                    with self.assertRaises(ValueError):
                        crossover(None, mom=mom, dad=dad, count=2)
                else:
                    crossover(None, mom=mom, dad=dad, count=2)


class RunTspCrossoversInGATestCase(unittest.TestCase):
    """Every ``run_tsp`` crossover key through ``GSimpleGA`` with an odd population, i.e. also with ``count=1``."""

    def test_odd_population(self):
        mom, _ = _random_parents(seed=0, min_size=12, max_size=12)
        distances = mom.getParam("distance_matrix_list")

        def tour_length(chromosome):
            tour = chromosome.genomeList
            return sum(distances[tour[i - 1]][tour[i]] for i in range(len(tour)))

        for name, crossover in CROSSOVERS.items():
            with self.subTest(crossover=name):
                random.seed(1)
                genome = G1DList(len(distances))
                genome.setParams(distance_matrix_list=distances)
                genome.evaluator.set(tour_length)
                genome.initializator.set(G1DListTSPInitializatorRandom)
                genome.mutator.set(mutators.G1DListMutatorSwap)
                genome.crossover.set(crossover)

                ga = GSimpleGA.GSimpleGA(genome)
                ga.setMinimax(Consts.minimaxType["minimize"])
                ga.setPopulationSize(11)
                ga.setGenerations(3)
                ga.setCrossoverRate(1.0)
                ga.evolve()

                for individual in ga.getPopulation():
                    self.assertEqual(sorted(individual.genomeList), list(range(len(distances))))


class PermutationMutatorInvariantsTestCase(unittest.TestCase):
    SEEDS = range(200)

    def test_mutated_tours_stay_tours(self):
        for mutator in PERMUTATION_MUTATORS:
            for seed in self.SEEDS:
                with self.subTest(mutator=mutator.__name__, seed=seed):
                    genome, _ = _random_parents(seed, min_size=2)
                    before = list(genome.genomeList)

                    random.seed(seed)
                    mutations = mutator(genome, pmut=1.0)

                    self.assertEqual(sorted(genome.genomeList), sorted(before))
                    self.assertIn(mutations, (0, 1))
                    if mutations == 0:
                        self.assertEqual(genome.genomeList, before)

    def test_zero_rate_leaves_tour_unchanged(self):
        for mutator in PERMUTATION_MUTATORS:
            with self.subTest(mutator=mutator.__name__):
                genome, _ = _random_parents(seed=3)
                before = list(genome.genomeList)
                self.assertEqual(mutator(genome, pmut=0.0), 0)
                self.assertEqual(genome.genomeList, before)

    def test_swap_and_insertion_always_change_the_tour(self):
        for mutator in (mutators.G1DListMutatorSwap, mutators.G1DListMutatorInsertion):
            for seed in self.SEEDS:
                with self.subTest(mutator=mutator.__name__, seed=seed):
                    genome, _ = _random_parents(seed, min_size=2)
                    before = list(genome.genomeList)
                    random.seed(seed)
                    self.assertEqual(mutator(genome, pmut=1.0), 1)
                    self.assertNotEqual(genome.genomeList, before)


class SRXHelperTestCase(unittest.TestCase):
    def test_generate_genome_splits_the_cities_into_short_sub_tours(self):
        for seed in range(100):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                mom_list, dad_list = list(mom.genomeList), list(dad.genomeList)
                length = int(len(mom_list) ** 0.5)

                random.seed(seed)
                sub_tours = generate_genome([], mom_list, dad_list, length)

                self.assertEqual(sorted(city for sub_tour in sub_tours for city in sub_tour), sorted(mom.genomeList))
                self.assertTrue(all(0 < len(sub_tour) <= length for sub_tour in sub_tours))
                # the parent lists are consumed
                self.assertEqual((mom_list, dad_list), ([], []))

    def test_connect_sub_tours_joins_the_closest_ends(self):
        # each case: the nearest end pair and how the second sub-tour is attached
        cases = (
            ([[5, 9], [4, 1]], [1, 4, 5, 9]),   # heads 5/4: reversed second before the first
            ([[5, 9], [1, 6]], [1, 6, 5, 9]),   # head 5 / tail 6: second before the first
            ([[5, 9], [8, 1]], [5, 9, 8, 1]),   # tail 9 / head 8: first then second
            ([[5, 9], [1, 10]], [5, 9, 10, 1]),  # tails 9/10: first then reversed second
        )
        for sub_tours, expected in cases:
            with self.subTest(sub_tours=sub_tours):
                self.assertEqual(connect_sub_tours([list(sub_tour) for sub_tour in sub_tours]), expected)

    def test_connect_sub_tours_keeps_every_city(self):
        sub_tours = [[3, 7, 2], [0, 8], [6, 1, 4], [5]]
        result = connect_sub_tours([list(sub_tour) for sub_tour in sub_tours])
        self.assertEqual(sorted(result), list(range(9)))


if __name__ == "__main__":
    unittest.main()

class SCXLowestCityInvariantsTestCase(unittest.TestCase):
    """SCX with ``scx_lowest_city`` (Ahmed 2010) is not in the registry: valid tours, and the rule of the paper."""

    @staticmethod
    def _reference_child(start, mom_list, dad_list, distances):
        # The 2010 rule written out plainly: the first unplaced city after the current one, else the lowest unplaced.
        child, placed = [start], {start}

        def offer(parent, city):
            after = [c for c in parent[parent.index(city) + 1:] if c not in placed]
            return after[0] if after else min(c for c in parent if c not in placed)

        while len(child) < len(mom_list):
            city = child[-1]
            alfa, beta = offer(mom_list, city), offer(dad_list, city)
            child.append(alfa if distances[city][alfa] < distances[city][beta] else beta)
            placed.add(child[-1])
        return child

    def test_children_are_tours_and_follow_the_2010_rule(self):
        for seed in range(150):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                mom.setParams(scx_lowest_city=True)  # the parents share their params dict
                mom_list, dad_list = list(mom.genomeList), list(dad.genomeList)
                distances = mom.getParam("distance_matrix_list")
                sister, brother = tsp.G1DListCrossoverSequentialConstructive(None, mom=mom, dad=dad, count=2)
                self.assertEqual(sister.genomeList, self._reference_child(mom_list[0], mom_list, dad_list, distances))
                self.assertEqual(brother.genomeList, self._reference_child(dad_list[0], mom_list, dad_list, distances))
                self.assertEqual((mom.genomeList, dad.genomeList), (mom_list, dad_list))


class CutCrossfillIsOX6FromTheStartTestCase(unittest.TestCase):
    """CutCrossfill with cut point c gives the children of OX6 with cut points 0 and c (the docs say so)."""

    def test_same_children(self):
        from unittest.mock import patch
        for seed in range(100):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                cut = random.Random(seed).randint(1, len(mom) - 1)
                with patch.object(tsp, "rand_randint", side_effect=[cut]):
                    cut_crossfill = tsp.G1DListCrossoverCutCrossfill(None, mom=mom, dad=dad, count=2)
                with patch.object(tsp2, "rand_randint", side_effect=[0, cut]):
                    ox6 = tsp2.G1DListCrossoverOX6(None, mom=mom, dad=dad, count=2)
                self.assertEqual([child.genomeList for child in cut_crossfill], [child.genomeList for child in ox6])


class HXIsCutCrossfillInTheMiddleTestCase(unittest.TestCase):
    """HX gives the children of CutCrossfill with the cut point at N // 2 (the docs say so)."""

    def test_same_children(self):
        from unittest.mock import patch
        for seed in range(100):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                hx = tsp2.G1DListCrossoverHX(None, mom=mom, dad=dad, count=2)
                with patch.object(tsp, "rand_randint", side_effect=[len(mom) // 2]):
                    cut_crossfill = tsp.G1DListCrossoverCutCrossfill(None, mom=mom, dad=dad, count=2)
                self.assertEqual([child.genomeList for child in hx], [child.genomeList for child in cut_crossfill])

