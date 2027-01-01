"""Golden-output tests for the mutators whose mutation rate has two meanings.

These mutators give every gene its own chance while the rate times the number of genes is below 1, and make a fixed number of mutations from 1 on.
``tests/data/mutator_golden.json`` holds their results for seeded genomes at rates on both sides of this switch, recorded before `GSimpleGA.setGeneMutationRate` and `GSimpleGA.setGenomeMutationCount` were added.
`GSimpleGA.setMutationRate` must keep these results and the random draws, or older experiments could not be repeated.

``python tests/test_mutators_golden.py`` records the file again; do this only when a mutator is changed on purpose.
"""  # noqa: E501

import json
import random
from pathlib import Path
from unittest import TestCase

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations import MutatorBinary, MutatorG1DList, MutatorG2DList, MutatorTree
from pyevolve.representations import GAllele, GTree
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.representations.G1DList import G1DList
from pyevolve.representations.G2DBinaryString import G2DBinaryString
from pyevolve.representations.G2DList import G2DList

GOLDEN_FILE = Path(__file__).parent / "data" / "mutator_golden.json"
HEIGHT, WIDTH = 3, 4
GENES = HEIGHT * WIDTH  # every genome has this many genes or nodes
RATES = [0.05, 1 / GENES, 1.5 / GENES, 2.5 / GENES, 0.5]  # 0.6, 1, 1.5, 2.5 and 6 mutations
SEEDS = range(4)
FUNCTION_SET = {"add": 2, "sub": 2, "sqrt": 1, "neg": 1}
TERMINALS = ["a", "b", "c"]


def make_engine():
    """A GA engine that only holds the settings of genetic programming"""
    engine = GSimpleGA.GSimpleGA(G1DList(1))
    engine.setParams(gp_terminals=TERMINALS, gp_function_set=FUNCTION_SET)
    return engine


def flat(genome):
    """All genes or nodes of a genome in a list, real numbers rounded"""
    if hasattr(genome, "nodes_list"):
        genes = [node.getData() for node in genome.nodes_list]
    elif hasattr(genome, "getHeight"):
        genes = [genome[i][j] for i in range(genome.getHeight()) for j in range(genome.getWidth())]
    else:
        genes = list(genome)
    return [round(gene, 9) if isinstance(gene, float) else gene for gene in genes]


def make_binary_1d(generator):
    genome = G1DBinaryString(GENES)
    genome.genomeList = [generator.randint(0, 1) for _ in range(GENES)]
    return genome


def make_binary_2d(generator):
    genome = G2DBinaryString(HEIGHT, WIDTH)
    genome.genomeString = [[generator.randint(0, 1) for _ in range(WIDTH)] for _ in range(HEIGHT)]
    return genome


def set_list_params(genome):
    alleles = GAllele.GAlleles([GAllele.GAlleleRange(0, 100, real=True)], homogeneous=True)
    genome.setParams(rangemin=0, rangemax=100, gauss_mu=0, gauss_sigma=10, allele=alleles)
    return genome


def make_list_1d(generator):
    genome = G1DList(GENES)
    genome.genomeList = [generator.randint(0, 100) for _ in range(GENES)]
    return set_list_params(genome)


def make_bit_list(generator):
    genome = G1DList(GENES)
    genome.genomeList = [generator.randint(0, 1) for _ in range(GENES)]
    return genome


def make_list_2d(generator):
    genome = G2DList(HEIGHT, WIDTH)
    genome.genomeList = [[generator.randint(0, 100) for _ in range(WIDTH)] for _ in range(HEIGHT)]
    return set_list_params(genome)


def grow(genome, make_node):
    """Fill a tree: node 0 is the root, and the parent of node i is node (i - 1) // 2"""
    nodes = []
    for index in range(GENES):
        parent = nodes[(index - 1) // 2] if nodes else None
        nodes.append(make_node(index, parent))
        if parent is not None:
            parent.addChild(nodes[-1])
    genome.setRoot(nodes[0])
    genome.processNodes()
    return genome


def make_tree(generator):
    genome = grow(GTree.GTree(), lambda index, parent: GTree.GTreeNode(generator.randint(0, 100), parent))
    genome.setParams(rangemin=0, rangemax=100, gauss_mu=0, gauss_sigma=10)
    return genome


def make_program(generator):
    def make_node(index, parent):
        children = sum((child - 1) // 2 == index for child in range(1, GENES))
        if children == 0:
            return GTree.GTreeNodeGP(generator.choice(TERMINALS), Consts.nodeType["TERMINAL"], parent)
        names = [name for name, arguments in FUNCTION_SET.items() if arguments == children]
        return GTree.GTreeNodeGP(generator.choice(names), Consts.nodeType["NONTERMINAL"], parent)
    return grow(GTree.GTreeGP(), make_node)


MUTATORS = {
    MutatorBinary.G1DBinaryStringMutatorSwap: make_binary_1d,
    MutatorBinary.G1DBinaryStringMutatorFlip: make_binary_1d,
    MutatorBinary.G2DBinaryStringMutatorSwap: make_binary_2d,
    MutatorBinary.G2DBinaryStringMutatorFlip: make_binary_2d,
    MutatorG1DList.G1DListMutatorSwap: make_list_1d,
    MutatorG1DList.G1DListMutatorIntegerRange: make_list_1d,
    MutatorG1DList.G1DListMutatorRealRange: make_list_1d,
    MutatorG1DList.G1DListMutatorIntegerGaussianGradient: make_list_1d,
    MutatorG1DList.G1DListMutatorIntegerGaussian: make_list_1d,
    MutatorG1DList.G1DListMutatorRealGaussian: make_list_1d,
    MutatorG1DList.G1DListMutatorRealGaussianGradient: make_list_1d,
    MutatorG1DList.G1DListMutatorIntegerBinary: make_bit_list,
    MutatorG1DList.G1DListMutatorAllele: make_list_1d,
    MutatorG1DList.G1DListMutatorAlleleGaussian: make_list_1d,
    MutatorG2DList.G2DListMutatorSwap: make_list_2d,
    MutatorG2DList.G2DListMutatorIntegerRange: make_list_2d,
    MutatorG2DList.G2DListMutatorIntegerGaussianGradient: make_list_2d,
    MutatorG2DList.G2DListMutatorIntegerGaussian: make_list_2d,
    MutatorG2DList.G2DListMutatorAllele: make_list_2d,
    MutatorG2DList.G2DListMutatorRealGaussian: make_list_2d,
    MutatorG2DList.G2DListMutatorRealGaussianGradient: make_list_2d,
    MutatorTree.GTreeMutatorSwap: make_tree,
    MutatorTree.GTreeMutatorIntegerRange: make_tree,
    MutatorTree.GTreeMutatorRealRange: make_tree,
    MutatorTree.GTreeMutatorIntegerGaussian: make_tree,
    MutatorTree.GTreeMutatorRealGaussian: make_tree,
    MutatorTree.GTreeGPMutatorOperation: make_program,
}


def run_case(mutator, rate, seed, engine):
    """Mutate one seeded genome; return its genes, the returned count and the next random number"""
    genome = MUTATORS[mutator](random.Random(seed))
    random.seed(seed)
    count = mutator(genome, pmut=rate, ga_engine=engine)
    return [flat(genome), count, random.randrange(10 ** 6)]


def run_all():
    engine = make_engine()
    return {mutator.__name__: [run_case(mutator, rate, seed, engine) for rate in RATES for seed in SEEDS]
            for mutator in MUTATORS}


class MutatorGoldenTestCase(TestCase):
    def test_the_mixed_mutation_rate_keeps_its_results(self):
        golden = json.loads(GOLDEN_FILE.read_text())
        results = run_all()
        self.assertEqual(list(results), list(golden))
        for name, cases in results.items():
            with self.subTest(mutator=name):
                self.assertEqual(cases, golden[name])


if __name__ == "__main__":
    lines = [f"{json.dumps(name)}: {json.dumps(cases)}" for name, cases in run_all().items()]
    GOLDEN_FILE.write_text("{\n" + ",\n".join(lines) + "\n}\n")
