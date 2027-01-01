"""A boat with a sonar looks for the deepest point of a lake of 10 km x 10 km.

**One gene means:** one coordinate, a real number in km.
The genome is a `G1DList` of two genes, east and north, so every genome is one point on the lake.

**The idea.**
The score is the depth at this point.
A mutation moves a point a little to the east, west, north or south.
The lake has a trap: a wide basin of 60 m, and far away from it a narrow hole of 92 m.

![The population in the generations 0, 5 and 20: the run above finds the narrow hole, the run below ends in the wide basin](/imgs/ex04_3_deepest_point.png)

**What to look for.**
At first the points are everywhere (*exploration*), and then they move together (*exploitation*).
The GA finds the deep hole in 18 of 30 runs.
In the other runs the points gather in the wide basin too early, and a small step cannot leave it.
The basin is a *local optimum*.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. Try populations of 20, 80 and 160 points.
   How often does the GA find the hole?
2. Switch the mutation off.
   Which points can the GA still reach with crossover alone?
3. Try steps of 0.05 km and of 5 km.
   Which one finds the hole more often?
"""  # noqa: E501
from math import exp

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorReal
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealGaussian
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import GTournamentSelectorAlternative

SIZE = 10  # the lake is a square of 10 km x 10 km
SEEDS = range(1, 31)


def depth(east, north):
    """A wide basin of 60 m and a narrow hole of about 92 m"""
    basin = 60 * exp(-((east - 7) ** 2 + (north - 3) ** 2) / (2 * 2.5 ** 2))
    hole = 90 * exp(-((east - 2.5) ** 2 + (north - 7.5) ** 2) / (2 * 0.7 ** 2))
    return basin + hole


def score(genome):
    east, north = genome
    return depth(east, north)


def in_the_hole(genome):
    return score(genome) > 65


def make_ga(seed, population=40, mutation=0.3, step=0.5):
    """The GA, ready to run; step is the size of a mutation in km"""
    genome = G1DList(2)
    genome.setParams(rangemin=0, rangemax=SIZE, gauss_mu=0, gauss_sigma=step)
    genome.initializator.set(G1DListInitializatorReal)
    genome.mutator.set(G1DListMutatorRealGaussian)
    genome.evaluator.set(score)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(population)
    ga.setGenerations(40)
    ga.setMutationRate(mutation)
    ga.selector.set(GTournamentSelectorAlternative)
    ga.setSortType(Consts.sortType["raw"])
    return ga


def run(seed, **settings):
    """Returns the deepest point that the GA finds"""
    ga = make_ga(seed, **settings)
    ga.evolve(freq_stats=0)
    return ga.bestIndividual()


def snapshots(seed, generations):
    """Returns the points of the whole population in some generations"""
    ga = make_ga(seed)
    points = {}

    def remember(engine):
        if engine.getCurrentGeneration() in generations:
            points[engine.getCurrentGeneration()] = [tuple(individual) for individual in engine.getPopulation()]
        return False

    ga.stepCallback.set(remember)
    ga.evolve(freq_stats=0)
    return points


def draw(seeds, filename, generations=(0, 5, 20)):
    """Draws the lake and the population, one row for each seed"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ticks = [SIZE * i / 100 for i in range(101)]
    depths = [[depth(east, north) for east in ticks] for north in ticks]
    figure, rows = plt.subplots(len(seeds), len(generations), figsize=(11, 3.7 * len(seeds)), squeeze=False,
                                sharex=True, sharey=True, layout="constrained")
    for seed, row in zip(seeds, rows):
        points = snapshots(seed, generations)
        for generation, axes in zip(generations, row):
            water = axes.contourf(ticks, ticks, depths, levels=range(0, 101, 10), cmap="Blues")
            axes.scatter(*zip(*points[generation]), s=18, color="#d62728", edgecolors="white", linewidths=0.5)
            axes.set_title("seed %d, generation %d" % (seed, generation))
            axes.set_aspect("equal")
        row[0].set_ylabel("north (km)")
    for axes in rows[-1]:
        axes.set_xlabel("east (km)")
    figure.colorbar(water, ax=rows, label="depth (m)", shrink=0.7)
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    results = [run(seed) for seed in SEEDS]
    for seed, best in zip(SEEDS, results[:5]):
        print("seed %d: %.1f m deep at %.2f km east, %.2f km north" % (seed, score(best), best[0], best[1]))
    print("The GA finds the deep hole in %d of %d runs" % (sum(map(in_the_hole, results)), len(results)))
    try:
        draw(seeds=(5, 1), filename="deepest_point.png")
        print("The picture is in deepest_point.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
