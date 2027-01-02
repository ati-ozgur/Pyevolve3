"""A GA that looks for the lowest score: the sum of 50 integers from 0 to 10.

**The idea.**
Many real problems ask for a minimum, e.g. of costs or of a distance.
`ga.setMinimax(Consts.minimaxType["minimize"])` is the only setting for this; selection, elitism and the best individual then follow the lowest score.
The genes are now integers in a `G1DList`, with a smallest and a largest value.

**What to look for.**
In the statistics, the best score is now the one called `Min`, and it goes down to 0.
The run does not use all its 500 generations: `ConvergenceCriteria` stops it when the whole population has the same score.
Pyevolve also prints a warning about the default mutator; exercise 2 shows what it means.

**Exercises** ([solutions](/examples/03_first_ga/ex03_solutions.md)):

1. Solve the same problem without `setMinimax`, by changing only the evaluation function.
2. The default mutator swaps two genes, so it never changes the sum.
   Replace it by `G1DListMutatorIntegerRange`, which gives a gene a new random value.
   Is the result better?
3. Switch the mutation off with `ga.setGeneMutationRate(0)`.
   Which sum does the GA reach now, and why?
4. Let the genes go from 0 to 100.
   Is the problem harder for the GA?
"""  # noqa: E501
from pyevolve.representations import G1DList
from pyevolve import GSimpleGA
from pyevolve.selections import Selectors

from pyevolve import Consts


# This function is the evaluation function, a smaller sum is better
def eval_func(genome):
    score = 0

    # iterate over the chromosome
    # The same as "score = sum(genome)"
    for value in genome:
        score += value
    return score


def run_main():
    # Genome instance, 1D List of 50 elements
    genome = G1DList.G1DList(50)

    # Sets the range max and min of the 1D List
    genome.setParams(rangemin=0, rangemax=10)

    # The evaluator function (evaluation function)
    genome.evaluator.set(eval_func)

    # Genetic Algorithm Instance; the same seed gives the same run
    ga = GSimpleGA.GSimpleGA(genome, seed=1)

    # Set the Roulette Wheel selector method, the number of generations and the termination criteria
    ga.selector.set(Selectors.GRouletteWheel)
    ga.setGenerations(500)
    ga.setGeneMutationRate(0.02)  # the chance of every gene
    ga.terminationCriteria.set(GSimpleGA.ConvergenceCriteria)
    ga.setMinimax(Consts.minimaxType["minimize"])

    # Do the evolution, with stats dump frequency of 20 generations
    best_individual = ga.evolve(freq_stats=20)

    # Best individual
    print(best_individual)


if __name__ == "__main__":
    run_main()
