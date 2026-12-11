"""Seeded sweeps checking that every permutation operator keeps tours valid.

Each crossover and mutator for TSP-style permutations runs over many random tours of random size.
The children must be permutations of the parents' cities, the parents must stay unchanged, and ``count=1`` (used by ``GSimpleGA`` for the last child of an odd-sized population) must work.
"""  # noqa: E501
import random
import unittest
from unittest.mock import patch

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations import permutation
from pyevolve.perturbations.permutation import edge, greedy, mapping, order, subtour
from pyevolve.perturbations.permutation.subtour import connect_sub_tours, srx_sub_tours
from pyevolve.planning.tsp_helper import DISTANCE_AWARE_CROSSOVERS, PERMUTATION_CROSSOVERS, PERMUTATION_MUTATORS
from pyevolve.representations.G1DList import G1DList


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
        for crossover in PERMUTATION_CROSSOVERS.values():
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
        for crossover in PERMUTATION_CROSSOVERS.values():
            for seed in self.SEEDS:
                with self.subTest(crossover=crossover.__name__, seed=seed):
                    mom, dad = _random_parents(seed)
                    random.seed(seed)
                    sister, _ = crossover(None, mom=mom, dad=dad, count=2)
                    random.seed(seed)
                    only_sister, brother = crossover(None, mom=mom, dad=dad, count=1)

                    self.assertEqual(only_sister.genomeList, sister.genomeList)
                    self.assertIsNone(brother)

    def test_smallest_tours(self):
        # The size-dependent operators (cut points, sqrt(N) sub-tours, half tours) at their lower edge
        for crossover in PERMUTATION_CROSSOVERS.values():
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
                for numpy_module in (greedy._numpy, None):
                    with patch.object(greedy, "_numpy", numpy_module):
                        random.seed(seed)
                        sister, brother = greedy.G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=2)
                        random.seed(seed)
                        only_sister, no_brother = greedy.G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=1)
                    children.append((sister.genomeList, brother.genomeList))
                    self.assertEqual(sorted(sister.genomeList), sorted(mom_list))
                    self.assertEqual(sorted(brother.genomeList), sorted(mom_list))
                    self.assertEqual(only_sister.genomeList, sister.genomeList)
                    self.assertIsNone(no_brother)
                    self.assertEqual((mom.genomeList, dad.genomeList), (mom_list, dad_list))
                self.assertEqual(children[0], children[1])


class GXVersionsInvariantsTestCase(unittest.TestCase):
    """The other versions of GX (``gx_version``) are not in the registry either: valid tours, and count 1 works."""

    def test_children_are_tours(self):
        for version in ("nearest", "neighbours", "sample"):
            for seed in range(150):
                with self.subTest(version=version, seed=seed):
                    mom, dad = _random_parents(seed)
                    mom.setParams(gx_version=version, gx_sample_size=3)  # a small sample, so it is drawn often
                    mom_list, dad_list = list(mom.genomeList), list(dad.genomeList)
                    random.seed(seed)
                    sister, brother = greedy.G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=2)
                    random.seed(seed)
                    only_sister, no_brother = greedy.G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=1)
                    self.assertEqual(sorted(sister.genomeList), sorted(mom_list))
                    self.assertEqual(sorted(brother.genomeList), sorted(mom_list))
                    self.assertEqual(only_sister.genomeList, sister.genomeList)
                    self.assertIsNone(no_brother)
                    self.assertEqual((mom.genomeList, dad.genomeList), (mom_list, dad_list))

    def test_a_sample_of_every_city_is_vgx(self):
        # With a sample as large as the tour, the nearest sampled city is the nearest unvisited one, as in VGX.
        for seed in range(100):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                mom.setParams(gx_version="sample", gx_sample_size=len(mom.genomeList))
                random.seed(seed)
                sample_children = greedy.G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=2)
                mom.setParams(gx_version="very_greedy")
                random.seed(seed)
                vgx_children = greedy.G1DListCrossoverGreedy(None, mom=mom, dad=dad, count=2)
                self.assertEqual([child.genomeList for child in sample_children],
                                 [child.genomeList for child in vgx_children])


class ERXPlainInvariantsTestCase(unittest.TestCase):
    """ERX with ``erx_plain`` (Whitley et al. 1989) is not in the registry: valid tours, and the rule of the paper."""

    @staticmethod
    def _reference_child(mom_list, dad_list, start):
        # The plain rule written out: the unvisited neighbour with the fewest unvisited neighbours, else any unvisited
        # city; ``min`` stands in for every random choice.
        neighbours = {city: set() for city in mom_list}
        for parent in (mom_list, dad_list):
            for i, city in enumerate(parent):
                neighbours[city] |= {parent[i - 1], parent[(i + 1) % len(parent)]}
        child, visited = [start], {start}
        while len(child) < len(mom_list):
            candidates = neighbours[child[-1]] - visited
            if candidates:
                fewest = min(len(neighbours[c] - visited) for c in candidates)
                city = min(c for c in candidates if len(neighbours[c] - visited) == fewest)
            else:
                city = min(c for c in mom_list if c not in visited)
            child.append(city)
            visited.add(city)
        return child

    def test_children_are_tours_and_follow_the_plain_rule(self):
        for seed in range(150):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                for genome in (mom, dad):
                    genome.setParams(erx_plain=True)
                mom_list, dad_list = list(mom.genomeList), list(dad.genomeList)
                with patch.object(edge, "rand_choice", side_effect=min):
                    sister, brother = edge.G1DListCrossoverEdge(None, mom=mom, dad=dad, count=2)
                    only_sister, no_brother = edge.G1DListCrossoverEdge(None, mom=mom, dad=dad, count=1)
                self.assertEqual(sister.genomeList, self._reference_child(mom_list, dad_list, mom_list[0]))
                self.assertEqual(brother.genomeList, self._reference_child(mom_list, dad_list, dad_list[0]))
                self.assertEqual(only_sister.genomeList, sister.genomeList)
                self.assertIsNone(no_brother)
                self.assertEqual((mom.genomeList, dad.genomeList), (mom_list, dad_list))


class OXReadFromStartInvariantsTestCase(unittest.TestCase):
    """OX with ``ox_read_from_start`` is not in the registry: valid tours, the other parent read from its start."""

    def test_children_are_tours_in_the_other_parents_order(self):
        for seed in range(150):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                mom.setParams(ox_read_from_start=True)
                mom_list, dad_list = list(mom.genomeList), list(dad.genomeList)
                draw = random.Random(seed)
                c1, c2 = sorted(draw.sample(range(1, len(mom)), 2))
                with patch.object(order, "rand_randint", side_effect=[c1, c2]):
                    sister, brother = order.G1DListCrossoverOX(None, mom=mom, dad=dad, count=2)
                with patch.object(order, "rand_randint", side_effect=[c1, c2]):
                    only_sister, no_brother = order.G1DListCrossoverOX(None, mom=mom, dad=dad, count=1)
                for child, kept, read in ((sister, dad_list, mom_list), (brother, mom_list, dad_list)):
                    tour = child.genomeList
                    self.assertEqual(tour[c1:c2], kept[c1:c2])
                    rest = tour[c2:] + tour[:c1]
                    self.assertEqual(rest, [city for city in read if city not in set(tour[c1:c2])])
                self.assertEqual(only_sister.genomeList, sister.genomeList)
                self.assertIsNone(no_brother)
                self.assertEqual((mom.genomeList, dad.genomeList), (mom_list, dad_list))


class OX2AndPOSWithUInvariantsTestCase(unittest.TestCase):
    """OX2 and POS with ``ox2_u`` / ``pos_u`` other than 1/2: valid tours, and a share ``u`` of positions chosen."""

    CASES = ((order.G1DListCrossoverOX2, "ox2_u"), (order.G1DListCrossoverPOS, "pos_u"))

    def test_children_are_tours(self):
        for crossover, param in self.CASES:
            for u in (0.1, 0.3, 0.9):
                for seed in range(50):
                    with self.subTest(param=param, u=u, seed=seed):
                        mom, dad = _random_parents(seed)
                        mom.setParams(**{param: u})
                        mom_list, dad_list = list(mom.genomeList), list(dad.genomeList)
                        random.seed(seed)
                        sister, brother = crossover(None, mom=mom, dad=dad, count=2)
                        random.seed(seed)
                        only_sister, no_brother = crossover(None, mom=mom, dad=dad, count=1)
                        self.assertEqual(sorted(sister.genomeList), sorted(mom_list))
                        self.assertEqual(sorted(brother.genomeList), sorted(mom_list))
                        self.assertEqual(only_sister.genomeList, sister.genomeList)
                        self.assertIsNone(no_brother)
                        self.assertEqual((mom.genomeList, dad.genomeList), (mom_list, dad_list))

    def test_share_of_chosen_positions(self):
        # POS gives the sister dad's cities at the chosen positions:
        # with dad mom shifted by one, almost no other city of the sister is at its position in dad.
        size = 2000
        mom, dad = _random_parents(0, min_size=size, max_size=size)
        mom.genomeList = list(range(size))
        dad.genomeList = list(range(1, size)) + [0]
        for u in (0.1, 0.3, 0.9):
            with self.subTest(u=u):
                mom.setParams(pos_u=u)
                random.seed(u)
                sister, _ = order.G1DListCrossoverPOS(None, mom=mom, dad=dad, count=2)
                share = sum(a == b for a, b in zip(sister.genomeList, dad.genomeList)) / size
                self.assertAlmostEqual(share, u, delta=0.04)


class CrossoverRegistryTestCase(unittest.TestCase):
    def test_old_registry_name_is_removed(self):
        from pyevolve import planning
        from pyevolve.planning import tsp_helper
        self.assertFalse(hasattr(planning, "dict_crossoever_operators"))  # renamed to PERMUTATION_CROSSOVERS in 0.8
        self.assertFalse(hasattr(tsp_helper, "dict_crossoever_operators"))
        for module in (planning, tsp_helper):
            self.assertFalse(hasattr(module, "CROSSOVERS"))  # no alias for the 0.8 development name
        self.assertIs(planning.PERMUTATION_CROSSOVERS, tsp_helper.PERMUTATION_CROSSOVERS)

    def test_registry_has_every_permutation_crossover(self):
        # every crossover the permutation package exports, so a new one cannot be left out of the registry
        exported = {getattr(permutation, name) for name in dir(permutation) if name.startswith("G1DListCrossover")}
        self.assertEqual(len(PERMUTATION_CROSSOVERS), len(exported))
        self.assertEqual(set(PERMUTATION_CROSSOVERS.values()), exported)

    def test_registry_has_every_permutation_mutator(self):
        exported = {getattr(permutation, name) for name in dir(permutation) if name.startswith("G1DListMutator")}
        self.assertEqual(len(PERMUTATION_MUTATORS), len(exported))
        self.assertEqual(set(PERMUTATION_MUTATORS.values()), exported)
        from pyevolve import planning
        self.assertIs(planning.PERMUTATION_MUTATORS, PERMUTATION_MUTATORS)

    def test_old_mutator_names_are_removed(self):
        import importlib
        from pyevolve.perturbations import MutatorG1DList
        with self.assertRaises(ImportError):  # moved to pyevolve.perturbations.permutation.mutation in 0.8
            importlib.import_module("pyevolve.perturbations.MutatorG1DListPermutations")
        self.assertFalse(hasattr(permutation, "G1DListMutatorSwap"))  # renamed to G1DListMutatorExchange
        self.assertFalse(hasattr(MutatorG1DList, "G1DListMutatorSIM"))  # the same as G1DListMutatorSimpleInversion

    def test_distance_aware_crossovers(self):
        # exactly the crossovers of DISTANCE_AWARE_CROSSOVERS refuse to run without a distance matrix
        for name, crossover in PERMUTATION_CROSSOVERS.items():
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

        for name, crossover in PERMUTATION_CROSSOVERS.items():
            with self.subTest(crossover=name):
                random.seed(1)
                genome = G1DList(len(distances))
                genome.setParams(distance_matrix_list=distances)
                genome.evaluator.set(tour_length)
                genome.initializator.set(G1DListTSPInitializatorRandom)
                genome.mutator.set(permutation.G1DListMutatorExchange)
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
        for mutator in PERMUTATION_MUTATORS.values():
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
        for mutator in PERMUTATION_MUTATORS.values():
            with self.subTest(mutator=mutator.__name__):
                genome, _ = _random_parents(seed=3)
                before = list(genome.genomeList)
                self.assertEqual(mutator(genome, pmut=0.0), 0)
                self.assertEqual(genome.genomeList, before)

    def test_swap_and_insertion_always_change_the_tour(self):
        for mutator in (permutation.G1DListMutatorExchange, permutation.G1DListMutatorInsertion):
            for seed in self.SEEDS:
                with self.subTest(mutator=mutator.__name__, seed=seed):
                    genome, _ = _random_parents(seed, min_size=2)
                    before = list(genome.genomeList)
                    random.seed(seed)
                    self.assertEqual(mutator(genome, pmut=1.0), 1)
                    self.assertNotEqual(genome.genomeList, before)


class SRXHelperTestCase(unittest.TestCase):
    """SRX (Kuroda et al. 2010): sub-tours along the parents' edges, joined nearest neighbour first."""

    @staticmethod
    def _follows(tour, sub_tour):
        # consecutive cities of ``sub_tour`` are neighbours in ``tour``, in its direction (wrapping around)
        position = {city: i for i, city in enumerate(tour)}
        return all(position[b] == (position[a] + 1) % len(tour) for a, b in zip(sub_tour, sub_tour[1:]))

    def test_sub_tours_follow_the_parents_in_turn(self):
        for seed in range(100):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                mom_list, dad_list = list(mom.genomeList), list(dad.genomeList)
                longest = int(len(mom_list) ** 0.5) + 1

                random.seed(seed)
                sub_tours = srx_sub_tours(mom_list, dad_list, longest)

                self.assertEqual(sorted(city for sub_tour in sub_tours for city in sub_tour), sorted(mom_list))
                self.assertTrue(all(0 < len(sub_tour) <= longest for sub_tour in sub_tours))
                for i, sub_tour in enumerate(sub_tours):
                    self.assertTrue(self._follows((mom_list, dad_list)[i % 2], sub_tour))
                # the parents are not changed
                self.assertEqual((mom_list, dad_list), (mom.genomeList, dad.genomeList))

    def test_sub_tour_stops_at_copied_cities(self):
        # The draws index the cities not yet copied.
        # Mom's sub-tour from 4 grows 5, 3, 6, 2 (at most 5 cities);
        # in dad, 8 sits between 3 and 5, both copied, so it stays alone;
        # mom's sub-tour from 0 grows to 1 and 9 but stops at 2 and 8; dad's last sub-tour is 7.
        mom, dad = list(range(10)), [0, 3, 8, 5, 1, 2, 4, 6, 7, 9]
        with patch("pyevolve.perturbations.permutation.subtour.rand_randint", side_effect=[4, 3, 0, 0]):
            sub_tours = srx_sub_tours(mom, dad, 5)
        self.assertEqual(sub_tours, [[2, 3, 4, 5, 6], [8], [9, 0, 1], [7]])

    def test_connect_sub_tours_goes_to_the_nearest_end(self):
        # cities on a line at their own number; the tail 9 is nearest to 10 (head of [10, 12]),
        # then 12 is nearest to 13 (tail of [1, 13], reversed), and so on
        distances = [[abs(a - b) for b in range(20)] for a in range(20)]
        joined = connect_sub_tours([[5, 9], [1, 13], [10, 12], [0]], distances)
        self.assertEqual(joined, [5, 9, 10, 12, 13, 1, 0])

    def test_connect_sub_tours_reads_rows_only(self):
        # asymmetric: from 1, city 2 is far (9) but city 3 near (1); the way back does not matter
        distances = [[0, 1, 1, 1], [1, 0, 9, 1], [1, 1, 0, 1], [1, 1, 1, 0]]
        self.assertEqual(connect_sub_tours([[0, 1], [2], [3]], distances), [0, 1, 3, 2])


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
                sister, brother = greedy.G1DListCrossoverSequentialConstructive(None, mom=mom, dad=dad, count=2)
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
                with patch.object(order, "rand_randint", side_effect=[cut]):
                    cut_crossfill = order.G1DListCrossoverCutCrossfill(None, mom=mom, dad=dad, count=2)
                with patch.object(order, "rand_randint", side_effect=[0, cut]):
                    ox6 = order.G1DListCrossoverOX6(None, mom=mom, dad=dad, count=2)
                self.assertEqual([child.genomeList for child in cut_crossfill], [child.genomeList for child in ox6])


class CutCrossfillAfterCutIsOXFromTheStartTestCase(unittest.TestCase):
    """With ``cutcrossfill_after_cut`` (Eiben and Smith), CutCrossfill gives the OX children with cut points 0 and c."""

    def test_same_children(self):
        for seed in range(100):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                for genome in (mom, dad):
                    genome.setParams(cutcrossfill_after_cut=True)
                cut = random.Random(seed).randint(1, len(mom) - 1)
                with patch.object(order, "rand_randint", side_effect=[cut]):
                    sister, brother = order.G1DListCrossoverCutCrossfill(None, mom=mom, dad=dad, count=2)
                self.assertEqual(sister.genomeList, order._ox_child(mom.genomeList, dad.genomeList, 0, cut - 1))
                self.assertEqual(brother.genomeList, order._ox_child(dad.genomeList, mom.genomeList, 0, cut - 1))


class UPMXIsPMXOnASegmentTestCase(unittest.TestCase):
    """UPMX with the positions of a segment chosen gives the PMX children, whose segment form makes the same swaps."""

    def test_same_children(self):
        for seed in range(100):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                c1, c2 = sorted(random.Random(seed).sample(range(1, len(mom)), 2))
                with patch.object(mapping, "rand_randint", side_effect=[c1, c2]):
                    pmx = mapping.G1DListCrossoverPMX(None, mom=mom, dad=dad, count=2)
                draws = [0.0 if c1 <= k < c2 else 0.5 for k in range(len(mom))]
                with patch.object(mapping, "rand_random", side_effect=draws):
                    upmx = mapping.G1DListCrossoverUPMX(None, mom=mom, dad=dad, count=2)
                self.assertEqual([c.genomeList for c in upmx], [c.genomeList for c in pmx])


PRECEDENCE_PRESERVING_CROSSOVERS = (order.G1DListCrossoverPPX, order.G1DListCrossoverUPPX)


class PrecedencesComeFromAParentTestCase(unittest.TestCase):
    """PPX and UPPX: every pair of cities in a child is in the order one of the parents gives it."""

    def test_every_precedence_is_a_parents(self):
        for crossover in PRECEDENCE_PRESERVING_CROSSOVERS:
            for seed in range(150):
                with self.subTest(crossover=crossover.__name__, seed=seed):
                    mom, dad = _random_parents(seed)
                    mom_at, dad_at = ({city: k for k, city in enumerate(p.genomeList)} for p in (mom, dad))
                    random.seed(seed)
                    for child in crossover(None, mom=mom, dad=dad, count=2):
                        tour = child.genomeList
                        for k, a in enumerate(tour):
                            for b in tour[k + 1:]:
                                self.assertTrue(mom_at[a] < mom_at[b] or dad_at[a] < dad_at[b], (a, b))


class PBXKeepsSharedPositionsTestCase(unittest.TestCase):
    """PBX: a city at the same position in both parents is at that position in both children."""

    def test_shared_positions_are_kept(self):
        for seed in range(150):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                rng = random.Random(seed)
                moved = rng.sample(range(len(mom)), rng.randint(2, len(mom)))
                cities = [mom.genomeList[k] for k in moved]
                rng.shuffle(cities)
                dad.genomeList = list(mom.genomeList)
                for k, city in zip(moved, cities):
                    dad.genomeList[k] = city
                shared = [k for k in range(len(mom)) if mom.genomeList[k] == dad.genomeList[k]]
                random.seed(seed)
                for child in order.G1DListCrossoverPBX(None, mom=mom, dad=dad, count=2):
                    self.assertEqual([child.genomeList[k] for k in shared], [mom.genomeList[k] for k in shared])


class DPXKeepsSharedEdgesTestCase(unittest.TestCase):
    """DPX: every edge both parents have is in both children, and identical tours give copies."""

    def test_shared_edges_are_kept(self):
        def edges(tour):
            return {frozenset((tour[i - 1], tour[i])) for i in range(len(tour))}

        for seed in range(150):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                rng = random.Random(seed)
                # dad: mom with a few segments reversed, so the parents share most of their edges
                dad.genomeList = list(mom.genomeList)
                for _ in range(rng.randint(1, 3)):
                    i, j = sorted(rng.sample(range(len(mom) + 1), 2))
                    dad.genomeList[i:j] = dad.genomeList[i:j][::-1]
                shared = edges(mom.genomeList) & edges(dad.genomeList)
                random.seed(seed)
                for child in greedy.G1DListCrossoverDPX(None, mom=mom, dad=dad, count=2):
                    self.assertLessEqual(shared, edges(child.genomeList))

    def test_identical_parents_give_copies(self):
        mom, dad = _random_parents(seed=5)
        dad.genomeList = mom.genomeList[3:] + mom.genomeList[:3]
        dad.genomeList.reverse()
        with patch.object(greedy, "rand_randint", side_effect=AssertionError("no draw expected")):
            sister, brother = greedy.G1DListCrossoverDPX(None, mom=mom, dad=dad, count=2)
        self.assertEqual(sister.genomeList, mom.genomeList)
        self.assertEqual(brother.genomeList, dad.genomeList)


class MPXSJXTestCase(unittest.TestCase):
    """MPX with ``mpx_sjx`` (SJX) gives valid tours, with segments of any length."""

    def test_valid_tours_and_any_length(self):
        longer_than_mpx = 0
        for seed in range(150):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed, min_size=2)
                mom.setParams(mpx_sjx=True)
                draws = []

                def randint(low, high):
                    draws.append((low, high, random.randint(low, high)))
                    return draws[-1][2]

                random.seed(seed)
                with patch.object(order, "rand_randint", side_effect=randint):
                    sister, brother = order.G1DListCrossoverMPX(None, mom=mom, dad=dad, count=2)
                (_, _, start), (_, _, length) = draws
                self.assertEqual(draws[0][:2], (0, len(mom) - 1))
                self.assertEqual(draws[1][:2], (1, len(mom) - start))
                self.assertEqual(sister.genomeList[:length], mom.genomeList[start:start + length])
                self.assertEqual(brother.genomeList[:length], dad.genomeList[start:start + length])
                for child in (sister, brother):
                    self.assertEqual(sorted(child.genomeList), sorted(mom.genomeList))
                longer_than_mpx += length > len(mom) // 2
        self.assertGreater(longer_than_mpx, 0)


class GSXVersionsTestCase(unittest.TestCase):
    """GSX-0 and GSX-1 (``gsx_version``) give valid tours too, and other versions are refused."""

    def test_versions_give_valid_tours(self):
        for version in subtour.GSX_VERSIONS:
            for seed in range(100):
                with self.subTest(version=version, seed=seed):
                    mom, dad = _random_parents(seed, min_size=2)
                    mom.setParams(gsx_version=version)
                    before = (list(mom.genomeList), list(dad.genomeList))
                    random.seed(seed)
                    sister, brother = subtour.G1DListCrossoverGSX(None, mom=mom, dad=dad, count=2)
                    self.assertEqual(sorted(sister.genomeList), sorted(mom.genomeList))
                    self.assertEqual(sorted(brother.genomeList), sorted(mom.genomeList))
                    self.assertEqual((mom.genomeList, dad.genomeList), before)

    def test_gsx2_children_of_identical_tours_are_copies(self):
        # Reversed or rotated, a tour has the edges of the other: GSX-2 reads dad the same way round as mom.
        for seed in range(50):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                dad.genomeList = mom.genomeList[2:] + mom.genomeList[:2]
                dad.genomeList.reverse()
                random.seed(seed)
                sister, _ = subtour.G1DListCrossoverGSX(None, mom=mom, dad=dad, count=2)
                start = sister.genomeList.index(mom.genomeList[0])
                rotated = sister.genomeList[start:] + sister.genomeList[:start]
                self.assertEqual(rotated, mom.genomeList)

    def test_unknown_version(self):
        mom, dad = _random_parents(seed=1)
        mom.setParams(gsx_version=3)
        with self.assertRaises(ValueError):
            subtour.G1DListCrossoverGSX(None, mom=mom, dad=dad, count=2)


class IPMXIsPMXWithSortedSegmentTestCase(unittest.TestCase):
    """With ``pmx_sorted_segment`` (IPMX), PMX gives its children with the segment sorted, also for ``count=1``."""

    def test_same_children_sorted(self):
        for seed in range(100):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                draw = random.Random(seed)
                c1, c2 = sorted(draw.sample(range(1, len(mom)), 2))
                with patch.object(mapping, "rand_randint", side_effect=[c1, c2]):
                    pmx = mapping.G1DListCrossoverPMX(None, mom=mom, dad=dad, count=2)
                for genome in (mom, dad):
                    genome.setParams(pmx_sorted_segment=True)
                for count in (1, 2):
                    with patch.object(mapping, "rand_randint", side_effect=[c1, c2]):
                        ipmx = mapping.G1DListCrossoverPMX(None, mom=mom, dad=dad, count=count)
                    for plain, sorted_child in zip(pmx[:count], ipmx):
                        expected = list(plain.genomeList)
                        expected[c1:c2] = sorted(expected[c1:c2])
                        self.assertEqual(sorted_child.genomeList, expected)
                    if count == 1:
                        self.assertIsNone(ipmx[1])


class HXIsCutCrossfillInTheMiddleTestCase(unittest.TestCase):
    """HX gives the children of CutCrossfill with the cut point at N // 2 (the docs say so)."""

    def test_same_children(self):
        from unittest.mock import patch
        for seed in range(100):
            with self.subTest(seed=seed):
                mom, dad = _random_parents(seed)
                hx = order.G1DListCrossoverHX(None, mom=mom, dad=dad, count=2)
                with patch.object(order, "rand_randint", side_effect=[len(mom) // 2]):
                    cut_crossfill = order.G1DListCrossoverCutCrossfill(None, mom=mom, dad=dad, count=2)
                self.assertEqual([child.genomeList for child in hx], [child.genomeList for child in cut_crossfill])

