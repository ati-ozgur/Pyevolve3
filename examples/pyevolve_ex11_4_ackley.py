"""The Ackley function: nearly flat outside, with a deep hole in the middle.

**One gene means:** one variable of the function, a real number between -8 and 8.

**The problem.**
The minimum is 0, and all variables are 0 there.
Far away from it, the function is nearly flat and has many small pits, so it gives little information.

**What to look for.**

- With only 5 genes, the GA finds the hole: the best score is 0.0033.
- The run ends before the 1,000 generations are over, because `RawScoreCriteria` stops when the score, rounded to two decimals, is 0.00.
"""  # noqa: E501
from pyevolve.representations import G1DList
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorReal
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealGaussian
from pyevolve import Consts, GSimpleGA
import math


# This is the Ackley function
def ackley(xlist):
    sum1 = 0
    score = 0
    n = len(xlist)
    for i in range(n):
        sum1 += xlist[i] * xlist[i]
    t1 = math.exp(-0.2 * math.sqrt(sum1 / n))

    sum1 = 0
    for i in range(n):
        sum1 += math.cos(2.0 * math.pi * xlist[i])
    t2 = math.exp(sum1 / n)
    score = 20 + math.exp(1) - 20 * t1 - t2

    return score


def run_main():
    # Genome instance
    genome = G1DList.G1DList(5)
    genome.setParams(rangemin=-8, rangemax=8, bestrawscore=0.00, rounddecimal=2)
    genome.initializator.set(G1DListInitializatorReal)
    genome.mutator.set(G1DListMutatorRealGaussian)

    # The evaluator function (objective function)
    genome.evaluator.set(ackley)

    # Genetic Algorithm Instance
    ga = GSimpleGA.GSimpleGA(genome, seed=1)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(1000)
    ga.setGeneMutationRate(0.04)
    ga.terminationCriteria.set(GSimpleGA.RawScoreCriteria)

    ga.evolve(freq_stats=50)

    # Best individual
    best = ga.bestIndividual()
    print("best score: %.4f at" % best.score, [round(gene, 3) for gene in best])


if __name__ == "__main__":
    run_main()
