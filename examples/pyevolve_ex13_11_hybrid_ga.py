"""A hybrid GA: what happens if every child may learn before it is evaluated?

**The idea.**
A GA is good at finding the right area, and slow at the last details.
A *local search* is the opposite: it improves one solution quickly, and then it is stuck.
A *hybrid GA*, also called *memetic algorithm*, uses both: the GA makes the children, and the local search improves each of them.

Our local search is *2-opt*: take two steps out of the tour, and connect the two parts the other way, which turns one part around.
If the tour is shorter, keep it, and repeat this until no such change helps any more.
It removes every crossing of lesson 13.3.

We compare three methods on eil101 (101 cities, optimum 629):

- **GA:** the one of lesson 13.1 with OX
- **2-opt with restarts:** 2-opt from a random tour, again and again, and the best tour counts
- **GA with 2-opt:** a GA with only 20 individuals, and 2-opt improves every one of them

**A fair budget.**
One evaluation of the hybrid GA costs much more than one of the GA, because 2-opt is hidden in it.
So we do not count evaluations, but how often a method looks up the distance between two cities: 50 million times for each.

![The distance to the optimum](/imgs/ex13_11_hybrid_ga.png)

**What to look for.**
The numbers are averages of 30 runs.

| Longer than the optimum | After 1 million distances | After 10 million | After 50 million |
|---|---|---|---|
| GA | 169.83% | 20.86% | 9.34% |
| 2-opt with restarts | 7.06% | 4.94% | 4.17% |
| GA with 2-opt | 7.06% | 2.95% | 0.66% |

- At the start the two methods with 2-opt are equal, because the first population *is* 2-opt from random tours.
- Then the restarts forget everything they have found, and the GA combines good tours.
  So the GA does help, but only together with the local search.
- For many real problems, the best GAs are hybrid ones.
  For the travelling salesman, the crossover EAX of lesson 10.3 has a local search in itself.

**Exercises** ([solutions](/examples/13_permutations/ex13_solutions.md)):

1. Try 10 and 40 individuals, and then 20 individuals where 2-opt improves only a quarter of the tours.
   Where is the balance between the GA and the local search?
2. Our children *inherit* what their parents have learned: the improved tour goes back into the genome.
   Use the improved length as the score, but leave the genome as it was (`write_back=False`).
   What changes?
3. Which small change could a local search use in your own project?
"""  # noqa: E501
import random
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.permutation import G1DListCrossoverOX, G1DListMutatorSimpleInversion
from pyevolve.planning import run_parallel
from pyevolve.planning.benchmark import tour_cost, tsplib_distances
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament

PROBLEM = "eil101"
DISTANCES = tsplib_distances(PROBLEM)
CITIES = range(len(DISTANCES))
OPTIMUM = 629
BUDGET = 50_000_000  # distances that a method may look up
SEEDS = range(1, 31)


class Counter:
    """Counts the distances that are looked up, and remembers the best tour after each of them"""
    def __init__(self):
        self.used = 0
        self.history = []  # (distances, best length)

    def length(self, tour):
        self.used += len(tour)
        result = tour_cost(tour, DISTANCES)
        if not self.history or result < self.history[-1][1]:
            self.history.append((self.used, result))
        return result

    def finished(self):
        return self.used >= BUDGET


def two_opt(tour, counter):
    """Local search: reverses parts of the tour, as long as this makes it shorter; changes the tour itself"""
    size = len(tour)
    better = True
    while better:
        better = False
        for first in range(size - 1):
            a, b = tour[first - 1], tour[first]
            near = DISTANCES[a]
            for last in range(first + 1, size - (first == 0)):
                c, d = tour[last], tour[(last + 1) % size]
                if near[c] + DISTANCES[b][d] < near[b] + DISTANCES[c][d]:
                    tour[first:last + 1] = reversed(tour[first:last + 1])
                    b = tour[first]
                    better = True
            counter.used += 4 * (size - first - 1)
    return tour


def random_tour():
    return random.sample(CITIES, len(CITIES))


def restarts(seed):
    """2-opt from random tours, again and again"""
    random.seed(seed)
    counter = Counter()
    while not counter.finished():
        counter.length(two_opt(random_tour(), counter))
    return counter.history


def ga(seed, population, share=0, write_back=True):
    """A GA; 2-opt improves this share of the new tours before they are evaluated"""
    counter = Counter()

    def evaluate(chromosome):
        tour = chromosome.genomeList
        if share and random.random() < share:
            tour = two_opt(tour[:], counter)
            if write_back:  # the better tour goes back into the genome
                chromosome.genomeList = tour
        return counter.length(tour)

    def initialize(genome, **args):
        genome.genomeList = random_tour()

    genome = G1DList(len(CITIES))
    genome.evaluator.set(evaluate)
    genome.initializator.set(initialize)
    genome.crossover.set(G1DListCrossoverOX)
    genome.mutator.set(G1DListMutatorSimpleInversion)

    engine = GSimpleGA.GSimpleGA(genome, seed=seed)
    engine.setMinimax(Consts.minimaxType["minimize"])
    engine.setPopulationSize(population)
    engine.setGenerations(1_000_000)  # the budget ends the run
    engine.terminationCriteria.set(lambda engine: counter.finished())
    engine.setMutationRate(0.2)
    engine.selector.set(SelectorTournament)
    engine.getPopulation().setParams(tournamentPool=3)
    engine.setSortType(Consts.sortType["raw"])
    engine.evolve(freq_stats=0)
    return counter.history


METHODS = {
    "GA": (ga, 100),
    "2-opt with restarts": (restarts,),
    "GA with 2-opt": (ga, 20, 1),
}


def call(name, seed):
    method, *settings = METHODS[name]
    return method(seed, *settings)


def best_after(history, distances):
    """The best length when this number of distances was looked up"""
    return min((length for used, length in history if used <= distances), default=history[0][1])


def compare(workers=None):
    """Returns the histories of all runs for every method"""
    runs = list(run_parallel(call, [(name, seed) for name in METHODS for seed in SEEDS], workers=workers))
    size = len(SEEDS)
    return {name: runs[index * size:(index + 1) * size] for index, name in enumerate(METHODS)}


def gap(length):
    """How much longer than the optimum, in percent"""
    return 100 * (length / OPTIMUM - 1)


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    marks = [BUDGET * step / 200 for step in range(2, 201)]
    for name, histories in results.items():
        axes.plot([mark / 1e6 for mark in marks],
                  [mean(gap(best_after(history, mark)) for history in histories) for mark in marks], label=name)
    axes.set_yscale("log")
    axes.set_yticks([1, 2, 5, 10, 20, 50, 100, 200], ["1", "2", "5", "10", "20", "50", "100", "200"])
    axes.minorticks_off()
    axes.set_xlabel("distances that were looked up (millions)")
    axes.set_ylabel("longer than the optimum (%, log scale)")
    axes.legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = compare()
    for name, histories in comparison.items():
        gaps = [mean(gap(best_after(history, millions * 1e6)) for history in histories) for millions in (1, 10, 50)]
        print("%-20s longer than the optimum: %6.2f%% after 1 million distances, %5.2f%% after 10, %5.2f%% after 50; "
              "optimum in %d of %d runs" % (
                  name, *gaps, sum(history[-1][1] == OPTIMUM for history in histories), len(histories)))
    try:
        draw(comparison, "hybrid_ga.png")
        print("The picture is in hybrid_ga.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
