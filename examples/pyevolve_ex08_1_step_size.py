"""Small and large steps: how far should a mutation move a real number?

**The idea.**
Gaussian mutation adds a random number to a gene.
Small numbers are more likely than large ones, and the *step size* (`gauss_sigma`) says what small means: about two of three steps are shorter than it.
A large step size explores, and a small one exploits.

We look for the point (10, 10, ..., 10) with 10 real genes between -50 and 50.
There is no crossover, so only mutation can move, and it changes one gene per child on average.
We compare three fixed step sizes, and one that starts with 20 and becomes 4% smaller in every generation.

![The distance to the goal with four step sizes](/imgs/ex08_1_step_size.png)

**What to look for.**
The numbers are averages of 30 runs.

| Distance to the goal | Generation 20 | Generation 100 | Generation 200 |
|---|---|---|---|
| small (1) | 51.60 | 26.40 | 3.55 |
| medium (10) | 25.54 | 3.68 | 1.93 |
| large (50) | 34.75 | 14.35 | 8.44 |
| shrinking (from 20) | 23.26 | 0.53 | 0.01 |

- Small steps are safe but slow.
- Large steps are fast at the start, but near the goal nearly every one jumps over it.
- Shrinking steps explore first and exploit later, and they are the best here.

**Pyevolve and the books.**

- In books, the average step of Gaussian mutation is 0, so it goes up as often as down.
  This is also true for the Gaussian mutators of Pyevolve.
  Until version 0.9 the ones for integers had an average step of 2, so old programs without `gauss_mu=0` pushed their genes upwards (exercise 3).
- If a step leaves the range, Pyevolve sets the gene to the limit.
  Luke's book draws a new step instead, so there the genes are not collected at the limits.

**Exercises** ([solutions](/examples/08_mutation/ex08_solutions.md)):

1. Make the steps shrink by 10% and by 1% in every generation instead of 4%.
   What goes wrong?
2. Use a landscape with many valleys: the score of a gene x is ((x - 10) / 5)² + 10 - 10 cos(2π (x - 10) / 5).
   Which step size is the best now?
3. Mutate the integer 0 with `G1DListMutatorIntegerGaussian` 20,000 times.
   What is the average with the default settings, and with `gauss_mu=2`?
   How often does nothing change with `gauss_sigma=1`?
"""  # noqa: E501
import random
from math import dist
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealGaussian
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament

GENES = 10
GOAL = [10] * GENES
GENERATIONS = 200
SEEDS = range(1, 31)
STEPS = {  # the step size in every generation
    "small (1)": lambda generation: 1,
    "medium (10)": lambda generation: 10,
    "large (50)": lambda generation: 50,
    "shrinking (from 20)": lambda generation: 20 * 0.96 ** generation,
}


def distance(genes):
    return dist(genes, GOAL)


def random_start(genome, **args):
    genome.genomeList = [random.uniform(-50, 50) for _ in range(GENES)]


def run(seed, step, score=distance):
    """Returns the score of the best individual in every generation; there is no crossover"""
    def mutate(genome, **args):
        genome.setParams(gauss_sigma=step(args["ga_engine"].getCurrentGeneration()))
        return G1DListMutatorRealGaussian(genome, **args)

    genome = G1DList(GENES)
    genome.setParams(rangemin=-50, rangemax=50, gauss_mu=0)
    genome.initializator.set(random_start)
    genome.evaluator.set(score)
    genome.mutator.set(mutate)
    genome.crossover.clear()

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(50)
    ga.setGenerations(GENERATIONS)
    ga.setGeneMutationRate(1 / GENES)
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    scores = []
    ga.stepCallback.set(lambda engine: scores.append(engine.bestIndividual().score))
    ga.evolve(freq_stats=0)
    return scores


def compare(steps, score=distance):
    """Returns the average run for every step size"""
    return {name: [mean(scores) for scores in zip(*(run(seed, step, score) for seed in SEEDS))]
            for name, step in steps.items()}


def report(results):
    for name, scores in results.items():
        print("%-20s %s" % (name, ", ".join(
            "generation %d: %6.2f" % (generation, scores[generation - 1]) for generation in (20, 100, 200))))


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    for name, scores in results.items():
        axes.plot(scores, label=name)
    axes.set_yscale("log")
    axes.set_xlabel("generation")
    axes.set_ylabel("distance to the goal (log scale)")
    axes.legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = compare(STEPS)
    report(comparison)
    try:
        draw(comparison, "step_size.png")
        print("The picture is in step_size.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
