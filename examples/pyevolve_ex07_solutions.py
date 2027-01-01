"""Solutions of the exercises of chapter 7, crossover.

**7.1, exercise 1: one-point by hand.**
Gene 1 and gene 2 are separated only by the first of the 11 cuts, so they stay together in 10 of 11 cases, 91%.
Gene 1 and gene k are separated by k - 1 cuts, so the chance to stay together is (12 - k) / 11.
For gene 12 this is 0: every cut separates the two ends.

**7.1, exercise 2: copies.**
One-point crossover never makes a copy, two-point crossover in 9.1% of the cases and uniform crossover in 0.1%.
The two cuts of two-point crossover are at the same place in 1 of 11 cases, and then there is no middle part.
Uniform crossover needs 12 equal coins for a copy.

**7.1, exercise 3: two-point crossover of a book.**
Gene 1 and gene 12 now stay together in 84.6% of the cases instead of 100%: if one cut is before gene 1, the crossover has only one real cut.
So this version is a mix of one-point and two-point crossover.
8.2% of the children are copies.
The difference is small, but write in your article which version you used.

**7.1, exercise 4: another coin.**
Now 1.2 genes of a child come from dad on average, and 28.3% of the children are copies of mom.
The chance that no coin says "dad" is 0.9 to the power of 12, which is 28.2%.
A small chance makes small changes, like a mutation that takes its new genes from another individual.
"""  # noqa: E501
import random
from statistics import mean
from unittest.mock import patch

import pyevolve_ex07_1_cut_and_mix as mix

from pyevolve import Consts


def two_point_of_the_book(genome, **args):
    """Two-point crossover of Luke's book: a cut can also be before the first gene"""
    mom, dad = args["mom"], args["dad"]
    sister, brother = mom.clone(), dad.clone()
    start, end = sorted(random.randrange(len(mom)) for _ in range(2))
    sister[start:end], brother[start:end] = dad[start:end], mom[start:end]
    return sister, brother


def describe_children(name, crossover):
    children = mix.make_children(crossover, mix.CHILDREN)
    from_dad = [sum(child) for child in children]
    print("7.1, %-22s copies %4.1f%%, genes from dad %.1f, gene 12 with gene 1 %5.1f%%" % (
        name, 100 * mean(genes in (0, mix.GENES) for genes in from_dad), mean(from_dad), mix.same_parent(children)[-1]))


def solve_cut_and_mix():
    print("7.1, one-point by hand     %s" % " ".join("%.0f" % (100 * (12 - gene) / 11) for gene in range(1, 13)))
    for name, crossover in mix.CROSSOVERS.items():
        describe_children(name, crossover)
    describe_children("two-point of the book", two_point_of_the_book)
    with patch.object(Consts, "CDefG1DBinaryStringUniformProb", 0.1):
        describe_children("uniform, chance 0.1", mix.CROSSOVERS["uniform"])


if __name__ == "__main__":
    solve_cut_and_mix()
