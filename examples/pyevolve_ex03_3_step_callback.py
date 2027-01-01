"""Look into a running GA: the engine calls your own function, the step callback, in every generation.

**The idea.**
The callback gets the engine, and so the population, the best individual and the statistics.
Use it to print, to store or to plot what happens.
When it returns `True`, the evolution stops.

**What to look for.**
Every 100 generations the callback prints the statistics: the scores (`raw...`), and the values after scaling (`fit...`), which the selection uses.

**Exercises** ([solutions](/examples/03_first_ga/ex03_solutions.md)):

1. Stop the run from the callback as soon as all genes are 0.
2. Store the best and the average score of every generation, and plot both as curves.
"""  # noqa: E501
from pyevolve.representations import G1DList
from pyevolve import GSimpleGA
from pyevolve.selections import Selectors


# The step callback function, this function will be called every step (generation) of the GA evolution
def evolve_callback(ga_engine):
    generation = ga_engine.getCurrentGeneration()
    if generation % 100 == 0:
        print("Current generation: %d" % (generation,))
        print(ga_engine.getStatistics())
    return False


# This function is the evaluation function, we want to give high score to more zero'ed chromosomes
def eval_func(genome):
    score = 0.0
    # iterate over the chromosome
    for value in genome:
        if value == 0:
            score += 0.1
    return score


def run_main():
    # Genome instance
    genome = G1DList.G1DList(200)
    genome.setParams(rangemin=0, rangemax=10)

    # The evaluator function (objective function)
    genome.evaluator.set(eval_func)

    # Genetic Algorithm Instance; the same seed gives the same run
    ga = GSimpleGA.GSimpleGA(genome, seed=1)
    ga.selector.set(Selectors.GRouletteWheel)
    ga.setGenerations(800)
    ga.stepCallback.set(evolve_callback)

    # Do the evolution
    ga.evolve()

    # Best individual
    print(ga.bestIndividual())


if __name__ == "__main__":
    run_main()
