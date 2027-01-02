"""A problem of the Putnam competition, solved by a GA and by thinking.

**One gene means:** the number x, so the genome has only one gene.

**The problem.**
Find the smallest value for x > 0 of

$$
\\frac{(x + 1/x)^6 - (x^6 + 1/x^6) - 2}{(x + 1/x)^3 + (x^3 + 1/x^3)}
$$

The [video](https://youtu.be/TZnXbOhRVws) shows the solution.

**What to look for.**

- The GA finds the smallest value, 6, near x = 1.
- With a few steps of algebra, the fraction is 3 (x + 1/x), and its minimum is 6 at x = 1.
  The GA gives a number, and only the algebra gives a proof.
- "x > 0" is important: for negative numbers the function falls without end.
  The GA knows it only from `rangemin=0.01`.
  Without it, a GA finds a "better" score that is no answer to the question, so check first if your genome allows something that the problem does not.
- One gene cannot be cut, so the crossover is switched off.
"""  # noqa: E501
from pyevolve.representations.G1DList import G1DList
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorReal
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealGaussian
from pyevolve import GSimpleGA
from pyevolve import Scaling
from pyevolve.selections import Selectors

from pyevolve import Consts


def putnam_b1(genome):
    x = genome[0]
    numerator = (x + 1 / x) ** 6 - (x**6 + 1 / x**6) - 2
    denominator = (x + 1 / x) ** 3 + (x**3 + 1 / x**3)
    f = numerator / denominator
    return f



def run_main():
    # Genome instance
    genome = G1DList(1)
    genome.setParams(rangemin=0.01, rangemax=100.0, bestrawscore=6, rounddecimal=4)
    genome.initializator.set(G1DListInitializatorReal)
    genome.mutator.set(G1DListMutatorRealGaussian)

    # The evaluator function (objective function)
    genome.evaluator.set(putnam_b1)
    # since there is only one element, crossover is not needed
    genome.crossover.clear()

    # Genetic Algorithm Instance
    ga = GSimpleGA.GSimpleGA(genome, seed=1)
    ga.selector.set(Selectors.GRouletteWheel)

    ga.setMinimax(Consts.minimaxType["minimize"])

    pop = ga.getPopulation()
    pop.scaleMethod.set(Scaling.SigmaTruncScaling)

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
