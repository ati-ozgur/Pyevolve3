"""What does each operator do?
The same GA with both operators, with only one of them, and with none.

**The idea.**
Selection, crossover and mutation have different jobs.
The best way to see the job of a part is to take it away.
The problem is OneMax with 100 bits again, with 50 individuals, 100 generations and 30 runs.

![The best individual and the number of different individuals](/imgs/ex08_3_what_each_operator_does.png)

**What to look for.**

| Setup | Ones after 20 generations | Ones at the end | Different individuals at the end |
|---|---|---|---|
| both | 88.9 | 100.0 | 48.9 |
| only crossover | 91.3 | 97.7 | 1.0 |
| only mutation | 72.9 | 92.6 | 45.1 |
| only selection | 61.5 | 61.5 | 1.1 |

- **Selection** only copies.
  It never finds anything better than the best individual of the first population, and soon all individuals are the same.
- **Crossover** mixes what is already there, and it is fast.
  But if a bit is 0 in all individuals, crossover can never make a 1, so the search stops before the goal.
- **Mutation** makes new genes and keeps the individuals different, but alone it is slow.
- Together they reach the goal: crossover collects the good genes, and mutation brings back the lost ones.

**Pyevolve and the books.**
A `G1DList` uses `G1DListMutatorSwap` if you do not choose a mutator.
It exchanges two genes, and books recommend this for permutations.
For a list of numbers it is a trap, because it never makes a new number (exercise 3).
So Pyevolve prints a warning if you forget to choose a mutator and the genome is not a permutation.

**Exercises** ([solutions](/examples/08_mutation/ex08_solutions.md)):

1. Use only crossover with 20 and with 200 individuals.
   Why does the population size matter so much?
2. Give "only mutation" 400 generations.
   Does it reach the goal?
3. Every gene of a list of 20 integers between 0 and 999 has its own goal: 0, 50, 100, ..., 950.
   Compare the default mutator with `G1DListMutatorIntegerRange`.
   How many numbers of the best individual were not in the first population?
"""  # noqa: E501
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverBinary import G1DBinaryStringXUniform
from pyevolve.perturbations.MutatorBinary import G1DBinaryStringMutatorFlip
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import SelectorTournament

BITS = 100
SEEDS = range(1, 31)
SETUPS = {  # crossover, mutation
    "both": (True, True),
    "only crossover": (True, False),
    "only mutation": (False, True),
    "only selection": (False, False),
}


def run(seed, crossover, mutation, population=50, generations=100):
    """Returns for every generation the ones of the best individual, and the number of different individuals"""
    genome = G1DBinaryString(BITS)
    genome.evaluator.set(sum)
    genome.mutator.set(G1DBinaryStringMutatorFlip)
    if crossover:
        genome.crossover.set(G1DBinaryStringXUniform)
    else:
        genome.crossover.clear()

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(population)
    ga.setGenerations(generations)
    ga.setGeneMutationRate(1 / BITS if mutation else 0)
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    history = []
    ga.stepCallback.set(lambda engine: history.append(
        (engine.bestIndividual().score, len({tuple(individual) for individual in engine.getPopulation()}))))
    ga.evolve(freq_stats=0)
    return history


def average_run(crossover, mutation, **settings):
    """Returns the average curves of both numbers"""
    runs = [run(seed, crossover, mutation, **settings) for seed in SEEDS]
    return [[mean(values) for values in zip(*([step[which] for step in history] for history in runs))]
            for which in (0, 1)]


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, plots = plt.subplots(1, 2, figsize=(10, 3.6), layout="constrained")
    for axes, which, label in zip(plots, (0, 1), ("ones in the best individual", "different individuals")):
        for name, curves in results.items():
            axes.plot(curves[which], label=name)
        axes.set_xlabel("generation")
        axes.set_ylabel(label)
    plots[1].set_ylim(bottom=0)
    plots[0].legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = {name: average_run(*setup) for name, setup in SETUPS.items()}
    for name, (ones, different) in comparison.items():
        print("%-15s ones after 20 generations %5.1f, at the end %5.1f; different individuals at the end %4.1f" % (
            name, ones[19], ones[-1], different[-1]))
    try:
        draw(comparison, "what_each_operator_does.png")
        print("The picture is in what_each_operator_does.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
