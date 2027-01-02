"""The Rastrigin function: a large pit with many small pits in it.

**One gene means:** one variable of the function, a real number between -5.2 and 5.3.

**The problem.**
The minimum is 0, and all variables are 0 there.
But near every whole number there is a small pit, a local optimum: this is "many hills" of lesson 2.1, with 20 genes.

**What to look for.**

- The best score of this run is 4.39, and the run never reaches 0.
- Look at the genes: 17 of them are near 0, and three are near 1 or -1.
  They sit in the pit next to the right one, and each of them costs about 1.
  A small step makes them worse, so only a large step can help.
- The GA stops early if the score is 0.00 (`RawScoreCriteria`, with `bestrawscore` and `rounddecimal`), which does not happen here.
"""  # noqa: E501
from pyevolve import GSimpleGA
from pyevolve.representations import G1DList
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorReal
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealGaussian
from pyevolve import Consts
import math


# This is the Rastrigin function
def rastrigin(genome):
    n = len(genome)
    total = 0
    for i in range(n):
        total += genome[i]**2 - 10 * math.cos(2 * math.pi * genome[i])
    return (10 * n) + total


def run_main():
    # Genome instance
    genome = G1DList.G1DList(20)
    genome.setParams(rangemin=-5.2, rangemax=5.30, bestrawscore=0.00, rounddecimal=2)
    genome.initializator.set(G1DListInitializatorReal)
    genome.mutator.set(G1DListMutatorRealGaussian)

    genome.evaluator.set(rastrigin)

    # Genetic Algorithm Instance
    ga = GSimpleGA.GSimpleGA(genome, seed=1)
    ga.terminationCriteria.set(GSimpleGA.RawScoreCriteria)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(3000)
    ga.setCrossoverRate(0.8)
    ga.setPopulationSize(100)
    ga.setGeneMutationRate(0.06)

    ga.evolve(freq_stats=50)

    best = ga.bestIndividual()
    print("best score: %.4f at" % best.score, [round(gene, 3) for gene in best])


if __name__ == "__main__":
    run_main()
