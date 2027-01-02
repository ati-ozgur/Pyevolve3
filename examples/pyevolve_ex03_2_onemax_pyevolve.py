"""The same GA as in lesson 3.1, now with Pyevolve: OneMax with 50 bits.

**The idea.**
Every function of lesson 3.1 has its place in the library, and every number its setting:

| By hand | Pyevolve |
|---|---|
| the list of bits | `G1DBinaryString(50)` |
| `select` | `ga.selector.set(SelectorTournament)`, `tournamentPool` |
| `crossover`, `CROSSOVER_RATE` | `genome.crossover.set(G1DBinaryStringXSinglePoint)`, `ga.setCrossoverRate` |
| `mutate`, `MUTATION_RATE` | `genome.mutator.set(G1DBinaryStringMutatorFlip)`, `ga.setGeneMutationRate` |
| elitism | on by default, for one individual |
| stop at 50 ones | `RawScoreCriteria` with `bestrawscore` |

**Pyevolve and the books.**
`ga.setGeneMutationRate` gives every gene its own chance to mutate, as in lesson 3.1 and in most books.
Older programs use `ga.setMutationRate`, which stays only so that they give the same results: with many genes it means something else ([more](/mutation_rate.md)).

**What to look for.**
Both programs are the same algorithm, so over 30 seeds they need about the same number of generations::

    by hand   average 28.6, standard deviation 3.9, from 22 to 37
    Pyevolve  average 27.9, standard deviation 4.0, from 21 to 35

Single runs differ, because the two programs draw their random numbers in a different order.
So never compare two algorithms by one run each.

**Exercise** ([solution](/examples/03_first_ga/ex03_solutions.md)):

1. Try the mutation rates 0.001, 0.01 and 0.1.
   Which one is best, and what happens with 0.1?
"""  # noqa: E501
from statistics import mean, stdev

import pyevolve_ex03_1_onemax_by_hand as by_hand

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverBinary import G1DBinaryStringXSinglePoint
from pyevolve.perturbations.MutatorBinary import G1DBinaryStringMutatorFlip
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import SelectorTournament

SEEDS = range(1, 31)


def fitness(genome):
    return sum(genome)


def make_ga(seed):
    """The GA, ready to run"""
    genome = G1DBinaryString(by_hand.BITS)
    genome.evaluator.set(fitness)
    genome.crossover.set(G1DBinaryStringXSinglePoint)
    genome.mutator.set(G1DBinaryStringMutatorFlip)
    genome.setParams(bestrawscore=by_hand.BITS)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(by_hand.POPULATION_SIZE)
    ga.setGenerations(by_hand.MAX_GENERATIONS)
    ga.setCrossoverRate(by_hand.CROSSOVER_RATE)
    ga.setGeneMutationRate(by_hand.MUTATION_RATE)
    ga.selector.set(SelectorTournament)
    ga.getPopulation().setParams(tournamentPool=by_hand.TOURNAMENT_SIZE)
    ga.setSortType(Consts.sortType["raw"])  # the tournament compares the raw scores, without scaling
    ga.terminationCriteria.set(GSimpleGA.RawScoreCriteria)  # stop at bestrawscore
    return ga


def run(seed, freq_stats=0):
    """Returns (generations, best individual)"""
    ga = make_ga(seed)
    ga.evolve(freq_stats=freq_stats)
    return ga.getCurrentGeneration(), ga.bestIndividual()


if __name__ == "__main__":
    run(seed=1, freq_stats=5)
    print("Generations until all %d bits are 1, over %d seeds:" % (by_hand.BITS, len(SEEDS)))
    for name, function in (("by hand", by_hand.run), ("Pyevolve", run)):
        generations = [function(seed)[0] for seed in SEEDS]
        print("%-8s  average %.1f, standard deviation %.1f, from %d to %d" % (
            name, mean(generations), stdev(generations), min(generations), max(generations)))
