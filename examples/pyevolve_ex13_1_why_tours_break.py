"""Why do tours break, and what can a crossover do about it?

**One gene means:** the city that comes next, so the genome is a tour and holds every city exactly once (lesson 4.4).

**The problem.**
One-point crossover takes the first part from mom and the rest from dad.
For a tour, this is nearly always wrong: some cities come twice, and others are missing.

| Cities | Legal children | Missing cities on average |
|---|---|---|
| 4 | 22.36% | 0.8 |
| 6 | 10.13% | 1.2 |
| 8 | 5.64% | 1.5 |
| 10 | 2.95% | 1.8 |
| 52 | 0.07% | 8.8 |

**The crossovers.**
The simplest answer is a *repair*: replace every second copy by a missing city.
The *permutation crossovers* never make a broken tour, and they differ in what the child keeps from its parents:

| Crossover | What it keeps |
|---|---|
| one-point with repair | the first part of mom, and as many places of dad as possible |
| PMX | a part of one parent, and as many places of the other one as possible |
| CX | the place of every city, from mom or dad |
| OX | a part of one parent, and the *order* of the other one |
| ERX | the *neighbours* of every city |

A *step* of a tour is a pair of neighbours, and the length of a tour is the length of its steps.
So for a tour it matters who is next to whom, and not who is at place 7.

![The best tour on berlin52 with five crossovers](/imgs/ex13_1_why_tours_break.png)

**What to look for.**
First we make 1,000 children of two good (greedy) tours, and then we run the GA 30 times.

| Crossover | Steps of the child that a parent has | Child longer than its best parent | Tour after 300 generations |
|---|---|---|---|
| one-point with repair | 88% | 20% | 8727 |
| PMX | 89% | 25% | 8674 |
| CX | 66% | 75% | 13438 |
| OX | 94% | 14% | 8884 |
| ERX | 97% | 8% | 8280 |

- ERX keeps the most steps, and it gives the best tours.
- CX keeps every city at its place and breaks many steps, so it is by far the worst here.
  But it was the best one for 32 queens in lesson 12.1, where the place is what matters.
  So ask first what your genes mean, and then choose the crossover.
- The simple repair is as good as PMX and OX here.
  A famous name does not make an operator better, so test it.

Pyevolve has 31 permutation crossovers: see the [overview](/permutation_crossovers.qmd), and lesson 10.3 for a comparison of all of them.

**Exercises** ([solutions](/examples/13_permutations/ex13_solutions.md)):

1. Mom is 0 1 2 3 4 5, dad is 3 5 1 0 2 4, and the cut is in the middle.
   Write down the child, and repair it.
2. For 4 cities, 22% of the children are legal.
   Calculate this number.
3. *Random keys*: give every city a real number, and visit the cities in the order of their numbers.
   Now every genome is a legal tour, and the usual crossovers work.
   Is this GA better?
"""  # noqa: E501
import random
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.permutation import (
    G1DListCrossoverCycle,
    G1DListCrossoverEdge,
    G1DListCrossoverOX,
    G1DListCrossoverPMX,
    G1DListMutatorSimpleInversion,
)
from pyevolve.planning import run_parallel
from pyevolve.planning.benchmark import tour_cost, tsplib_distances
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament

DISTANCES = tsplib_distances("berlin52")
CITIES = range(len(DISTANCES))
OPTIMUM = 7542
SEEDS = range(1, 31)


def length(tour):
    return tour_cost(tour, DISTANCES)


def cut_and_mix(mom, dad):
    """One-point crossover, as in lesson 7.1"""
    cut = random.randrange(1, len(mom))
    return mom[:cut] + dad[cut:]


def repaired(child):
    """Every city that comes a second time is replaced by a missing one"""
    missing = iter(sorted(set(range(len(child))) - set(child)))
    seen = set()
    result = []
    for city in child:
        result.append(next(missing) if city in seen else city)
        seen.add(city)
    return result


def one_point_with_repair(genome, **args):
    children = []
    for mom, dad in ((args["mom"], args["dad"]), (args["dad"], args["mom"]))[:args["count"]]:
        child = mom.clone()
        child.resetStats()
        child.genomeList = repaired(cut_and_mix(mom.genomeList, dad.genomeList))
        children.append(child)
    return (*children, None)[:2]


CROSSOVERS = {
    "one-point with repair": one_point_with_repair,
    "PMX": G1DListCrossoverPMX,
    "CX": G1DListCrossoverCycle,
    "OX": G1DListCrossoverOX,
    "ERX": G1DListCrossoverEdge,
}


def legal_children(cities, trials=100000):
    """Returns the share of legal children of two random tours, and the average number of missing cities"""
    random.seed(1)
    legal = missing = 0
    for _ in range(trials):
        mom, dad = (random.sample(range(cities), cities) for _ in range(2))
        lost = cities - len(set(cut_and_mix(mom, dad)))
        legal += lost == 0
        missing += lost
    return legal / trials, missing / trials


def steps(tour):
    """The pairs of neighbours of a tour, without a direction"""
    return {frozenset(pair) for pair in zip(tour, tour[1:] + tour[:1])}


def greedy_tour(start):
    """Goes always to the nearest city that is not visited yet"""
    tour = [start]
    left = set(CITIES) - {start}
    while left:
        tour.append(min(left, key=lambda city: DISTANCES[tour[-1]][city]))
        left.remove(tour[-1])
    return tour


def inherited_steps(crossover, trials=1000):
    """The share of the steps of a child that one of its parents has too, and how much longer the child is"""
    random.seed(1)
    shares, longer = [], []
    genome = G1DList(len(CITIES))
    for _ in range(trials):
        mom, dad = genome.clone(), genome.clone()
        mom.genomeList, dad.genomeList = (greedy_tour(city) for city in random.sample(CITIES, 2))
        child, _ = crossover(None, mom=mom, dad=dad, count=1)
        child = list(child)
        shares.append(len(steps(child) & (steps(list(mom)) | steps(list(dad)))) / len(child))
        longer.append(length(child) / min(length(list(mom)), length(list(dad))) - 1)
    return mean(shares), mean(longer)


def random_tour(genome, **args):
    genome.genomeList = random.sample(CITIES, len(CITIES))


def run(seed, name):
    """Returns the best length in every generation"""
    genome = G1DList(len(CITIES))
    genome.evaluator.set(length)
    genome.initializator.set(random_tour)
    genome.crossover.set(CROSSOVERS[name])
    genome.mutator.set(G1DListMutatorSimpleInversion)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(100)
    ga.setGenerations(300)
    ga.setMutationRate(0.2)
    ga.selector.set(SelectorTournament)
    ga.getPopulation().setParams(tournamentPool=3)
    ga.setSortType(Consts.sortType["raw"])
    lengths = []
    ga.stepCallback.set(lambda engine: lengths.append(engine.bestIndividual().score))
    ga.evolve(freq_stats=0)
    return lengths + [ga.bestIndividual().score]


def compare(workers=None):
    """Returns the average run for every crossover"""
    tasks = [(seed, name) for name in CROSSOVERS for seed in SEEDS]
    runs = list(run_parallel(run, tasks, workers=workers))
    size = len(SEEDS)
    return {name: [mean(lengths) for lengths in zip(*runs[index * size:(index + 1) * size])]
            for index, name in enumerate(CROSSOVERS)}


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    for name, lengths in results.items():
        axes.plot(lengths, label=name)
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
    for number in (4, 6, 8, 10, 52):
        share, lost = legal_children(number, 20000)
        print("%2d cities: %5.2f%% of the children are legal, %4.1f cities are missing" % (number, 100 * share, lost))
    comparison = compare()
    for name, lengths in comparison.items():
        share, longer = inherited_steps(CROSSOVERS[name])
        print("%-21s steps from the parents %3.0f%%, child longer than its best parent %2.0f%%, at the end %.0f" % (
            name, 100 * share, 100 * longer, lengths[-1]))
    try:
        draw(comparison, "why_tours_break.png")
        print("The picture is in why_tours_break.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
