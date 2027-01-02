"""The Schaffer F6 function: rings around the best point.

**One gene means:** x or y, a real number between -100 and 100.

**The problem.**
The minimum is 0 at x = 0 and y = 0.
Around it are rings like waves in water, and every ring is a local optimum.
The ring next to the best point is nearly as good as the point itself (0.0097), so it is a trap.

**What to look for.**

- There are only two genes, and still it takes 3,146 generations.
- The GA uses roulette wheel selection (lesson 6.1), and it stops when the score is 0.0000.
"""
from pyevolve.representations.G1DList import G1DList
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorReal
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealGaussian
from pyevolve import GSimpleGA
from pyevolve.selections import Selectors


from pyevolve import Consts
import math


# This is the Schaffer F6 Function
# This function has been conceived by Schaffer, it's a multimodal function
# and it's hard for GAs due to the large number of local minima, the global minimum is at x=0,y=0
# and there are many local minima around it
def schafferF6(genome):
    t1 = math.sin(math.sqrt(genome[0]**2 + genome[1]**2))
    t2 = 1.0 + 0.001 * (genome[0]**2 + genome[1]**2)
    score = 0.5 + (t1 * t1 - 0.5) / (t2 * t2)
    return score


def run_main():
    # Genome instance
    genome = G1DList(2)
    genome.setParams(rangemin=-100.0, rangemax=100.0, bestrawscore=0.0000, rounddecimal=4)
    genome.initializator.set(G1DListInitializatorReal)
    genome.mutator.set(G1DListMutatorRealGaussian)

    # The evaluator function (objective function)
    genome.evaluator.set(schafferF6)

    # Genetic Algorithm Instance
    ga = GSimpleGA.GSimpleGA(genome, seed=1)
    ga.selector.set(Selectors.GRouletteWheel)

    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(8000)
    ga.setGeneMutationRate(0.05)
    ga.setPopulationSize(100)
    ga.terminationCriteria.set(GSimpleGA.RawScoreCriteria)

    ga.evolve(freq_stats=250)

    # Best individual
    best = ga.bestIndividual()
    print("best score: %.4f at" % best.score, [round(gene, 3) for gene in best])


if __name__ == "__main__":
    run_main()
