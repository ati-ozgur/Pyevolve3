"""Does the cut matter?
The same GA with three crossovers, on a problem whose bits work in groups.

**The problem.**
There are 32 bits in 8 groups of 4, and every group is a *trap*.

| Ones in the group | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Points | 3 | 2 | 1 | 0 | 4 |

The best group is 1111 with 4 points, but every single step towards it costs a point, except the last one.
So small steps lead to 0000 with 3 points.
A group only pays off when its 4 bits are right together, so they depend on each other.

**The idea.**
A good crossover should carry a solved group into the child without breaking it.
We place the bits of a group in two ways:

- **Neighbours:** bits 1 to 4 are the first group, bits 5 to 8 the second one, and so on.
- **Scattered:** the bits of a group are 8 places apart.

The problem is the same, and only the order of the bits in the list is different.
The curves are averages of 30 runs, and every run has 200 individuals.

![Solved groups with every crossover](/imgs/ex07_2_does_the_cut_matter.png)

**What to look for.**

| Solved groups at the end | Neighbours | Scattered |
|---|---|---|
| one-point | 7.5 | 2.2 |
| two-point | 7.1 | 2.7 |
| uniform | 2.4 | 2.2 |
| no crossover | 3.9 | 3.6 |

- With neighbours, one cut breaks at most one group, so the child gets solved groups from both parents.
- Uniform crossover breaks nearly every group in which the parents differ.
  It is even worse than no crossover at all.
- With scattered bits, every cut breaks many groups, and none of the three crossovers helps any more.

So the order of the genes is a part of the representation.
Put genes that depend on each other next to each other, or choose a crossover that knows your groups (for example `G1DListCrossoverUniformBlock`).

**Exercises** ([solutions](/examples/07_crossover/ex07_solutions.md)):

1. Why is it a trap?
   Compute the average points of a random group whose first bit is 0, and of one whose first bit is 1.
2. Give one point for every 1, as in OneMax, so that no bit depends on another one.
   Which crossover is the fastest now?
3. Try populations of 50, 100 and 400 individuals.
   Do they help one-point crossover, and do they help uniform crossover?
"""  # noqa: E501
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverBinary import (
    G1DBinaryStringXSinglePoint, G1DBinaryStringXTwoPoint, G1DBinaryStringXUniform)
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import SelectorTournament

GROUPS = 8
SIZE = 4  # bits in a group
SEEDS = range(1, 31)
CROSSOVERS = {
    "one-point": G1DBinaryStringXSinglePoint,
    "two-point": G1DBinaryStringXTwoPoint,
    "uniform": G1DBinaryStringXUniform,
    "no crossover": None,
}
PLACES = {  # the places of the bits of every group
    "neighbours": [[group * SIZE + bit for bit in range(SIZE)] for group in range(GROUPS)],
    "scattered": [[group + bit * GROUPS for bit in range(SIZE)] for group in range(GROUPS)],
}


def trap(ones):
    """4 ones are worth 4 points, but 0, 1, 2 and 3 ones are worth 3, 2, 1 and 0"""
    return SIZE if ones == SIZE else SIZE - 1 - ones


def score(bits, places, points=trap):
    return sum(points(sum(bits[place] for place in group)) for group in places)


def solved_groups(bits, places):
    return sum(all(bits[place] for place in group) for group in places)


def run(seed, crossover, places, population=200, points=trap):
    """Returns how many of the groups the best individual has solved in every generation"""
    genome = G1DBinaryString(GROUPS * SIZE)
    genome.evaluator.set(lambda bits: score(bits, places, points))
    if crossover is None:
        genome.crossover.clear()
    else:
        genome.crossover.set(crossover)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(population)
    ga.setGenerations(30)
    ga.setGeneMutationRate(0.005)
    ga.selector.set(SelectorTournament)
    ga.getPopulation().setParams(tournamentPool=3)
    ga.setSortType(Consts.sortType["raw"])
    solved = []
    ga.stepCallback.set(lambda engine: solved.append(solved_groups(engine.bestIndividual(), places)))
    ga.evolve(freq_stats=0)
    return solved


def average_run(crossover, places, **settings):
    return [mean(solved) for solved in zip(*(run(seed, crossover, places, **settings) for seed in SEEDS))]


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, plots = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True, layout="constrained")
    for axes, (layout, curves) in zip(plots, results.items()):
        for name, solved in curves.items():
            axes.plot(solved, label=name)
        axes.set_title("the bits of a group are %s" % layout)
        axes.set_xlabel("generation")
        axes.set_ylim(0, GROUPS)
    plots[0].set_ylabel("solved groups (of %d)" % GROUPS)
    plots[1].legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = {layout: {name: average_run(crossover, places) for name, crossover in CROSSOVERS.items()}
                  for layout, places in PLACES.items()}
    for layout, curves in comparison.items():
        print("%-10s %s" % (layout, ", ".join("%s %.1f" % (name, solved[-1]) for name, solved in curves.items())))
    try:
        draw(comparison, "does_the_cut_matter.png")
        print("The picture is in does_the_cut_matter.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
