"""Selectors compared: the same GA with seven selectors, from weak to strong, on a tour of 52 places in Berlin.

**One gene means:** the next place to visit, as in the tour of ten cities (lesson 4.4).
The problem is `berlin52` from TSPLIB, a well-known collection, and its shortest tour has the length 7542.
Order crossover (OX) and the inversion of a part keep every tour valid; the chapter about permutations explains them.

**The idea.**
Lesson 6.2 showed that strong selection makes everybody the same.
Does this matter when crossover and mutation bring new tours?
Each selector gets 30 runs with 80 tours and 500 generations.

![The shortest tour and the number of different tours, average of 30 runs](/imgs/ex06_3_selectors_compared.png)

**What to look for.**

| Selector | Length after 50 generations | after 100 | after 500 | Different tours after 100 |
|---|---|---|---|---|
| roulette | 22226 | 20856 | 17464 | 79 |
| linear ranking | 19734 | 18222 | 14738 | 79 |
| tournament of 2 | 16926 | 14493 | 10723 | 79 |
| tournament of 3 | 14098 | 11366 | **9050** | 47 |
| tournament of 5 | **12969** | **11330** | 9235 | 15 |
| tournament of 20 | 14045 | 12435 | 9925 | 5 |
| always the best | 20550 | 17836 | 11652 | 3 |

- **Too little pressure** (roulette, linear ranking): the population stays diverse, but it hardly uses what it has found.
- **Too much pressure** (tournament of 20, always the best): soon all tours are nearly the same, and crossover has nothing to mix.
- **The best results are in the middle**, with a tournament of 3 or 5.

The roulette wheel is the weakest one, because the lengths of the tours are close together (lesson 5.2).
Nobody reaches 7542 here: the chapter about permutations shows better crossovers.

**Exercises** ([solutions](/examples/06_selection/ex06_solutions.md)):

1. You only have time for 50 generations.
   Which selector do you take, and is it the best one for 500 generations too?
2. Use 10 times more mutation (0.2 instead of 0.02).
   Is too much pressure still a problem?
3. Your article compares two selectors with one run each.
   What is wrong with this?
"""  # noqa: E501
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations.permutation import G1DListCrossoverOX, G1DListMutatorSimpleInversion
from pyevolve.planning import load_tsp_problem, run_parallel
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.SelectionRank import SelectorLinearRanking
from pyevolve.selections.Selectors import GRankBestSelector, GRouletteWheel, GTournamentSelectorAlternative

OPTIMUM = 7542
GENERATIONS = 500
SEEDS = range(1, 31)
SELECTORS = {  # name: selector, its parameters; from weak to strong
    "roulette": (GRouletteWheel, {}),
    "linear ranking": (SelectorLinearRanking, {}),
    "tournament of 2": (GTournamentSelectorAlternative, {"tournamentPool": 2}),
    "tournament of 3": (GTournamentSelectorAlternative, {"tournamentPool": 3}),
    "tournament of 5": (GTournamentSelectorAlternative, {"tournamentPool": 5}),
    "tournament of 20": (GTournamentSelectorAlternative, {"tournamentPool": 20}),
    "always the best": (GRankBestSelector, {}),
}
PROBLEM = load_tsp_problem("berlin52")
CITIES = list(PROBLEM.get_nodes())
DISTANCES = [[PROBLEM.get_weight(a, b) for b in CITIES] for a in CITIES]


def tour_length(tour):
    return sum(DISTANCES[tour[i - 1]][tour[i]] for i in range(len(tour)))


def run(name, seed, mutation_rate=0.02):
    """Returns the shortest tour and the number of different tours in every generation"""
    genome = G1DList(len(CITIES))
    genome.initializator.set(G1DListTSPInitializatorRandom)
    genome.crossover.set(G1DListCrossoverOX)
    genome.mutator.set(G1DListMutatorSimpleInversion)
    genome.evaluator.set(tour_length)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(80)
    ga.setGenerations(GENERATIONS)
    ga.setMutationRate(mutation_rate)
    selector, params = SELECTORS[name]
    ga.selector.set(selector)
    ga.getPopulation().setParams(**params)
    ga.setSortType(Consts.sortType["raw"])
    lengths, different = [], []

    def look(engine):
        lengths.append(engine.bestIndividual().score)
        different.append(len({tuple(tour) for tour in engine.getPopulation()}))

    ga.stepCallback.set(look)
    ga.evolve(freq_stats=0)
    return lengths, different


def compare(names=tuple(SELECTORS), seeds=SEEDS, mutation_rate=0.02, workers=None):
    """Returns for every selector the average length and the average number of different tours in every generation"""
    tasks = [(name, seed, mutation_rate) for name in names for seed in seeds]
    runs = {name: [] for name in names}
    for (name, _, _), result in zip(tasks, run_parallel(run, tasks, workers)):
        runs[name].append(result)
    return {name: tuple([mean(values) for values in zip(*histories)] for histories in zip(*results))
            for name, results in runs.items()}


def report(results):
    print("%-17s %14s %14s %14s %16s" % ("length after", "50 generations", "100", "500", "different tours"))
    for name, (lengths, different) in results.items():
        print("%-17s %14.0f %14.0f %14.0f %16.0f" % (name, lengths[49], lengths[99], lengths[-1], different[99]))


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, (left, right) = plt.subplots(1, 2, figsize=(10, 3.8), layout="constrained")
    for name, (lengths, different) in results.items():
        left.plot(lengths, label=name)
        right.plot(different, label=name)
    left.axhline(OPTIMUM, color="gray", linestyle=":")
    left.set_ylabel("shortest tour")
    right.set_ylabel("different tours (of 80)")
    for axes in (left, right):
        axes.set_xlabel("generation")
    left.legend(fontsize=8)
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = compare()
    report(comparison)
    try:
        draw(comparison, "selectors_compared.png")
        print("The picture is in selectors_compared.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
