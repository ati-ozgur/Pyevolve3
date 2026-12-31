"""Every crossover of the list and binary string genomes leaves its parents unchanged.

The parents are the selected individuals of the current population: a crossover that changes their genes leaves them with scores of other genes, which later selections and the elitism of the same generation then use.
Up to version 0.8 `G1DListCrossoverRealSBX` swapped genes of its parents in place.
"""  # noqa: E501
import copy
import inspect
import random
import unittest

from pyevolve.perturbations import CrossoverBinary, CrossoverG1DList, CrossoverG2DList
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.representations.G1DList import G1DList
from pyevolve.representations.G2DBinaryString import G2DBinaryString
from pyevolve.representations.G2DList import G2DList


def _crossovers(module, prefix):
    return [(name, function) for name, function in inspect.getmembers(module, inspect.isfunction)
            if name.startswith(prefix) and function.__module__ == module.__name__]


def _g1dlist(rng):
    genome = G1DList(5)
    genome.genomeList = [rng.uniform(0.0, 1000.0) for _ in range(5)]
    genome.setParams(rangemin=0.0, rangemax=1000.0)
    return genome


def _g1dlist_blocks(rng):
    genome = G1DList(6)
    genome.genomeList = [rng.uniform(0.0, 1000.0) for _ in range(6)]
    genome.setParams(rangemin=0.0, rangemax=1000.0, block_size=2)
    return genome


# crossovers that do not work on the genome of their row in CASES
OWN_GENOMES = {"G1DListCrossoverRegion": _g1dlist_blocks}


def _g2dlist(rng):
    genome = G2DList(4, 3)
    genome.genomeList = [[rng.uniform(0.0, 1000.0) for _ in range(3)] for _ in range(4)]
    return genome


def _g1dbinary(rng):
    genome = G1DBinaryString(6)
    genome.genomeList = [rng.randint(0, 1) for _ in range(6)]
    return genome


def _g2dbinary(rng):
    genome = G2DBinaryString(4, 3)
    genome.genomeString = [[rng.randint(0, 1) for _ in range(3)] for _ in range(4)]
    return genome


CASES = [
    (CrossoverG1DList, "G1DListCrossover", _g1dlist, "genomeList"),
    (CrossoverG2DList, "G2DListCrossover", _g2dlist, "genomeList"),
    (CrossoverBinary, "G1DBinaryStringX", _g1dbinary, "genomeList"),
    (CrossoverBinary, "G2DBinaryStringX", _g2dbinary, "genomeString"),
]


class CrossoverParentsUnchangedTestCase(unittest.TestCase):
    def test_sweep_finds_the_crossovers(self):
        names = {name for module, prefix, _, _ in CASES for name, _ in _crossovers(module, prefix)}
        self.assertIn("G1DListCrossoverRealSBX", names)
        self.assertIn("G1DListCrossoverRealArithmetic", names)
        self.assertIn("G1DListCrossoverUniformBlock", names)
        self.assertIn("G1DListCrossoverMatchedBlock", names)
        self.assertIn("G1DListCrossoverRegion", names)
        self.assertIn("G2DListCrossoverSingleHPoint", names)
        self.assertEqual(len(names), 17)

    def test_parents_unchanged(self):
        for module, prefix, make, attribute in CASES:
            for name, crossover in _crossovers(module, prefix):
                for count in (1, 2):
                    for seed in range(20):
                        with self.subTest(crossover=name, count=count, seed=seed):
                            rng = random.Random(seed)
                            make_genome = OWN_GENOMES.get(name, make)
                            mom, dad = make_genome(rng), make_genome(rng)
                            mom_genes = copy.deepcopy(getattr(mom, attribute))
                            dad_genes = copy.deepcopy(getattr(dad, attribute))
                            random.seed(seed)
                            sister, brother = crossover(None, mom=mom, dad=dad, count=count)
                            self.assertEqual(getattr(mom, attribute), mom_genes)
                            self.assertEqual(getattr(dad, attribute), dad_genes)
                            self.assertIsNot(sister, mom)
                            self.assertIsNot(brother, dad)


if __name__ == "__main__":
    unittest.main()
