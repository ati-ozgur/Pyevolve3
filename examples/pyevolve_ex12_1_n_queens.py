"""N queens: can the genome keep a rule, so that the score does not have to?

**The idea.**
We place 16 queens on a board of 16 x 16 squares, and no queen may attack another one.
So there are four rules: one queen per column, one per row, and one on every diagonal of both directions.
The simplest way is to count all broken rules in the score, as in lesson 5.1.
But a good genome cannot break some of the rules at all:

| Genome | One gene means | Rules that can break | Different genomes |
|---|---|---|---|
| **any square** | the square of a queen | all four | 3.4e+38 |
| **one queen per column** | the row of the queen in this column | rows and diagonals | 1.8e+19 |
| **permutation of the rows** | the same, but every row appears once | only the diagonals | 2.1e+13 |

Each step makes the number of genomes about a million times smaller or more, and no solution gets lost.

![The attacks that are left with the three genomes](/imgs/ex12_1_n_queens.png)

**What to look for.**
The numbers are averages of 30 runs, and the score is the number of pairs of queens that attack each other.

| Genome | First generation | Generation 50 | Generation 300 | Solved |
|---|---|---|---|---|
| any square | 14.63 | 8.23 | 2.23 | 0 of 30 |
| one queen per column | 9.03 | 3.50 | 0.53 | 14 of 30 |
| permutation of the rows | 4.00 | 1.13 | 0.27 | 22 of 30 |

- The better the genome, the better the first generation: nobody had to search for it.
- The best way to treat a constraint is often to choose a genome that cannot break it.
  For the rules that are left, lesson 12.2 shows four other ways.
- A permutation needs its own operators, because a usual crossover would put the same row into a child twice.
  Chapter 13 is about them.

**Exercises** ([solutions](/examples/12_constraints/ex12_solutions.md)):

1. Use the crossovers `G1DListCrossoverPMX` and `G1DListCrossoverOX` for the permutation, and then no crossover (rate 0).
   What is different about the cycle crossover of this example?
2. Place 32 queens.
   Which genome can still solve the problem?
3. Which rules of your own project could your genome keep by itself?
"""  # noqa: E501
import random
from math import comb, factorial
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverG1DList import G1DListCrossoverUniform
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorIntegerRange
from pyevolve.perturbations.permutation import G1DListCrossoverCycle, G1DListMutatorExchange
from pyevolve.planning import run_parallel
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament

QUEENS = 16
GENERATIONS = 300
SEEDS = range(1, 31)


def pairs(numbers):
    """How many pairs of equal numbers are there?"""
    return sum(comb(numbers.count(number), 2) for number in set(numbers))


def attacks(board):
    """The number of pairs of queens that attack each other; a board is a list of (column, row)"""
    return (pairs([column for column, _ in board]) + pairs([row for _, row in board])
            + pairs([column + row for column, row in board]) + pairs([column - row for column, row in board])
            + 100 * pairs(board))  # two queens may never share a square


# Three genomes: each of them decodes to a board
def squares(genes):
    """One gene per queen: any square of the board"""
    return [divmod(gene, QUEENS) for gene in genes]


def rows(genes):
    """One gene per column: the row of its queen"""
    return list(enumerate(genes))


def shuffled(genome, **args):
    genome.genomeList = random.sample(range(QUEENS), QUEENS)


GENOMES = {  # decoder, largest gene, is it a permutation?, number of different genomes
    "any square": (squares, QUEENS ** 2 - 1, False, (QUEENS ** 2) ** QUEENS),
    "one queen per column": (rows, QUEENS - 1, False, QUEENS ** QUEENS),
    "permutation of the rows": (rows, QUEENS - 1, True, factorial(QUEENS)),
}


def run(seed, name, crossover=G1DListCrossoverCycle, crossover_rate=0.9):
    """Returns the smallest number of attacks in every generation; `crossover` is the one of the permutation"""
    decode, largest, permutation, _ = GENOMES[name]
    genome = G1DList(QUEENS)
    genome.setParams(rangemin=0, rangemax=largest)
    genome.evaluator.set(lambda chromosome: attacks(decode(chromosome.genomeList)))
    if permutation:
        genome.initializator.set(shuffled)
        genome.crossover.set(crossover)
        genome.mutator.set(G1DListMutatorExchange)
    else:
        genome.crossover.set(G1DListCrossoverUniform)
        genome.mutator.set(G1DListMutatorIntegerRange)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(100)
    ga.setGenerations(GENERATIONS)
    if permutation:
        ga.setMutationRate(0.8)  # the chance that two queens of a child exchange their rows
    else:
        ga.setGeneMutationRate(1 / QUEENS)
    ga.setCrossoverRate(crossover_rate)
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    numbers = []
    ga.stepCallback.set(lambda engine: numbers.append(engine.bestIndividual().score))
    ga.evolve(freq_stats=0)
    return numbers + [ga.bestIndividual().score]


def compare(workers=None):
    """Returns all runs for every genome"""
    tasks = [(seed, name) for name in GENOMES for seed in SEEDS]
    runs = list(run_parallel(run, tasks, workers=workers))
    size = len(SEEDS)
    return {name: runs[index * size:(index + 1) * size] for index, name in enumerate(GENOMES)}


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    for name, runs in results.items():
        axes.plot([mean(numbers) for numbers in zip(*runs)], label=name)
    axes.set_xlabel("generation")
    axes.set_ylabel("pairs of queens that attack each other")
    axes.legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = compare()
    for name, runs in comparison.items():
        averages = [mean(numbers[place] for numbers in runs) for place in (0, 50, -1)]
        print("%-23s %.1e genomes; attacks at first %5.2f, in generation 50 %4.2f, at the end %4.2f; "
              "solved %2d of %d" % (
                  name, GENOMES[name][3], *averages, sum(numbers[-1] == 0 for numbers in runs), len(runs)))
    try:
        draw(comparison, "n_queens.png")
        print("The picture is in n_queens.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
