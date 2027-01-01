"""Crossover for real numbers: where do the children of two parents lie?

**The idea.**
Real genes can do more than change places: a crossover can also compute new numbers from the two parents.

- **Uniform:** toss a coin for every gene, as in lesson 7.1.
- **Arithmetic:** every child is a weighted average of both parents, with one random weight for all genes.
- **SBX** (simulated binary crossover): toss a coin for every gene.
  Either the gene stays as it is, or its new value lies near the value of one of the parents, a little inside or outside.
  The further apart the parents are, the larger the steps.

Two parents with two genes each are two points on a map.
We draw 1,000 children of the parents (20, 30) and (60, 70).

![1,000 children of two parents with every crossover](/imgs/ex07_3_real_crossover.png)

Then a GA with 10 real genes looks for a goal, in 30 runs for each crossover.
In one case the goal is inside the region of the first population, and in the other case outside.

**What to look for.**
Uniform crossover only finds the corners of the rectangle between the parents, and arithmetic crossover only the line between them.
SBX makes clouds around the corners.
The crosses in the clouds are the children with only one new gene.

| Crossover | Children outside the rectangle | Distance at the end, goal inside | Distance at the end, goal outside |
|---|---|---|---|
| uniform | 0% | 0.3 | 51.8 |
| arithmetic | 0% | 0.3 | 120.1 |
| SBX | 43% | 0.3 | 47.4 |

If the goal is inside, all three are equally good.
If it is outside, the crossover must be able to leave the region of the parents.
Arithmetic crossover pulls the population to its middle, so only mutation can move it, and that is slow.
SBX can leave the region, but with its usual setting the steps are small, and it is only a little better than uniform crossover.
Exercise 1 changes this.

**Pyevolve and the books.**
Books describe both crossovers in more than one way, so write in an article which one you used.

- **SBX:** the paper of Deb and Agrawal (1995) crosses each gene with a chance of 50%, and so does Pyevolve.
  Up to version 0.9, Pyevolve crossed every gene (exercise 3).
- **Arithmetic:** Pyevolve draws a new weight for each of the two children.
  In other books the second child gets the rest: if the first one takes 30% of mom, the second one takes 70%.

**Exercises** ([solutions](/examples/07_crossover/ex07_solutions.md)):

1. The parameter `sbx_eta` says how close the children stay to their parents (10 by default).
   Try 2 and 50 with `genome.setParams(sbx_eta=2)`.
2. Write *line recombination* of Luke's book: arithmetic crossover with a weight between -0.25 and 1.25.
   Does it reach the goal outside?
3. Cross every gene with `sbx_gene_rate=1.0`, as in the older versions of Pyevolve.
   What changes?
"""  # noqa: E501
import random
from math import dist
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverG1DList import (
    G1DListCrossoverRealArithmetic, G1DListCrossoverRealSBX, G1DListCrossoverUniform)
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealGaussian
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament

MOM, DAD = [20, 30], [60, 70]
GENES = 10
SEEDS = range(1, 31)
CROSSOVERS = {
    "uniform": G1DListCrossoverUniform,
    "arithmetic": G1DListCrossoverRealArithmetic,
    "SBX": G1DListCrossoverRealSBX,
}
STARTS = {  # the first population is between low and high, and the goal is the same number for all genes
    "goal inside the start": (-50, 50, 10),
    "goal outside the start": (0, 50, 80),
}


def real_genome(genes, **params):
    genome = G1DList(len(genes))
    genome.genomeList = list(genes)
    genome.setParams(rangemin=-100, rangemax=100, gauss_mu=0, gauss_sigma=1, **params)
    return genome


def make_children(crossover, number=500, seed=1, **params):
    """Returns both children of many crossovers of the same two parents"""
    random.seed(seed)
    mom, dad = real_genome(MOM, **params), real_genome(DAD, **params)
    return [list(child) for _ in range(number) for child in crossover(None, mom=mom, dad=dad, count=2)]


def share_outside(children):
    """How many children, in percent, have a gene that is not between the genes of the parents"""
    return 100 * mean(any(not low <= gene <= high for gene, low, high in zip(child, MOM, DAD)) for child in children)


def run(seed, crossover, start, **params):
    """Returns the distance of the best individual from the goal"""
    low, high, goal = start
    genome = real_genome([0] * GENES, **params)

    def random_start(individual, **args):
        individual.genomeList = [random.uniform(low, high) for _ in range(GENES)]

    genome.initializator.set(random_start)
    genome.mutator.set(G1DListMutatorRealGaussian)
    genome.crossover.set(crossover)
    genome.evaluator.set(lambda genes: dist(genes, [goal] * GENES))

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(80)
    ga.setGenerations(100)
    ga.setGeneMutationRate(0.1)
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    ga.evolve(freq_stats=0)
    return ga.bestIndividual().score


def report(crossovers, **params):
    for name, crossover in crossovers.items():
        ends = ["%s %5.1f" % (label, mean(run(seed, crossover, start, **params) for seed in SEEDS))
                for label, start in STARTS.items()]
        print("%-16s %3.0f%% of the children outside; distance at the end: %s" % (
            name, share_outside(make_children(crossover, **params)), ", ".join(ends)))


def draw(filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, plots = plt.subplots(1, len(CROSSOVERS), figsize=(10, 3.6), sharex=True, sharey=True, layout="constrained")
    for axes, (name, crossover) in zip(plots, CROSSOVERS.items()):
        axes.plot(*zip(*make_children(crossover)), ".", markersize=4, alpha=0.4, label="1,000 children")
        axes.plot(*zip(MOM, DAD), "o", color="tab:red", label="parents")
        axes.set_title(name)
        axes.set_xlabel("gene 1")
        axes.set_aspect("equal")
    plots[0].set_ylabel("gene 2")
    plots[0].legend(loc="center", fontsize=8)
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    report(CROSSOVERS)
    try:
        draw("real_crossover.png")
        print("The picture is in real_crossover.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
