"""Solutions of the exercises of chapter 8, mutation.

**8.1, exercise 1: too fast and too slow.**
With 10%, the steps are too small before the goal is near: the distance stays at 22.03 after generation 100.
With 1%, the steps are still large at the end, and the distance is 1.10 (4%: 0.01).
The right speed depends on the number of generations, so it is one more setting to choose.

**8.1, exercise 2: many valleys.**
The medium steps are the best (9.13), and the shrinking steps end at 16.35.
The deepest valley has the score 0, and the next valley is 5 away.
Small steps cannot jump over the hill between two valleys, so they stay where they are (128.48).
The shrinking steps could jump at the start, but after generation 100 they are too small and nearly nothing changes any more (17.64 and 16.35).
So the best step size depends on the landscape, and on this one it pays to go on exploring.

**8.1, exercise 3: integer steps.**
With the default settings the average is 2.03 and not 0, so the mutation pushes every gene upwards.
With an average of 0 and a step size of 1, nothing changes in 68.1% of the cases: the step is a real number, and its fraction is cut off.
So set `gauss_mu=0`, and a step size clearly larger than 1.

**8.2, exercise 1: fewer genes.**
The best rates are 0.01 and 0.03 (100%), and 0.1 is nearly as good (99.0%), although it was far too high for 100 bits.
The rule says 1 / 20 = 0.05, which lies between them.
So the best rate goes up when the number of genes goes down: never copy a rate from an article without looking at the length.

**8.2, exercise 2: three settings.**
With the chance per gene, 36.8% of the children get no mutation, and others get two or more.
With the other two settings every child gets exactly one.
With crossover the results are 99.7, 99.0 and 99.0, and without crossover 84.3, 85.9 and 85.9.
`setMutationRate(0.01)` gives the same results as one mutation per child, because 0.01 x 100 = 1.
The difference is small here, but write in an article which setting you used.

**8.2, exercise 3: without elitism.**
High rates suffer most: with crossover, 0.1 falls from 77.2% to 70.2% and 0.5 from 67.0% to 61.1%.
Low rates lose only about half a point, because many children are still good copies of their parents.
Elitism keeps one good individual safe from mutation, so it hides a rate that is too high.
"""  # noqa: E501
import random
from math import cos, pi
from statistics import mean

import pyevolve_ex08_1_step_size as steps
import pyevolve_ex08_2_mutation_rate as rates

from pyevolve.perturbations.MutatorBinary import G1DBinaryStringMutatorFlip
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorIntegerGaussian
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.representations.G1DList import G1DList


def valleys(genes):
    """A landscape with a valley every 5 steps; the deepest one is at 10 in every gene"""
    places = [(gene - 10) / 5 for gene in genes]
    return sum(place ** 2 + 10 - 10 * cos(2 * pi * place) for place in places)


def integer_steps(**params):
    """Mutates the integer 0 many times"""
    random.seed(1)
    genome = G1DList(1)
    genome.setParams(rangemin=-1000, rangemax=1000, **params)
    results = []
    for _ in range(20000):
        genome.genomeList = [0]
        G1DListMutatorIntegerGaussian(genome, pmut=1.0, ga_engine=None)
        results.append(genome[0])
    return results


def solve_step_size():
    print("8.1, 1 other speeds")
    steps.report(steps.compare({
        "10% smaller": lambda generation: 20 * 0.90 ** generation,
        "1% smaller": lambda generation: 20 * 0.99 ** generation}))
    print("8.1, 2 many valleys")
    steps.report(steps.compare(steps.STEPS, valleys))
    for name, params in (("default", {}), ("mu 0, sigma 1", {"gauss_mu": 0, "gauss_sigma": 1})):
        results = integer_steps(**params)
        print("8.1, 3 %-13s average %.2f, no change %.1f%%" % (
            name, mean(results), 100 * results.count(0) / len(results)))


def unchanged_children(children=20000):
    """The share of children without a mutation, in percent, with a chance of 0.01 for each of 100 genes"""
    random.seed(1)
    unchanged = 0
    for _ in range(children):
        genome = G1DBinaryString(rates.BITS)
        genome.genomeList = [0] * rates.BITS
        G1DBinaryStringMutatorFlip(genome, pmut=0.01, per_gene=True, ga_engine=None)
        unchanged += sum(genome) == 0
    return 100 * unchanged / children


def solve_mutation_rate():
    print("8.2, 1 with 20 bits")
    rates.report({"without crossover": rates.try_rates(crossover=False, bits=20)})
    print("8.2, 2 children without a mutation: %.1f%%" % unchanged_children())
    for name, set_mutation in (("chance per gene", lambda ga: ga.setGeneMutationRate(0.01)),
                               ("one per child", lambda ga: ga.setGenomeMutationCount(1)),
                               ("setMutationRate", lambda ga: ga.setMutationRate(0.01))):
        print("8.2, 2 %-15s with crossover %.1f, without crossover %.1f" % (
            name, rates.average(set_mutation), rates.average(set_mutation, crossover=False)))
    print("8.2, 3 without elitism")
    rates.report({"with crossover": rates.try_rates(elitism=False),
                  "without crossover": rates.try_rates(elitism=False, crossover=False)})


if __name__ == "__main__":
    solve_step_size()
    solve_mutation_rate()
