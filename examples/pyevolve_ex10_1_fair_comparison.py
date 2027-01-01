"""A fair comparison: which method is really better?

**The idea.**
A GA is random, so one run shows luck as much as quality.
In the tours below, the GA with the crossover PMX wins with seed 1 (8618 against 9753), and the GA with OX wins with seed 2 (8310 against 9026).
One run of each could "prove" both.

So a fair comparison has rules:

1. **Many runs:** 30 seeds for every method, and the number is fixed before you start.
2. **The same budget:** all three GAs and the random search evaluate 30,100 tours.
3. **Baselines:** a simple rule (greedy) and random search show whether the GA is worth its time.
4. **All results:** a box plot shows the whole spread, not only the best run.
5. **A statistical test:** could the difference be only luck?

We compare three crossovers on berlin52, where the optimum is 7542.

![The tours of 30 runs; random search is far above the picture](/imgs/ex10_1_fair_comparison.png)

The box holds the middle half of the runs, the line in it is the median, and every dot is one run.

**What to look for.**

| Method | Best | Median | Mean | Standard deviation |
|---|---|---|---|---|
| GA with OX | 7934 | 8887 | 8884 | 492 |
| GA with PMX | 8150 | 8688 | 8674 | 262 |
| GA with ERX | 7618 | 8267 | 8280 | 249 |
| greedy, from a random city | 8181 | 9290 | 9361 | 454 |
| random search | 21815 | 22872 | 22809 | 467 |

- By the best run, OX is better than PMX, and by the mean it is the other way round.
  The best of many runs is mostly luck, so never report it alone.
- The GA with OX is only a little better than greedy, which needs no time at all.

**The test.**
The *Mann-Whitney U test* asks: if both methods were equal, how often would we see a difference like this or a larger one?
The answer is the *p-value*, and below 0.05 we usually call the difference *significant*.
*A12* says how large the difference is: the chance that a run of OX is better than a run of the other method, so 0.5 means equal.
We test four pairs, and more tests find more false differences, so Holm's method makes the p-values larger.

| GA with OX against | p-value | A12 | Size | Result |
|---|---|---|---|---|
| GA with PMX | 0.099 | 0.38 | small | no difference shown |
| GA with ERX | 0.0000042 | 0.14 | large | ERX is better |
| greedy | 0.0014 | 0.76 | large | OX is better |
| random search | < 0.0001 | 1.00 | large | OX is better in every pair |

- "No difference shown" does not mean "equal": perhaps there were too few runs to see it (exercise 2).
- A small p-value does not mean a large difference, so report A12 too.
- All of this is true for berlin52 only.
  Lesson 10.3 compares crossovers on many problems, with other tests.

**Exercises** ([solutions](/examples/10_experiments/ex10_solutions.md)):

1. Compare the GA with OX with itself: the seeds 1 to 30 against the seeds 31 to 60.
   Which p-value do you expect?
2. Take 3, 5, 10 and 30 runs of OX and ERX.
   How often does the test find the difference?
3. Use 30, 60 and 100 runs for OX and PMX.
   What happens to the p-value, and why may you not add runs until it is below 0.05?
4. Write the plan of your own experiment before you run it: the methods, the baselines, the problems, the budget, the number of runs and the test.
"""  # noqa: E501
import random
from statistics import mean, median, stdev

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.permutation import (
    G1DListCrossoverEdge,
    G1DListCrossoverOX,
    G1DListCrossoverPMX,
    G1DListMutatorSimpleInversion,
)
from pyevolve.planning import run_parallel
from pyevolve.planning.benchmark import tour_cost, tsplib_distances
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament
from pyevolve.statistical_tests import a12_magnitude, format_pvalue, holm, mann_whitney_u, vargha_delaney_a12

DISTANCES = tsplib_distances("berlin52")
CITIES = range(len(DISTANCES))
OPTIMUM = 7542
POPULATION = 100
GENERATIONS = 300
EVALUATIONS = POPULATION * (GENERATIONS + 1)  # the first population is evaluated too
SEEDS = range(1, 31)


def length(tour):
    return tour_cost(tour, DISTANCES)


def random_tour(genome, **args):
    genome.genomeList = random.sample(CITIES, len(CITIES))


def run_ga(seed, crossover):
    """Returns the length of the best tour"""
    genome = G1DList(len(CITIES))
    genome.evaluator.set(length)
    genome.initializator.set(random_tour)
    genome.crossover.set(crossover)
    genome.mutator.set(G1DListMutatorSimpleInversion)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(POPULATION)
    ga.setGenerations(GENERATIONS)
    ga.setMutationRate(0.2)
    ga.selector.set(SelectorTournament)
    ga.getPopulation().setParams(tournamentPool=3)
    ga.setSortType(Consts.sortType["raw"])
    ga.evolve(freq_stats=0)
    return ga.bestIndividual().score


def random_search(seed):
    """The best of as many random tours as the GA evaluates"""
    random.seed(seed)
    return min(length(random.sample(CITIES, len(CITIES))) for _ in range(EVALUATIONS))


def greedy(seed):
    """Starts in a random city and goes always to the nearest city that is not visited yet"""
    tour = [random.Random(seed).choice(CITIES)]
    left = set(CITIES) - set(tour)
    while left:
        tour.append(min(left, key=lambda city: DISTANCES[tour[-1]][city]))
        left.remove(tour[-1])
    return length(tour)


METHODS = {  # every method gets the seed first
    "GA with OX": (run_ga, G1DListCrossoverOX),
    "GA with PMX": (run_ga, G1DListCrossoverPMX),
    "GA with ERX": (run_ga, G1DListCrossoverEdge),
    "greedy": (greedy,),
    "random search": (random_search,),
}


def call(method, seed):
    function, *settings = METHODS[method]
    return function(seed, *settings)


def compare(methods=tuple(METHODS), seeds=SEEDS, workers=None):
    """Returns the results of all seeds for every method"""
    tasks = [(method, seed) for method in methods for seed in seeds]
    results = list(run_parallel(call, tasks, workers=workers))
    return {method: results[index * len(seeds):(index + 1) * len(seeds)] for index, method in enumerate(methods)}


def test_against(results, control):
    """Returns (method, adjusted p-value, A12) for every other method; A12 is the chance that the control is shorter"""
    others = [method for method in results if method != control]
    pvalues = holm([mann_whitney_u(results[control], results[method]).pvalue for method in others])
    return [(method, pvalue, vargha_delaney_a12(results[method], results[control]))
            for method, pvalue in zip(others, pvalues)]


def report(results, control):
    for method, lengths in results.items():
        print("%-14s best %5.0f, median %5.0f, mean %5.0f, standard deviation %4.0f" % (
            method, min(lengths), median(lengths), mean(lengths), stdev(lengths)))
    for method, pvalue, a12 in test_against(results, control):
        print("%s against %-14s p = %-8s A12 = %.2f (%s)" % (
            control, method, format_pvalue(pvalue, 2), a12, a12_magnitude(a12)))


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    shown = [method for method in results if method != "random search"]
    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    axes.boxplot([results[method] for method in shown], widths=0.5)
    for place, method in enumerate(shown, start=1):
        size = len(results[method])
        axes.plot([place + 0.3 + 0.12 * index / size for index in range(size)], results[method], ".", color="grey")
    axes.set_xticks(range(1, len(shown) + 1), shown)
    axes.axhline(OPTIMUM, color="grey", linestyle=":")
    axes.text(0.55, OPTIMUM + 40, "optimum", color="grey")
    axes.set_ylabel("length of the tour")
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = compare()
    report(comparison, "GA with OX")
    try:
        draw(comparison, "fair_comparison.png")
        print("The picture is in fair_comparison.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
