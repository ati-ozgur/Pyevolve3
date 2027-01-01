"""Elitism: should the best individuals survive without a change?

**The idea.**
Crossover and mutation can destroy the best individual.
*Elitism* copies the best ones, the *elites*, into the next generation.
We run the same GA with 0, 1, 5, 25 and 45 elites of 50 individuals, on a landscape with many valleys (exercise 2 of lesson 8.1).
The score is the depth, and 0 is the deepest point.

![The best score with and without elitism](/imgs/ex09_2_elitism.png)

**What to look for.**
The numbers are averages of 30 runs, and lower is better.

| Elites | After 20 generations | At the end | Generations that are worse than the one before |
|---|---|---|---|
| 0 | 42.6 | 12.8 | 63.2 of 149 |
| 1 | 36.2 | 3.0 | 0 |
| 5 | 32.0 | 1.0 | 0 |
| 25 | 30.1 | 0.4 | 0 |
| 45 | 34.6 | 0.6 | 0 |

- Without elitism, the best score goes up and down, because good individuals get lost again.
- One elite is enough to make sure that the best score never gets worse.
- More elites mean more exploitation.
  It helps here up to half of the population, but not on every problem (exercise 2).

**Pyevolve and the books.**

- Pyevolve keeps one elite by default, and `ga.setElitism(False)` switches it off.
  Many books describe a GA without elitism first.
- Books copy the elites always.
  Pyevolve replaces a bad child only if the elite is better than the child at the same place of the ranking.
- The score of an elite is known already, so nobody has to compute it again.
  Up to version 0.9, Pyevolve did it in every generation; now only `ga.setElitismReevaluation(True)` does (exercise 2).

**Exercises** ([solutions](/examples/09_population/ex09_solutions.md)):

1. Try the mutation rates 0.02 and 0.2 with 0, 1 and 25 elites.
   When is elitism most important?
2. Use the traps of lesson 9.3 with 0, 1, 5, 25 and 45 elites.
   Is half of the population still a good choice?
   Count the evaluations too, without and with `ga.setElitismReevaluation(True)`.
   For which problems is this setting useful?
"""  # noqa: E501
import random
from math import cos, pi
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverG1DList import G1DListCrossoverUniform
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealGaussian
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament

GENES = 10
POPULATION = 50
GENERATIONS = 150
SEEDS = range(1, 31)
ELITES = (0, 1, 5, 25, 45)


def valleys(genes):
    """A landscape with a valley every 5 steps; the deepest one is at 10 in every gene"""
    places = [(gene - 10) / 5 for gene in genes]
    return sum(place ** 2 + 10 - 10 * cos(2 * pi * place) for place in places)


def random_start(genome, **args):
    genome.genomeList = [random.uniform(-50, 50) for _ in range(GENES)]


def run(seed, elites, rate=0.1):
    """Returns the best score of every generation"""
    genome = G1DList(GENES)
    genome.setParams(rangemin=-50, rangemax=50, gauss_mu=0, gauss_sigma=5)
    genome.initializator.set(random_start)
    genome.evaluator.set(valleys)
    genome.mutator.set(G1DListMutatorRealGaussian)
    genome.crossover.set(G1DListCrossoverUniform)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(POPULATION)
    ga.setGenerations(GENERATIONS)
    ga.setGeneMutationRate(rate)
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    ga.setElitism(elites > 0)
    if elites:
        ga.setElitismReplacement(elites)
    scores = []
    ga.stepCallback.set(lambda engine: scores.append(engine.bestIndividual().score))
    ga.evolve(freq_stats=0)
    return scores


def setbacks(scores):
    """How many generations have a worse best individual than the generation before"""
    return sum(after > before for before, after in zip(scores, scores[1:]))


def compare(elites=ELITES, **settings):
    """Returns all runs for every number of elites"""
    return {number: [run(seed, number, **settings) for seed in SEEDS] for number in elites}


def report(results):
    for number, runs in results.items():
        print("%2d elites: %5.1f after 20 generations, %5.1f at the end; worse than before in %4.1f generations" % (
            number, mean(scores[20] for scores in runs), mean(scores[-1] for scores in runs),
            mean(map(setbacks, runs))))


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, plots = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True, layout="constrained")
    for number in (0, 1):
        plots[0].plot(results[number][0], label="no elitism" if number == 0 else "1 elite")
    for number, runs in results.items():
        plots[1].plot([mean(scores) for scores in zip(*runs)], label="%d elites" % number)
    plots[0].set_title("one run")
    plots[1].set_title("average of %d runs" % len(SEEDS))
    plots[0].set_ylabel("best score of the generation (log scale)")
    for axes in plots:
        axes.set_yscale("log")
        axes.set_xlabel("generation")
        axes.legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = compare()
    report(comparison)
    try:
        draw(comparison, "elitism.png")
        print("The picture is in elitism.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
