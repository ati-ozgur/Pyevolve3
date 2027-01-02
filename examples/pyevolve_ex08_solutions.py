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
With the default settings the average is 0.11, which is nearly 0 for steps of about 10.
With `gauss_mu=2` it is 2.03, so the mutation pushes every gene upwards.
With a step size of 1, nothing changes in 38.2% of the cases: the step is a real number, and every step shorter than 0.5 is rounded to 0.
Until version 0.9 the fraction was cut off, and then it was 68%.
So leave `gauss_mu` at 0, and choose a step size larger than 1, or more mutations.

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

**8.3, exercise 1: the population size without mutation.**
With 20 individuals the search stops at 82.8 ones, with 50 at 97.7, and with 200 it reaches 100.0.
Without mutation, all genes must come from the first population, and small populations lose more of them by chance.
So mutation is also an insurance for small populations.

**8.3, exercise 2: more time for mutation.**
Nearly: it has 99.9 ones after 400 generations.
Mutation alone can reach every solution, it only needs more time.
Crossover alone cannot, however long it runs.

**8.3, exercise 3: the default mutator.**
With the default mutator (swap), a gene is 36.7 away from its goal on average, and with `G1DListMutatorIntegerRange` only 12.2.
Swap brings 0.0 new numbers, and the other one 7.1 of 20.
So always choose a mutator that fits your genes.
Pyevolve prints a warning here, because a `G1DList` of numbers uses the default mutator.
"""  # noqa: E501
import random
from math import cos, pi
from statistics import mean

import pyevolve_ex08_1_step_size as steps
import pyevolve_ex08_2_mutation_rate as rates
import pyevolve_ex08_3_what_each_operator_does as operators

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.MutatorBinary import G1DBinaryStringMutatorFlip
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorIntegerGaussian, G1DListMutatorIntegerRange
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament

OWN_GOALS = range(0, 1000, 50)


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
    for name, params in (("default", {}), ("mu 2", {"gauss_mu": 2}), ("sigma 1", {"gauss_sigma": 1})):
        results = integer_steps(**params)
        print("8.1, 3 %-7s average %.2f, no change %.1f%%" % (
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


def run_own_goals(seed, mutator=None):
    """Returns the average error of a gene, and how many numbers were not in the first population"""
    genome = G1DList(len(OWN_GOALS))
    genome.setParams(rangemin=0, rangemax=999)
    genome.evaluator.set(lambda genes: mean(abs(gene - goal) for gene, goal in zip(genes, OWN_GOALS)))
    if mutator is not None:
        genome.mutator.set(mutator)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(50)
    ga.setGenerations(300)
    ga.setGeneMutationRate(1 / len(OWN_GOALS))
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    first = set()

    def remember_first(engine):
        if engine.getCurrentGeneration() == 0:
            first.update(gene for individual in engine.getPopulation() for gene in individual)

    ga.stepCallback.set(remember_first)
    ga.evolve(freq_stats=0)
    best = ga.bestIndividual()
    return best.score, sum(gene not in first for gene in best)


def solve_each_operator():
    for population in (20, 50, 200):
        print("8.3, 1 only crossover, %3d individuals: %.1f ones" % (
            population, operators.average_run(True, False, population=population)[0][-1]))
    print("8.3, 2 only mutation, 400 generations: %.1f ones" % (
        operators.average_run(False, True, generations=400)[0][-1]))
    for name, mutator in (("default (swap)", None), ("integer range", G1DListMutatorIntegerRange)):
        errors, new = zip(*(run_own_goals(seed, mutator) for seed in operators.SEEDS))
        print("8.3, 3 %-14s error per gene %.1f, new numbers %.1f" % (name, mean(errors), mean(new)))


if __name__ == "__main__":
    solve_step_size()
    solve_mutation_rate()
    solve_each_operator()
