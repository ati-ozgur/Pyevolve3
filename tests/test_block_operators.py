"""The block operators of `G1DList`: a block of `block_size` neighbouring genes is one unit."""
import random
import unittest
from unittest.mock import patch

from pyevolve.perturbations.CrossoverG1DList import G1DListCrossoverUniform, G1DListCrossoverUniformBlock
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


if __name__ == "__main__":
    unittest.main()
