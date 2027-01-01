"""Choosing parameters: how do we find good settings, and can they change during the run?

**The idea.**
A GA has many settings, and there are two ways to choose them:

- **Tuning:** try several settings before the real experiment, and keep the best one for the whole run.
- **Control:** change the settings while the GA runs, e.g. large steps first and small steps later.

We tune two settings *together* on the valleys of lesson 9.2: the number of individuals and the step size of the mutation.
Every pair gets 5,000 evaluations and the seeds 1 to 10.
This is a *grid search*.

![The average score of every pair of settings](/imgs/ex10_4_choosing_parameters.png)

**What to look for.**

- The best pair is 10 individuals and the step size 3.
- The settings depend on each other.
  With 200 individuals the step size 0.3 is the best one, and with 10 individuals it is a disaster (83.3).
  So tuning one setting after the other can miss the best pair.
- Small populations need a good step size.
  Large ones are never very good here, but also never very bad.

Then we control the step size: it shrinks from a first to a last value.
Such a schedule has settings too, so we tune it with the same seeds.

| 10 individuals | Seeds of the tuning | New seeds |
|---|---|---|
| tuned, step size 3 | 2.51 | 2.22 |
| steps from 30 to 3 | 2.40 | |
| steps from 30 to 0.1 | 4.29 | |
| steps from 10 to 1 | 1.05 | 1.66 |
| steps from 10 to 0.1 | 5.58 | |

- The best schedule is better than the best fixed step, but the bad schedules are worse.
  Control does not free you from tuning.
- The schedule looked better in the tuning (1.05) than it is (1.66).
  We chose it *because* it looked good with these seeds, and a part of that was luck.
  So always test the chosen setting with new seeds, and report only these results.

**Fair tuning.**
If you tune your own method and run the other one with its default settings, you compare your effort and not the methods.
Give both the same number of tuning runs, and write it into the article.

**More about control.**
Our schedule looks only at the time.
*Adaptive* control looks at the search itself, e.g. it makes larger steps when nothing improves.
In *self-adaptive* control, the settings are genes too, and they evolve.
The article of Dalkılıç, Özgür and Erdem (2026, <https://doi.org/10.1016/j.swevo.2026.102439>) controls the selection of a GA while it runs.

**Exercises** ([solutions](/examples/10_experiments/ex10_solutions.md)):

1. Tune with one seed only, and do this for each of the seeds 1 to 10.
   Compare the score that the tuning promises with the real one.
2. Tune on `bowl`, a landscape with one valley.
   What happens when you use this setting on the valleys?
3. Is the schedule significantly better than the fixed step size?
   Use the test of lesson 10.1 with the new seeds.
"""  # noqa: E501
import random
from math import cos, pi
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverG1DList import G1DListCrossoverUniform
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealGaussian
from pyevolve.planning import run_parallel
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament

GENES = 10
EVALUATIONS = 5000
SIZES = (10, 20, 50, 100, 200)
STEPS = (0.3, 1, 3, 10, 30)
SCHEDULES = ((30, 3), (30, 0.1), (10, 1), (10, 0.1))  # the first and the last step size
TUNING_SEEDS = range(1, 11)
TEST_SEEDS = range(101, 131)


def valleys(genes):
    """Many valleys; the deepest point is 0, where all genes are 10"""
    return sum(((x - 10) / 5) ** 2 + 10 - 10 * cos(2 * pi * (x - 10) / 5) for x in genes)


def bowl(genes):
    """One valley; the deepest point is 0, where all genes are -20"""
    return sum(((x + 20) / 5) ** 2 for x in genes)


def random_start(genome, **args):
    genome.genomeList = [random.uniform(-50, 50) for _ in range(GENES)]


def fixed(step):
    """The same step size in the whole run"""
    return lambda progress: step


def shrinking(first, last):
    """From the first to the last step size, by the same factor in every generation"""
    return lambda progress: first * (last / first) ** progress


def run(seed, size, step, landscape=valleys):
    """Returns the best score; `step` gives the step size for the progress of the run, from 0 to 1"""
    generations = EVALUATIONS // size - 1  # the first population is evaluated too

    def mutate(genome, **args):
        genome.setParams(gauss_sigma=step(args["ga_engine"].getCurrentGeneration() / generations))
        return G1DListMutatorRealGaussian(genome, **args)

    genome = G1DList(GENES)
    genome.setParams(rangemin=-50, rangemax=50, gauss_mu=0)
    genome.initializator.set(random_start)
    genome.evaluator.set(landscape)
    genome.mutator.set(mutate)
    genome.crossover.set(G1DListCrossoverUniform)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(size)
    ga.setGenerations(generations)
    ga.setGeneMutationRate(1 / GENES)
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    ga.evolve(freq_stats=0)
    return ga.bestIndividual().score


def average(seeds, size, step, landscape=valleys):
    return mean(run(seed, size, step, landscape) for seed in seeds)


def average_fixed(seeds, size, step, landscape):
    return average(seeds, size, fixed(step), landscape)


def tune(landscape=valleys, seeds=TUNING_SEEDS, workers=None):
    """Grid search: returns the average score for every (population size, step size)"""
    grid = [(size, step) for size in SIZES for step in STEPS]
    return dict(zip(grid, run_parallel(average_fixed, [(seeds, *cell, landscape) for cell in grid], workers=workers)))


def draw(grid, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm

    figure, axes = plt.subplots(figsize=(6, 4), layout="constrained")
    table = [[grid[size, step] for step in STEPS] for size in SIZES]
    colors = axes.imshow(table, cmap="Blues", norm=LogNorm(), aspect="auto")
    middle = (min(grid.values()) * max(grid.values())) ** 0.5
    for row, values in enumerate(table):
        for column, value in enumerate(values):
            color = "white" if value > middle else "black"
            axes.text(column, row, "%.1f" % value, ha="center", va="center", color=color)
    axes.set_xticks(range(len(STEPS)), STEPS)
    axes.set_yticks(range(len(SIZES)), SIZES)
    axes.set_xlabel("step size of the mutation")
    axes.set_ylabel("individuals")
    figure.colorbar(colors, label="average score (log scale, lower is better)")
    figure.savefig(filename, dpi=90)
    plt.close(figure)


def tune_control(size, seeds=TUNING_SEEDS):
    """Returns the average score for every pair of first and last step size"""
    return {(first, last): average(seeds, size, shrinking(first, last)) for first, last in SCHEDULES}


if __name__ == "__main__":
    scores = tune()
    best_size, best_step = min(scores, key=scores.get)
    print("individuals " + " ".join("step %-4s" % step for step in STEPS))
    for size in SIZES:
        print("%11d " % size + " ".join("%9.2f" % scores[size, step] for step in STEPS))
    schedules = tune_control(best_size)
    for (first, last), score in schedules.items():
        print("%d individuals, steps from %s to %s: %.2f" % (best_size, first, last, score))
    schedule = min(schedules, key=schedules.get)
    print("With new seeds:")
    print("tuned, %d individuals and step size %s: %.2f" % (
        best_size, best_step, average(TEST_SEEDS, best_size, fixed(best_step))))
    print("controlled, steps from %s to %s: %.2f" % (
        *schedule, average(TEST_SEEDS, best_size, shrinking(*schedule))))
    try:
        draw(scores, "choosing_parameters.png")
        print("The picture is in choosing_parameters.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
