"""Stop the GA when the best tour no longer improves: `GSimpleGA.NoImprovementCriteria` on berlin52.

The criterion stops a run when its best raw score has not improved for *noimprovement_generations* generations, here called the patience; `setGenerations` remains the upper limit::

    ga.setGenerations(1200)
    ga.setParams(noimprovement_generations=100)
    ga.terminationCriteria.set(GSimpleGA.NoImprovementCriteria)

The example solves the TSPLIB instance berlin52 (optimum 7542) with 100 tours, at most 1200 generations, several patiences and two selectors.
All runs of a selector use the same seed, so a stopped run is the beginning of the full run, and the last column shows what the full run still finds after the stop::

    selector    patience  stopped at  last improvement  tour length  full run finds
    ranking           50         314               264        16711    17.2% shorter
    ranking          100         364               264        16711    17.2% shorter
    ranking          200        1200              1116        13837     0.0% shorter
    ranking          300        1200              1116        13837     0.0% shorter
    ranking         none        1200              1116        13837     0.0% shorter
    tournament        50         509               459         8539     1.3% shorter
    tournament       100         559               459         8539     1.3% shorter
    tournament       200         845               645         8442     0.2% shorter
    tournament       300        1187               887         8425     0.0% shorter
    tournament      none        1200               887         8425     0.0% shorter

**Advice: choose the patience carefully.**
With linear ranking (the default selector) and a patience of 100, the rule stopped as intended, but the longer run still found a tour about 17% shorter.
Even 100 generations without improvement did not mean the search was finished.

- The loss depends on the seed and on the GA: over the seeds 1-10 with a patience of 100, the full run found tours 0.6% to 18.3% shorter with linear ranking (10.9% on average), but only 0% to 3.9% shorter with the tournament (0.6% on average).
- Test a few patiences, e.g. 100, 200 and 300, with several seeds on your own problem, and compare them with full runs before you fix one.
- A GA that is still improving at the generation limit, like the one with linear ranking here, needs more generations or a stronger selection, not an earlier stop.
- A stop does not mean that the optimum was found: the best tour of the table is still 12% longer than the optimum.
"""  # noqa: E501
import random

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.permutation import G1DListCrossoverOX, G1DListMutatorSimpleInversion
from pyevolve.planning import run_parallel
from pyevolve.planning.benchmark import TSPLIB_OPTIMA, tour_cost, tsplib_distances
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.SelectionRank import SelectorLinearRanking
from pyevolve.selections.Selectors import GTournamentSelectorAlternative

PROBLEM = "berlin52"
SEED = 1
GENERATIONS = 1200  # the upper limit of every run
POPULATION_SIZE = 100
SELECTORS = {"ranking": SelectorLinearRanking, "tournament": GTournamentSelectorAlternative}
# Stop after this many generations without a shorter tour; as many as the limit: never stop early, the reference
PATIENCES = (50, 100, 200, 300, GENERATIONS)


def random_tour(genome, **_):
    size = genome.getListSize()
    genome.setInternalList(random.sample(range(size), size))


def run(selector, patience, seed=SEED, generations=GENERATIONS):
    """
        Runs the GA and returns (last generation, generation of the last improvement, best tour length)
    """
    random.seed(seed)
    distances = tsplib_distances(PROBLEM)

    genome = G1DList(len(distances))
    genome.evaluator.set(lambda tour: tour_cost(tour, distances))
    genome.initializator.set(random_tour)
    genome.crossover.set(G1DListCrossoverOX)
    genome.mutator.set(G1DListMutatorSimpleInversion)

    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(POPULATION_SIZE)
    ga.setGenerations(generations)
    ga.setMutationRate(0.2)
    ga.selector.set(SELECTORS[selector])
    if selector == "tournament":
        ga.setSortType(Consts.sortType["raw"])  # the tournament compares raw tour lengths
        ga.getPopulation().setParams(tournamentPool=3)

    # Stop when the best tour of the run has not become shorter for `patience` generations
    ga.setParams(noimprovement_generations=patience)
    ga.terminationCriteria.set(GSimpleGA.NoImprovementCriteria)

    ga.evolve(freq_stats=0)
    best, last_improvement = ga.lastImprovement
    return ga.getCurrentGeneration(), last_improvement, int(best)


def run_main():
    print("%s, optimum %d, at most %d generations, seed %d\n" % (PROBLEM, TSPLIB_OPTIMA[PROBLEM], GENERATIONS, SEED))
    print("%-11s %8s %11s %17s %12s %15s" % (
        "selector", "patience", "stopped at", "last improvement", "tour length", "full run finds"))

    tasks = [(selector, patience) for selector in SELECTORS for patience in PATIENCES]
    results = dict(zip(tasks, run_parallel(run, tasks)))
    for (selector, patience), (stopped, last_improvement, best) in results.items():
        full = results[selector, GENERATIONS][2]
        label = "none" if patience == GENERATIONS else str(patience)
        print("%-11s %8s %11d %17d %12d %7.1f%% shorter" % (
            selector, label, stopped, last_improvement, best, 100.0 * (1 - full / best)))


if __name__ == "__main__":
    run_main()
