"""The block operators of `G1DList`: a block of `block_size` neighbouring genes is one unit."""
import itertools
import math
import random
import unittest
from unittest.mock import patch

from pyevolve.perturbations import MutatorG1DList
from pyevolve.perturbations.CrossoverG1DList import (
    G1DListCrossoverMatchedBlock,
    G1DListCrossoverRealArithmetic,
    G1DListCrossoverRegion,
    G1DListCrossoverUniform,
    G1DListCrossoverUniformBlock,
)
from pyevolve.perturbations.MutatorG1DList import (
    G1DListMutatorRealGaussianBlock,
    G1DListMutatorRealRangeBlock,
    G1DListMutatorSwapBlock,
    G1DListMutatorVirtualForceBlock,
)
from pyevolve.perturbations._blocks import _matched_genes, _min_cost_assignment, _reflect
from pyevolve.representations.G1DList import G1DList


def _genome(genes, **params):
    genome = G1DList(len(genes))
    genome.genomeList = list(genes)
    genome.setParams(**params)
    return genome


def _blocks(genome, size):
    genes = genome.genomeList
    return [tuple(genes[i:i + size]) for i in range(0, len(genes), size)]


class G1DListCrossoverUniformBlockTestCase(unittest.TestCase):
    def setUp(self):
        self.mom = _genome([1, 2, 3, 4, 5, 6], block_size=2)
        self.dad = _genome([10, 20, 30, 40, 50, 60], block_size=2)

    @patch("pyevolve.Util.rand_random")
    def test_swaps_whole_blocks(self, rand_mock):
        rand_mock.side_effect = [0.1, 0.9, 0.2]
        sister, brother = G1DListCrossoverUniformBlock(None, mom=self.mom, dad=self.dad, count=2)
        self.assertEqual(sister.genomeList, [10, 20, 3, 4, 50, 60])
        self.assertEqual(brother.genomeList, [1, 2, 30, 40, 5, 6])
        self.assertEqual(rand_mock.call_count, 3)

    def test_children_keep_the_blocks_of_both_parents(self):
        for size in (1, 2, 3, 6):
            for seed in range(20):
                with self.subTest(size=size, seed=seed):
                    self.mom.setParams(block_size=size)
                    self.dad.setParams(block_size=size)
                    random.seed(seed)
                    sister, brother = G1DListCrossoverUniformBlock(None, mom=self.mom, dad=self.dad, count=2)
                    pairs = zip(_blocks(self.mom, size), _blocks(self.dad, size))
                    children = zip(_blocks(sister, size), _blocks(brother, size))
                    for parents_pair, children_pair in zip(pairs, children):
                        self.assertCountEqual(parents_pair, children_pair)

    def test_default_block_size_is_the_uniform_crossover(self):
        mom, dad = _genome(range(9)), _genome(range(100, 109))
        for seed in range(20):
            with self.subTest(seed=seed):
                random.seed(seed)
                expected = G1DListCrossoverUniform(None, mom=mom, dad=dad, count=2)
                expected_state = random.getstate()
                random.seed(seed)
                children = G1DListCrossoverUniformBlock(None, mom=mom, dad=dad, count=2)
                self.assertEqual(random.getstate(), expected_state)
                self.assertEqual([c.genomeList for c in children], [c.genomeList for c in expected])

    def test_count_1_gives_the_same_sister_and_no_brother(self):
        random.seed(3)
        expected, _ = G1DListCrossoverUniformBlock(None, mom=self.mom, dad=self.dad, count=2)
        random.seed(3)
        sister, brother = G1DListCrossoverUniformBlock(None, mom=self.mom, dad=self.dad, count=1)
        self.assertEqual(sister.genomeList, expected.genomeList)
        self.assertIsNone(brother)

    def test_children_scores_are_reset(self):
        for parent in (self.mom, self.dad):
            parent.score = parent.fitness = 7.0
        for child in G1DListCrossoverUniformBlock(None, mom=self.mom, dad=self.dad, count=2):
            self.assertEqual((child.score, child.fitness), (0.0, 0.0))
        self.assertEqual((self.mom.score, self.dad.score), (7.0, 7.0))

    def test_wrong_block_size(self):
        for size in (0, -2, 4, 12):
            with self.subTest(size=size):
                self.mom.setParams(block_size=size)
                with self.assertRaises(ValueError):
                    G1DListCrossoverUniformBlock(None, mom=self.mom, dad=self.dad, count=2)


class ReflectTestCase(unittest.TestCase):
    def test_values(self):
        cases = [(-0.1, 0.1), (1.2, 0.8), (2.3, 0.3), (-1.4, 0.6), (0.25, 0.25), (0.0, 0.0), (1.0, 1.0)]
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertAlmostEqual(_reflect(value, 0, 1), expected)

    def test_other_limits(self):
        self.assertAlmostEqual(_reflect(23.0, 10, 20), 17.0)
        self.assertEqual(_reflect(9.0, 5, 5), 5)
        self.assertEqual(_reflect(-3.0, 0, float("inf")), 3.0)
        self.assertEqual(_reflect(7.0, float("-inf"), 5), 3.0)

    def test_always_inside(self):
        rng = random.Random(1)
        for _ in range(2000):
            low = rng.uniform(-5, 5)
            high = low + rng.uniform(0, 3)
            value = _reflect(rng.uniform(-50, 50), low, high)
            self.assertTrue(low <= value <= high)


class G1DListMutatorRealGaussianBlockTestCase(unittest.TestCase):
    PARAMS = {"rangemin": 0.0, "rangemax": 1.0, "block_size": 2, "gauss_sigma": 0.3}

    @patch("pyevolve.perturbations.MutatorG1DList.rand_gauss")
    @patch("pyevolve.Util.rand_random")
    def test_moves_every_gene_of_a_chosen_block_only(self, rand_mock, gauss_mock):
        rand_mock.side_effect = [0.9, 0.1, 0.9]
        gauss_mock.side_effect = [0.1, -0.2]
        genome = _genome([0.5] * 6, **{**self.PARAMS, "gauss_mu": 0.05, "gauss_sigma": [0.3, 0.6]})
        self.assertEqual(G1DListMutatorRealGaussianBlock(genome, pmut=0.5), 1)
        for gene, expected in zip(genome.genomeList, [0.5, 0.5, 0.6, 0.3, 0.5, 0.5]):
            self.assertAlmostEqual(gene, expected)
        self.assertEqual([call.args for call in gauss_mock.call_args_list], [(0.05, 0.3), (0.05, 0.6)])

    @patch("pyevolve.perturbations.MutatorG1DList.rand_gauss")
    def test_range_modes(self, gauss_mock):
        for mode, expected in ((None, [0.0, 1.0]), ("clip", [0.0, 1.0]), ("reflect", [0.1, 0.8])):
            with self.subTest(mode=mode):
                gauss_mock.side_effect = [-0.6, 0.7]
                params = self.PARAMS if mode is None else {**self.PARAMS, "range_mode": mode}
                genome = _genome([0.5, 0.5], **params)
                self.assertEqual(G1DListMutatorRealGaussianBlock(genome, pmut=1.0), 1)
                for gene, value in zip(genome.genomeList, expected):
                    self.assertAlmostEqual(gene, value)

    def test_limits_per_gene(self):
        lows, highs = [0, 10, 1], [1, 20, 3]
        for mode in ("clip", "reflect"):
            with self.subTest(mode=mode):
                random.seed(1)
                genome = _genome([0.5, 15, 2] * 5, rangemin=lows, rangemax=highs, block_size=3, gauss_sigma=30,
                                 range_mode=mode)
                self.assertEqual(G1DListMutatorRealGaussianBlock(genome, pmut=1.0), 5)
                for block in _blocks(genome, 3):
                    for gene, low, high in zip(block, lows, highs):
                        self.assertTrue(low <= gene <= high)

    def test_pmut_is_the_rate_per_block(self):
        random.seed(1)
        changed = sum(G1DListMutatorRealGaussianBlock(_genome([0.5] * 100, **self.PARAMS), pmut=0.1)
                      for _ in range(400))
        self.assertAlmostEqual(changed / (400 * 50), 0.1, delta=0.01)

    def test_pmut_0_changes_nothing(self):
        genome = _genome([0.5] * 6, **self.PARAMS)
        state = random.getstate()
        self.assertEqual(G1DListMutatorRealGaussianBlock(genome, pmut=0.0), 0)
        self.assertEqual(genome.genomeList, [0.5] * 6)
        self.assertEqual(random.getstate(), state)

    def test_wrong_parameters(self):
        for wrong in ({"block_size": 4}, {"block_size": 0}, {"gauss_sigma": [0.1]}, {"rangemin": [0, 0, 0]},
                      {"rangemax": [1]}, {"range_mode": "wrap"}):
            with self.subTest(wrong=wrong):
                genome = _genome([0.5] * 6, **{**self.PARAMS, **wrong})
                with self.assertRaises(ValueError):
                    G1DListMutatorRealGaussianBlock(genome, pmut=0.5)


class G1DListMutatorRealRangeBlockTestCase(unittest.TestCase):
    PARAMS = {"rangemin": 0.0, "rangemax": 1.0, "block_size": 2}

    @patch("pyevolve.perturbations.MutatorG1DList.rand_uniform")
    @patch("pyevolve.perturbations.MutatorG1DList.rand_randint")
    def test_moves_one_block_only(self, randint_mock, uniform_mock):
        randint_mock.return_value = 1
        uniform_mock.side_effect = [0.1, 7.0]
        genome = _genome([0.5] * 6, **{**self.PARAMS, "rangemax": [1.0, 10.0]})
        self.assertEqual(G1DListMutatorRealRangeBlock(genome, pmut=1.0), 1)
        self.assertEqual(genome.genomeList, [0.5, 0.5, 0.1, 7.0, 0.5, 0.5])
        randint_mock.assert_called_once_with(0, 2)
        self.assertEqual([call.args for call in uniform_mock.call_args_list], [(0.0, 1.0), (0.0, 10.0)])

    def test_every_block_is_reached_and_stays_in_the_range(self):
        random.seed(1)
        reached = set()
        for _ in range(200):
            genome = _genome([5.0] * 6, **self.PARAMS)
            G1DListMutatorRealRangeBlock(genome, pmut=1.0)
            changed = [i for i, block in enumerate(_blocks(genome, 2)) if block != (5.0, 5.0)]
            self.assertEqual(len(changed), 1)
            self.assertTrue(all(0.0 <= gene <= 1.0 for gene in _blocks(genome, 2)[changed[0]]))
            reached.update(changed)
        self.assertEqual(reached, {0, 1, 2})

    def test_rate(self):
        for params, pmut, expected in (({}, 0.3, 0.3), ({"block_range_rate": 0.1}, 0.9, 0.1),
                                       ({"block_range_rate": 1.0}, 0.0, 0.0), ({"block_range_rate": 0.0}, 0.9, 0.0)):
            with self.subTest(params=params, pmut=pmut):
                random.seed(1)
                genome = _genome([0.5] * 6, **self.PARAMS, **params)
                moved = sum(G1DListMutatorRealRangeBlock(genome, pmut=pmut) for _ in range(4000))
                self.assertAlmostEqual(moved / 4000, expected, delta=0.03 if expected else 0)

    def test_wrong_parameters(self):
        for wrong in ({"block_size": 4}, {"rangemin": [0]}, {"rangemax": [1, 1, 1]}):
            with self.subTest(wrong=wrong):
                with self.assertRaises(ValueError):
                    G1DListMutatorRealRangeBlock(_genome([0.5] * 6, **{**self.PARAMS, **wrong}), pmut=0.5)


class G1DListMutatorSwapBlockTestCase(unittest.TestCase):
    @patch("pyevolve.perturbations.MutatorG1DList.rand_randint")
    def test_exchanges_two_blocks(self, randint_mock):
        # groups [2, 1, 2]: (first draw, second draw) -> the two exchanged blocks
        cases = [(None, 0, 0, (0, 1)), (None, 4, 3, (4, 3)), (None, 2, 2, (2, 3)),
                 ([2, 1, 2], 1, 0, (1, 2)), ([2, 1, 2], 2, 1, (2, 1)), ([2, 1, 2], 2, 2, (2, 3)),
                 ([2, 1, 2], 4, 2, (4, 2))]
        for groups, first, second, (one, other) in cases:
            with self.subTest(groups=groups, first=first, second=second):
                randint_mock.side_effect = [first, second]
                genome = _genome(range(10), block_size=2, block_groups=groups)
                expected = _blocks(genome, 2)
                expected[one], expected[other] = expected[other], expected[one]
                self.assertEqual(G1DListMutatorSwapBlock(genome, pmut=1.0), 1)
                self.assertEqual(_blocks(genome, 2), expected)

    def test_blocks_come_from_different_groups(self):
        groups = [3, 0, 2, 4]
        kinds = [kind for kind, count in enumerate(groups) for _ in range(count)]
        random.seed(1)
        pairs = set()
        for _ in range(2000):
            genome = _genome(range(18), block_size=2, block_groups=groups)
            self.assertEqual(G1DListMutatorSwapBlock(genome, pmut=1.0), 1)
            changed = [i for i, block in enumerate(_blocks(genome, 2)) if block != (2 * i, 2 * i + 1)]
            self.assertEqual(len(changed), 2)
            self.assertNotEqual(kinds[changed[0]], kinds[changed[1]])
            pairs.add(tuple(changed))
        self.assertEqual(len(pairs), 3 * 2 + 3 * 4 + 2 * 4)  # every pair of blocks of different kinds

    def test_nothing_to_exchange(self):
        for genes, groups in ((2, None), (6, [3]), (6, [0, 3])):
            with self.subTest(genes=genes, groups=groups):
                genome = _genome(range(genes), block_size=2, block_groups=groups)
                self.assertEqual(G1DListMutatorSwapBlock(genome, pmut=1.0), 0)
                self.assertEqual(genome.genomeList, list(range(genes)))

    def test_rate(self):
        for params, pmut, expected in (({}, 0.3, 0.3), ({"block_swap_rate": 0.1}, 0.9, 0.1),
                                       ({"block_swap_rate": 1.0}, 0.0, 0.0)):
            with self.subTest(params=params, pmut=pmut):
                random.seed(1)
                genome = _genome(range(6), block_size=2, **params)
                swapped = sum(G1DListMutatorSwapBlock(genome, pmut=pmut) for _ in range(4000))
                self.assertAlmostEqual(swapped / 4000, expected, delta=0.03 if expected else 0)

    def test_wrong_parameters(self):
        for wrong in ({"block_size": 4}, {"block_groups": [1, 1]}, {"block_groups": [4, -1]}, {"block_groups": []}):
            with self.subTest(wrong=wrong):
                with self.assertRaises(ValueError):
                    G1DListMutatorSwapBlock(_genome(range(6), **{"block_size": 2, **wrong}), pmut=0.5)


class MinCostAssignmentTestCase(unittest.TestCase):
    def test_equals_the_best_of_all_permutations(self):
        rng = random.Random(1)
        for size in range(7):
            for draw in (rng.random, lambda: rng.randint(0, 3)):  # the integers give many ties
                for _ in range(15):
                    costs = [[draw() for _ in range(size)] for _ in range(size)]
                    columns = _min_cost_assignment(costs)
                    self.assertEqual(sorted(columns), list(range(size)))
                    best = min(sum(costs[row][column] for row, column in enumerate(permutation))
                               for permutation in itertools.permutations(range(size)))
                    self.assertAlmostEqual(sum(costs[row][column] for row, column in enumerate(columns)), best)

    def test_finds_a_hidden_permutation(self):
        rng = random.Random(2)
        hidden = list(range(100))
        rng.shuffle(hidden)
        costs = [[0.0 if column == hidden[row] else rng.uniform(0.1, 1) for column in range(100)] for row in range(100)]
        self.assertEqual(_min_cost_assignment(costs), hidden)


class G1DListCrossoverMatchedBlockTestCase(unittest.TestCase):
    def setUp(self):
        rng = random.Random(3)
        self.places = [(rng.random(), rng.random()) for _ in range(10)]
        self.params = {"block_size": 2, "block_groups": [4, 6]}
        self.mom = self._parent(self.places)

    def _parent(self, blocks):
        return _genome([gene for block in blocks for gene in block], **self.params)

    def test_the_same_solution_in_another_order_gives_children_equal_to_mom(self):
        small, large = self.places[:4], self.places[4:]
        random.Random(4).shuffle(small)
        random.Random(5).shuffle(large)
        dad = self._parent(small + large)
        self.assertNotEqual(dad.genomeList, self.mom.genomeList)
        for crossover in (None, G1DListCrossoverRealArithmetic):
            with self.subTest(crossover=crossover):
                if crossover is not None:
                    self.mom.setParams(matched_crossover=crossover)
                for child in G1DListCrossoverMatchedBlock(None, mom=self.mom, dad=dad, count=2):
                    for gene, expected in zip(child.genomeList, self.mom.genomeList):
                        self.assertAlmostEqual(gene, expected)

    def test_blocks_stay_in_their_group(self):
        # dad has the same places, but those of the first group are now in the second: no block may cross
        dad = self._parent(self.places[6:] + self.places[:6])
        genes = _matched_genes(self.mom, dad, 2)
        blocks = list(zip(genes[0::2], genes[1::2]))
        self.assertCountEqual(blocks[:4], self.places[6:])
        self.assertCountEqual(blocks[4:], self.places[:6])

    def test_without_groups_all_blocks_are_interchangeable(self):
        self.params = {"block_size": 2}
        mom, dad = self._parent(self.places), self._parent(self.places[::-1])
        self.assertEqual(_matched_genes(mom, dad, 2), mom.genomeList)

    def test_calls_the_crossover_with_the_matched_dad(self):
        rng = random.Random(6)
        dad = self._parent([(rng.random(), rng.random()) for _ in range(10)])
        dad_genes = list(dad.genomeList)
        matched = self._parent([])
        matched.genomeList = _matched_genes(self.mom, dad, 2)
        for count in (1, 2):
            with self.subTest(count=count):
                random.seed(7)
                expected = G1DListCrossoverUniformBlock(None, mom=self.mom, dad=matched, count=count)
                state = random.getstate()
                random.seed(7)
                children = G1DListCrossoverMatchedBlock(None, mom=self.mom, dad=dad, count=count)
                self.assertEqual(random.getstate(), state)  # the matching draws no random numbers
                self.assertEqual([child and child.genomeList for child in children],
                                 [child and child.genomeList for child in expected])
                self.assertEqual(dad.genomeList, dad_genes)

    def test_wrong_parameters(self):
        for wrong in ({"block_size": 3}, {"block_groups": [4, 5]}):
            with self.subTest(wrong=wrong):
                self.mom.setParams(**{**self.params, **wrong})
                with self.assertRaises(ValueError):
                    G1DListCrossoverMatchedBlock(None, mom=self.mom, dad=self._parent(self.places), count=2)


class G1DListCrossoverRegionTestCase(unittest.TestCase):
    PARAMS = {"rangemin": 0.0, "rangemax": 1.0, "block_size": 2}

    def _random_parents(self, rng, blocks, **params):
        return [_genome([rng.random() for _ in range(params["block_size"] * blocks)], **params) for _ in range(2)]

    @patch("pyevolve.perturbations.CrossoverG1DList.rand_uniform")
    def test_worked_example(self, uniform_mock):
        # a vertical line through (0.5, 0.5); (0.4, 0.5) and (0.6, 0.2) are equally close to it
        mom = _genome([0.1, 0.5, 0.4, 0.5, 0.9, 0.5], **self.PARAMS)
        dad = _genome([0.2, 0.2, 0.6, 0.2, 0.8, 0.2], **self.PARAMS)
        for count in (1, 2):
            with self.subTest(count=count):
                uniform_mock.side_effect = [0.5, 0.5, 0.0]
                sister, brother = G1DListCrossoverRegion(None, mom=mom, dad=dad, count=count)
                self.assertEqual(sister.genomeList, [0.4, 0.5, 0.9, 0.5, 0.2, 0.2])
                if count == 1:
                    self.assertIsNone(brother)
                else:
                    self.assertEqual(brother.genomeList, [0.1, 0.5, 0.6, 0.2, 0.8, 0.2])

    @patch("pyevolve.perturbations.CrossoverG1DList.rand_uniform")
    def test_the_angle_is_that_of_the_normal(self, uniform_mock):
        # a horizontal line: the sister gets mom's upper and dad's lower block
        uniform_mock.side_effect = [0.5, 0.5, math.pi / 2]
        mom = _genome([0.1, 0.9, 0.9, 0.1], **self.PARAMS)
        dad = _genome([0.2, 0.8, 0.8, 0.2], **self.PARAMS)
        sister, brother = G1DListCrossoverRegion(None, mom=mom, dad=dad, count=2)
        self.assertEqual(sister.genomeList, [0.1, 0.9, 0.8, 0.2])
        self.assertEqual(brother.genomeList, [0.9, 0.1, 0.2, 0.8])

    def test_children_keep_the_blocks_of_both_parents_in_every_group(self):
        for size, groups in ((2, None), (2, [3, 7]), (3, [4, 0, 6])):
            params = {**self.PARAMS, "block_size": size, "block_groups": groups}
            for seed in range(30):
                with self.subTest(size=size, groups=groups, seed=seed):
                    random.seed(seed)
                    mom, dad = self._random_parents(random, 10, **params)
                    children = G1DListCrossoverRegion(None, mom=mom, dad=dad, count=2)
                    first = 0
                    for count in groups or [10]:
                        group = slice(first, first + count)
                        self.assertCountEqual([block for child in children for block in _blocks(child, size)[group]],
                                              _blocks(mom, size)[group] + _blocks(dad, size)[group])
                        first += count

    def test_equal_parents_give_the_same_solution(self):
        for seed in range(30):
            with self.subTest(seed=seed):
                random.seed(seed)
                mom, _ = self._random_parents(random, 8, **self.PARAMS, block_groups=[3, 5])
                blocks = _blocks(mom, 2)
                dad = _genome([gene for block in blocks[2::-1] + blocks[:2:-1] for gene in block], **mom.internalParams)
                for child in G1DListCrossoverRegion(None, mom=mom, dad=dad, count=2):
                    self.assertCountEqual(_blocks(child, 2)[:3], blocks[:3])
                    self.assertCountEqual(_blocks(child, 2)[3:], blocks[3:])

    def test_children_scores_are_reset(self):
        mom, dad = self._random_parents(random.Random(1), 4, **self.PARAMS)
        mom.score = dad.score = 7.0
        for child in G1DListCrossoverRegion(None, mom=mom, dad=dad, count=2):
            self.assertEqual(child.score, 0.0)

    def test_wrong_parameters(self):
        for wrong in ({"block_size": 1}, {"block_size": 5}, {"block_groups": [2, 2]}, {"rangemax": [1.0]}):
            with self.subTest(wrong=wrong):
                mom, dad = (_genome([0.5] * 6, **{**self.PARAMS, **wrong}) for _ in range(2))
                with self.assertRaises(ValueError):
                    G1DListCrossoverRegion(None, mom=mom, dad=dad, count=2)


class G1DListMutatorVirtualForceBlockTestCase(unittest.TestCase):
    PARAMS = {"rangemin": 0, "rangemax": 100, "block_size": 2, "block_radii": 10}

    def _assert_moves(self, genes, expected, moved, **params):
        genome = _genome(genes, **{**self.PARAMS, **params})
        self.assertEqual(G1DListMutatorVirtualForceBlock(genome, pmut=0.1), moved)
        for gene, value in zip(genome.genomeList, expected):
            self.assertAlmostEqual(gene, value)

    def test_the_first_of_two_overlapping_discs_moves_until_they_touch(self):
        # then the second one is no longer overlapped (distance 20.0, not below the sum of the radii)
        self._assert_moves([50, 50, 60, 50], [40, 50, 60, 50], 1)
        self._assert_moves([50, 50, 50, 58], [50, 38, 50, 58], 1)

    def test_a_disc_between_two_others_gets_the_mean_push(self):
        # pushes of the first disc: 10 to the left (by the second) and 15 up (by the third)
        genome = _genome([50, 50, 60, 50, 50, 45], **self.PARAMS)
        with patch("pyevolve.perturbations.MutatorG1DList._push_apart", wraps=MutatorG1DList._push_apart) as push:
            G1DListMutatorVirtualForceBlock(genome, pmut=1.0)
        self.assertEqual(push.call_count, 3)
        self.assertAlmostEqual(genome[0], 45)
        self.assertAlmostEqual(genome[1], 57.5)

    def test_the_borders_push_inwards(self):
        self._assert_moves([50, 4], [50, 10], 1)
        self._assert_moves([97, 50], [90, 50], 1)
        self._assert_moves([0, 100], [5, 95], 1)  # the mean of 10 to the right and 10 down

    def test_no_overlap_changes_nothing(self):
        self._assert_moves([20, 20, 40, 20, 70, 70], [20, 20, 40, 20, 70, 70], 0)

    def test_discs_at_the_same_place_have_no_direction(self):
        self._assert_moves([50, 50, 50, 50], [50, 50, 50, 50], 0)

    def test_radii_per_group_and_other_genes(self):
        self._assert_moves([50, 50, 7, 60, 50, 8, 90, 50, 9], [45, 50, 7, 60, 50, 8, 90, 50, 9], 1,
                           block_size=3, block_groups=[1, 2], block_radii=[10, 5])

    def test_stays_in_the_range(self):
        random.seed(1)
        genome = _genome([random.uniform(0, 100) for _ in range(60)], **{**self.PARAMS, "block_radii": 40})
        for _ in range(20):
            G1DListMutatorVirtualForceBlock(genome, pmut=1.0)
            self.assertTrue(all(0 <= gene <= 100 for gene in genome.genomeList))

    def test_rate(self):
        for rate, pmut, expected in ((0.3, 0.9, 0.3), (1.0, 0.0, 0.0), (0.0, 0.9, 0.0)):
            with self.subTest(rate=rate, pmut=pmut):
                random.seed(1)
                calls = sum(G1DListMutatorVirtualForceBlock(_genome([5, 50], **self.PARAMS, block_force_rate=rate),
                                                            pmut=pmut) for _ in range(4000))
                self.assertAlmostEqual(calls / 4000, expected, delta=0.03 if expected else 0)

    def test_wrong_parameters(self):
        for wrong in ({"block_size": 1}, {"block_size": 4}, {"block_radii": None}, {"block_radii": [1, 2]},
                      {"block_groups": [1, 1]}, {"rangemin": [0]}):
            with self.subTest(wrong=wrong):
                genome = _genome([50] * 6, **{**self.PARAMS, **wrong})
                with self.assertRaises(ValueError):
                    G1DListMutatorVirtualForceBlock(genome, pmut=0.5)


if __name__ == "__main__":
    unittest.main()
