"""The first GA: a list of 50 integers from 0 to 10 in which every gene should become 0.

**The idea.**
Three things describe a problem for a GA: the genome (here a `G1DList` of 50 integers), the range of its genes, and an evaluation function that gives every individual a score.
The score here is the number of zeros, and the GA looks for the highest score, 50.
Everything else, e.g. crossover and mutation, has a default.

**What to look for.**
The best and the average score rise together, fast at first and then slowly.
The run does not use all its 500 generations: `ConvergenceCriteria` stops it when the whole population is the same.

**Exercises** ([solutions](/examples/03_first_ga/ex03_solutions.md)):

1. Switch the mutation off with `ga.setMutationRate(0)`.
   How many zeros does the GA find now, and why?
2. Let the genes go from 0 to 100.
   Is the problem harder for the GA?
"""  # noqa: E501
from pyevolve.representations.G1DList import G1DList
from pyevolve import GSimpleGA
from pyevolve.selections import Selectors


# This function is the evaluation function, we want to give high score to more zero'ed chromosomes
def eval_func(genome):
    score = 0.0

    # iterate over the chromosome
    # The same as "score = len(filter(lambda x: x==0, genome))"
    for value in genome:
        if value == 0:
            score += 1

    return score


def run_main():
    # Genome instance, 1D List of 50 elements
    genome = G1DList(50)

    # Sets the range max and min of the 1D List
    genome.setParams(rangemin=0, rangemax=10)

    # The evaluator function (evaluation function)
    genome.evaluator.set(eval_func)

    # Genetic Algorithm Instance; the same seed gives the same run
    ga = GSimpleGA.GSimpleGA(genome, seed=1)

    # Set the Roulette Wheel selector method, the number of generations and the termination criteria
    ga.selector.set(Selectors.GRouletteWheel)
    ga.setGenerations(500)
    ga.terminationCriteria.set(GSimpleGA.ConvergenceCriteria)

    # Do the evolution, with stats dump frequency of 20 generations
    best_individual = ga.evolve(freq_stats=20)

    # Best individual
    print(best_individual)


if __name__ == "__main__":
    run_main()
