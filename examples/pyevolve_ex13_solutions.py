"""Solutions of the exercises of chapter 13, permutations and the travelling salesman.

**13.1, exercise 1: a broken child.**
The child is 0 1 2 0 2 4: the cities 0 and 2 come twice, and 3 and 5 are missing.
Repaired, it is 0 1 2 3 5 4.

**13.1, exercise 2: how many children are legal?**
A child is legal if the cities before the cut are the same in both parents, in any order.
After one city the chance is 1/4, after two cities 1/6 (there are 6 pairs), and after three cities 1/4.
The average is 22.2%, and we counted 22.36%.

**13.1, exercise 3: random keys.**
No: the tours have the length 11767, which is better than with CX and worse than with all others.
Every child is legal, but a small change of one number can move a city far away in the tour, and the crossover keeps numbers and not steps.
Legal children are not enough, they must also be similar to their parents.

**13.11, exercise 1: how much local search?**

| Setting | Longer than the optimum | Runs with the optimum |
|---|---|---|
| 10 individuals | 0.84% | 3 of 30 |
| 20 individuals | 0.66% | 1 of 30 |
| 40 individuals | 0.93% | 1 of 30 |
| 20 individuals, 2-opt for a quarter | 1.13% | 2 of 30 |

All of them are much better than the GA alone (9.34%), and the differences between them are small.
The local search decides, and its exact dose matters less.

**13.11, exercise 2: learning without inheritance.**
It reaches only 4.38%, as the restarts do.
The individuals get a good score for what they *could* be, but their children start again from the unimproved genome.
In biology, parents do not write into their genes what they have learned: this is the theory of Darwin and Baldwin.
The theory of Lamarck, that they do, is wrong in nature, but it works well in a program.

**13.11, exercise 3: your own project.**
Often the mutation is a good start: try all small changes of this kind and keep the best one, or the first one that helps.
The staff rostering of lesson 12.5 has such changes: replace, swap and balance.
"""  # noqa: E501
from statistics import mean

import pyevolve_ex13_11_hybrid_ga as hybrid
import pyevolve_ex13_1_why_tours_break as tours

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorReal
from pyevolve.perturbations.CrossoverG1DList import G1DListCrossoverSinglePoint
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealGaussian
from pyevolve.planning import run_parallel
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament


def tour_of_keys(keys):
    """Random keys: the cities in the order of their numbers, so every genome is a legal tour"""
    return sorted(range(len(keys)), key=keys.__getitem__)


def run_keys(seed):
    """The GA of the lesson with random keys and the operators for real genes"""
    genome = G1DList(len(tours.CITIES))
    genome.setParams(rangemin=0, rangemax=1, gauss_mu=0, gauss_sigma=0.1)
    genome.initializator.set(G1DListInitializatorReal)
    genome.evaluator.set(lambda chromosome: tours.length(tour_of_keys(chromosome.genomeList)))
    genome.crossover.set(G1DListCrossoverSinglePoint)
    genome.mutator.set(G1DListMutatorRealGaussian)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(100)
    ga.setGenerations(300)
    ga.setGeneMutationRate(1 / len(tours.CITIES))
    ga.selector.set(SelectorTournament)
    ga.getPopulation().setParams(tournamentPool=3)
    ga.setSortType(Consts.sortType["raw"])
    ga.evolve(freq_stats=0)
    return ga.bestIndividual().score


def solve_why_tours_break():
    child = [0, 1, 2, 3, 4, 5][:3] + [3, 5, 1, 0, 2, 4][3:]
    print("13.1, 1 a child %s, repaired %s" % (child, tours.repaired(child)))
    print("13.1, 3 random keys: %.0f" % mean(run_parallel(run_keys, [(seed,) for seed in tours.SEEDS])))


def solve_hybrid_ga():
    for title, settings in (("10 individuals", (10, 1)), ("20 individuals", (20, 1)), ("40 individuals", (40, 1)),
                            ("2-opt for a quarter of the tours", (20, 0.25)),
                            ("2-opt, but the genome stays", (20, 1, False))):
        histories = list(run_parallel(hybrid.ga, [(seed, *settings) for seed in hybrid.SEEDS]))
        print("13.11 %-33s %.2f%% longer than the optimum, optimum in %d of %d runs" % (
            title, mean(hybrid.gap(history[-1][1]) for history in histories),
            sum(history[-1][1] == hybrid.OPTIMUM for history in histories), len(histories)))


if __name__ == "__main__":
    solve_why_tours_break()
    solve_hybrid_ga()
