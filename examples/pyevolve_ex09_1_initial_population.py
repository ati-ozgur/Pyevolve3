"""The initial population: does a good start help?

**The idea.**
Usually the first population is random.
But often a simple rule gives a good solution at once, and the GA can start from it.
For a tour through cities, the *greedy* rule goes always to the nearest city that is not visited yet.

We look for a short tour through the 52 places of berlin52 (optimum 7542) with 100 individuals, and compare four starts:

- **random:** 100 random tours
- **one greedy tour:** the greedy tour from city 1, and 99 random tours
- **52 greedy tours:** one from every city, and 48 random tours
- **100 copies:** only copies of the same greedy tour

`ga.getPopulation().setInitialPopulation(individuals)` gives individuals to the first population, and the initializator makes the rest.

![The best tour with four starts](/imgs/ex09_1_initial_population.png)

**What to look for.**
The numbers are averages of 30 runs.

| Start | First generation | Generation 50 | Generation 300 |
|---|---|---|---|
| random | 25516 | 14571 | 8886 |
| one greedy tour | 8980 | 8691 | 7983 |
| 52 greedy tours | 8181 | 8019 | 7696 |
| 100 copies | 8980 | 8437 | 8051 |

- A good start saves many generations: after 300 generations, the random start is only as good as one greedy tour at the beginning.
- Many *different* good tours are the best start, because crossover can combine them.
- Copies exploit without exploring: they are fast for 50 generations, and then slower than one greedy tour with random ones.

In an article, compare your GA also with the greedy rule alone.
Otherwise nobody can see what the GA adds.

**Exercises** ([solutions](/examples/09_population/ex09_solutions.md)):

1. Give every start 1,200 generations.
   Does the random start catch up?
2. Start with one greedy tour, and count in every generation how many tours share more than half of their steps with it.
   When does it own the population?
3. Which simple rule gives a first solution for your own project?
"""  # noqa: E501
import random
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.permutation import G1DListCrossoverOX, G1DListMutatorSimpleInversion
from pyevolve.planning import run_parallel
from pyevolve.planning.benchmark import tour_cost, tsplib_distances
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament

DISTANCES = tsplib_distances("berlin52")
CITIES = range(len(DISTANCES))
OPTIMUM = 7542
POPULATION = 100
GENERATIONS = 300
SEEDS = range(1, 31)


def length(tour):
    return tour_cost(tour, DISTANCES)


def greedy_tour(start):
    """Goes always to the nearest city that is not visited yet"""
    tour = [start]
    left = set(CITIES) - {start}
    while left:
        tour.append(min(left, key=lambda city: DISTANCES[tour[-1]][city]))
        left.remove(tour[-1])
    return tour


STARTS = {  # the tours that are given to the first population; the rest of the 100 tours is random
    "random": [],
    "one greedy tour": [greedy_tour(0)],
    "52 greedy tours": [greedy_tour(city) for city in CITIES],
    "100 copies": [greedy_tour(0)] * POPULATION,
}


def random_tour(genome, **args):
    genome.genomeList = random.sample(CITIES, len(CITIES))


def run(seed, given, generations=GENERATIONS, callback=None):
    """Returns the best tour length of every generation"""
    genome = G1DList(len(CITIES))
    genome.evaluator.set(length)
    genome.initializator.set(random_tour)
    genome.crossover.set(G1DListCrossoverOX)
    genome.mutator.set(G1DListMutatorSimpleInversion)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(POPULATION)
    ga.setGenerations(generations)
    ga.setMutationRate(0.2)
    ga.selector.set(SelectorTournament)
    ga.getPopulation().setParams(tournamentPool=3)
    ga.setSortType(Consts.sortType["raw"])

    individuals = []
    for tour in given:
        individual = genome.clone()
        individual.genomeList = list(tour)
        individuals.append(individual)
    ga.getPopulation().setInitialPopulation(individuals)

    lengths = []
    ga.stepCallback.set(lambda engine: lengths.append(engine.bestIndividual().score))
    if callback is not None:
        ga.stepCallback.add(callback)
    ga.evolve(freq_stats=0)
    return lengths


def compare(generations=GENERATIONS, workers=None):
    """Returns all runs for every start"""
    tasks = [(seed, given, generations) for given in STARTS.values() for seed in SEEDS]
    runs = list(run_parallel(run, tasks, workers=workers))
    size = len(SEEDS)
    return {name: runs[index * size:(index + 1) * size] for index, name in enumerate(STARTS)}


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    for name, runs in results.items():
        axes.plot([mean(lengths) for lengths in zip(*runs)], label=name)
    axes.axhline(OPTIMUM, color="grey", linestyle=":", label="optimum")
    axes.set_yscale("log")
    axes.set_yticks([7500, 10000, 15000, 20000, 25000], ["7500", "10000", "15000", "20000", "25000"])
    axes.minorticks_off()
    axes.set_xlabel("generation")
    axes.set_ylabel("best tour (log scale)")
    axes.legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = compare()
    for name, runs in comparison.items():
        print("%-16s first generation %5.0f, generation 50 %5.0f, at the end %5.0f" % (
            name, mean(lengths[0] for lengths in runs), mean(lengths[49] for lengths in runs),
            mean(lengths[-1] for lengths in runs)))
    try:
        draw(comparison, "initial_population.png")
        print("The picture is in initial_population.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
