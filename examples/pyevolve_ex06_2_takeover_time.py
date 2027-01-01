"""Takeover time: how fast do copies of the best individual fill the whole population?

**One gene means:** the name of the individual.
The 100 individuals are the numbers 1 to 100, and the number is also the score.

**The idea.**
We switch off crossover and mutation, so nothing new can appear, and only selection works.
Elitism stays on, so the best one never gets lost.
After some generations everybody is a copy of number 100.
This number of generations is the *takeover time*, a measure of the selection pressure.

![Copies of the best one, and different individuals, average of 30 runs](/imgs/ex06_2_takeover_time.png)

**What to look for.**
Over 30 seeds::

    roulette         takeover in 16 of 30 runs, after 105.2 generations
    linear ranking   takeover in 30 of 30 runs, after  20.3 generations
    tournament of 2  takeover in 30 of 30 runs, after  10.0 generations
    tournament of 3  takeover in 30 of 30 runs, after   6.4 generations
    tournament of 5  takeover in 30 of 30 runs, after   4.6 generations

The right picture shows the other side: the *diversity*, here the number of different individuals.
After 5 generations a tournament of 5 has only 1 left, and linear ranking still has 21.
A GA needs different parents, because crossover can only mix what is there.
In a real GA, crossover and mutation bring new individuals, and the selection removes them again: the two must be in balance.

The roulette wheel starts fast and then gets slow: when only 99 and 100 are left, their slices are nearly the same (lesson 5.2).

**Exercises** ([solutions](/examples/06_selection/ex06_solutions.md)):

1. For a tournament of k and n individuals there is an estimate: (ln n + ln ln n) / ln k generations (Goldberg and Deb 1991).
   How good is it here?
2. Use 1,000 individuals instead of 100.
   Does the takeover need 10 times longer?
3. Switch off elitism.
   How often does the population lose its best individual?
"""  # noqa: E501
from itertools import count
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.SelectionRank import SelectorLinearRanking
from pyevolve.selections.Selectors import GRouletteWheel, GTournamentSelectorAlternative

POPULATION = 100
GENERATIONS = 150
SEEDS = range(1, 31)
SELECTORS = {  # name: selector, its parameters
    "roulette": (GRouletteWheel, {}),
    "linear ranking": (SelectorLinearRanking, {}),
    "tournament of 2": (GTournamentSelectorAlternative, {"tournamentPool": 2}),
    "tournament of 3": (GTournamentSelectorAlternative, {"tournamentPool": 3}),
    "tournament of 5": (GTournamentSelectorAlternative, {"tournamentPool": 5}),
}


def run(seed, selector, params, *, size=POPULATION, generations=GENERATIONS, elitism=True):  # noqa: PLR0913
    """Selection only; returns the copies of the best and the number of different individuals in every generation"""
    genome = G1DList(1)
    numbers = count(1)

    def next_number(individual, **args):
        individual.genomeList = [next(numbers)]

    genome.initializator.set(next_number)  # the individuals are 1, 2, 3, ..., and the number is also the score
    genome.evaluator.set(lambda individual: individual[0])
    genome.crossover.clear()

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(size)
    ga.setGenerations(generations)
    ga.setMutationRate(0)
    ga.setElitism(elitism)
    ga.selector.set(selector)
    ga.getPopulation().setParams(**params)
    ga.setSortType(Consts.sortType["raw"])
    copies, different = [], []

    def look(engine):
        values = [individual[0] for individual in engine.getPopulation()]
        copies.append(values.count(size))
        different.append(len(set(values)))

    ga.stepCallback.set(look)
    ga.evolve(freq_stats=0)
    return copies, different


def compare(selectors, **settings):
    """Returns for every selector the takeover times, and the average copies and different individuals"""
    results = {}
    for name, (selector, params) in selectors.items():
        runs = [run(seed, selector, params, **settings) for seed in SEEDS]
        copies, different = zip(*runs)
        size = settings.get("size", POPULATION)
        times = [history.index(size) if size in history else None for history in copies]
        results[name] = times, [mean(values) for values in zip(*copies)], [mean(values) for values in zip(*different)]
    return results


def report(results):
    for name, (times, _, different) in results.items():
        reached = [time for time in times if time is not None]
        print("%-16s takeover in %2d of %d runs, after %5.1f generations; different after 5 generations: %2.0f" % (
            name, len(reached), len(times), mean(reached) if reached else float("nan"), different[5]))


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, (left, right) = plt.subplots(1, 2, figsize=(10, 3.6), layout="constrained")
    for name, (_, copies, different) in results.items():
        left.plot(copies[:41], label=name)
        right.plot(different[:41], label=name)
    left.set_ylabel("copies of the best")
    right.set_ylabel("different individuals")
    for axes in (left, right):
        axes.set_xlabel("generation")
    right.legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = compare(SELECTORS)
    report(comparison)
    try:
        draw(comparison, "takeover_time.png")
        print("The picture is in takeover_time.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
