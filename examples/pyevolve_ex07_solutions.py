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

**7.2, exercise 1: why it is a trap.**
With a 0 in front, the other 3 bits give 1.500 points on average, and with a 1 in front only 1.125.
So for every single bit 0 looks better, although the best group has only ones.
Selection looks at the whole score, and it pushes the population towards 0000.
Such a problem is called *deceptive*.

**7.2, exercise 2: bits that do not depend on each other.**
Now uniform crossover is the fastest: it has 7.5 solved groups after 7 generations, and one-point and two-point crossover after 9.
Without crossover it takes 27 generations.
Nothing can be broken here, so mixing more is better.

**7.2, exercise 3: the population size.**
One-point crossover solves 5.0, 6.2 and 8.0 groups with 50, 100 and 400 individuals.
A large first population contains more solved groups, and the crossover only has to collect them.
Uniform crossover solves 2.8, 2.8 and 2.0 groups: more individuals do not help an operator that breaks what they have found.

**7.3, exercise 1: near or far children.**
With 2, the children lie far from their parents, and the GA also reaches the goal outside: the distance is 0.5 instead of 36.9.
With 50, they stay so close that SBX behaves like uniform crossover (51.4 and 51.8).
For a goal inside, 2 is a little worse than 10 (0.4 and 0.3): large steps explore better and finish worse.

**7.3, exercise 2: line recombination.**
Now 34% of the children are outside, but the distance to the goal outside is still 109.1.
It can only walk along the line through both parents, and this line seldom points to the goal.

**7.3, exercise 3: SBX that changes half of the genes.**
Now 44% of the children are outside instead of 75%, and the distance to the goal outside is 49.5 instead of 36.9.
For the goal inside, both end at 0.3.
So "we used SBX" does not say enough in an article: write also the library and the distribution index.
"""  # noqa: E501
import random
from itertools import product
from statistics import mean
from unittest.mock import patch

import pyevolve_ex07_1_cut_and_mix as mix
import pyevolve_ex07_2_does_the_cut_matter as cut
import pyevolve_ex07_3_real_crossover as real

from pyevolve import Consts
from pyevolve.perturbations.CrossoverG1DList import G1DListCrossoverRealSBX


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


def average_points(first_bit):
    """The average points of all groups with this first bit"""
    return mean(cut.trap(first_bit + sum(others)) for others in product((0, 1), repeat=cut.SIZE - 1))


def solve_does_the_cut_matter():
    print("7.2, average points with a 0 in front %.3f, with a 1 in front %.3f" % (average_points(0), average_points(1)))
    neighbours = cut.PLACES["neighbours"]
    for name, crossover in cut.CROSSOVERS.items():
        solved = cut.average_run(crossover, neighbours, points=lambda ones: ones)
        print("7.2, OneMax, %-12s 7.5 solved groups after %d generations" % (
            name, next(generation for generation, groups in enumerate(solved) if groups >= 7.5)))
    for population in (50, 100, 400):
        print("7.2, %3d individuals: one-point %.1f, uniform %.1f solved groups" % (population, *(
            cut.average_run(cut.CROSSOVERS[name], neighbours, population=population)[-1]
            for name in ("one-point", "uniform"))))


def line_recombination(genome, **args):
    """Arithmetic crossover with weights between -0.25 and 1.25, cut off at the range"""
    mom, dad = args["mom"], args["dad"]
    low, high = mom.getParam("rangemin"), mom.getParam("rangemax")
    children = (mom.clone(), dad.clone())
    for child in children:
        weight = random.uniform(-0.25, 1.25)
        child[:] = [min(high, max(low, weight * a + (1 - weight) * b)) for a, b in zip(mom, dad)]
    return children


def half_sbx(genome, **args):
    """SBX that crosses each gene only with a chance of 50%"""
    mom, dad = args["mom"], args["dad"]
    sister, brother = G1DListCrossoverRealSBX(genome, mom=mom, dad=dad, count=2)
    for gene in range(len(mom)):
        if random.random() < 0.5:
            sister[gene], brother[gene] = mom[gene], dad[gene]
    return sister, brother


def solve_real_crossover():
    for index in (2, 50):
        with patch.object(Consts, "CDefG1DListSBXEtac", index):
            real.report({"7.3, SBX, %d" % index: G1DListCrossoverRealSBX})
    real.report({"7.3, line": line_recombination, "7.3, half SBX": half_sbx})


if __name__ == "__main__":
    solve_cut_and_mix()
    solve_does_the_cut_matter()
    solve_real_crossover()
