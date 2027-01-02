"""The Rosenbrock function: a long, curved valley.

**One gene means:** one variable of the function, a real number between -1 and 1.1.

**The problem.**
The minimum is 0, and all variables are 1 there.
It is easy to find the valley, and hard to follow it, because neighbouring genes depend on each other: every gene should be the square of the one before.
This is *epistasis* (lesson 9.6).

**What to look for.**

- After 4,000 generations, the best score of this run is 12.7, still far from 0.
- Most genes are near 0 and not near 1: the GA is in the valley, at the wrong place.
  To move on, several genes must change together, and a mutation that changes one gene leaves the valley.
"""  # noqa: E501
from pyevolve.representations import G1DList
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorReal
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealRange
from pyevolve import GSimpleGA, Consts
from pyevolve.selections import Selectors

# This is the Rosenbrock Function


def rosenbrock(xlist):
    sum_var = 0
    for x in range(1, len(xlist)):
        sum_var += 100.0 * (xlist[x] - xlist[x - 1]**2)**2 + (1 - xlist[x - 1])**2
    return sum_var


def run_main():
    # Genome instance
    genome = G1DList.G1DList(15)
    genome.setParams(rangemin=-1, rangemax=1.1)
    genome.initializator.set(G1DListInitializatorReal)
    genome.mutator.set(G1DListMutatorRealRange)

    # The evaluator function (objective function)
    genome.evaluator.set(rosenbrock)

    # Genetic Algorithm Instance
    ga = GSimpleGA.GSimpleGA(genome, seed=1)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.selector.set(Selectors.GRouletteWheel)
    ga.setGenerations(4000)
    ga.setCrossoverRate(0.9)
    ga.setPopulationSize(100)
    ga.setGeneMutationRate(0.03)

    ga.evolve(freq_stats=500)

    # Best individual
    best = ga.bestIndividual()
    print("best score: %.4f at" % best.score, [round(gene, 3) for gene in best])


if __name__ == "__main__":
    run_main()
