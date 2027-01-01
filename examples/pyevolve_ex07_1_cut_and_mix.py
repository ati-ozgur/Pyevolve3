"""Cut and mix: cross two parents many times, and look which genes come from whom.

**The idea.**
Crossover builds a child from the genes of two parents.
All 12 genes of our mom are A and all 12 genes of our dad are B, so every gene of a child shows where it comes from.

- **One-point:** cut both parents at one random place, and join the left part of mom and the right part of dad.
- **Two-point:** cut at two random places, and take the middle part from dad.
- **Uniform:** toss a coin for every gene.

![15 children of each crossover, and which genes stay together](/imgs/ex07_1_cut_and_mix.png)

**What to look for.**
These three crossovers never make a new gene: every gene of a child is an old gene of a parent in the same place.
With them, new genes come only from mutation.

The curves on the right show which genes stay together.

| Same parent as gene 1 | Gene 2 | Gene 7 | Gene 12 |
|---|---|---|---|
| one-point | 91% | 45% | 0% |
| two-point | 83% | 51% | 100% |
| uniform | 50% | 50% | 50% |

With one-point crossover, neighbours usually stay together, and the two ends never do.
With two-point crossover, the two ends stay together: it treats the genes like a ring.
Uniform crossover does not care about the places at all.
Lesson 7.2 shows when this matters.

**Pyevolve and the books.**
In Pyevolve, both cuts of the two-point crossover are inside the list, so the first and the last gene always come from the same parent.
In some books and libraries a cut can also be at an end of the list, and then the two ends are sometimes separated (exercise 3).

**Exercises** ([solutions](/examples/07_crossover/ex07_solutions.md)):

1. Compute the numbers of one-point crossover by hand: there are 11 places for the cut.
2. How often is a child only a copy of one parent?
   Count it for the three crossovers, and explain the number of two-point crossover.
3. Write the two-point crossover of Luke's book *Essentials of Metaheuristics*: a cut can also be before the first gene.
   What changes in the curve?
4. Set `Consts.CDefG1DBinaryStringUniformProb`, the chance of the coin, to 0.1.
   How many genes of a child come from dad, and how many children are copies?
"""  # noqa: E501
import random
from statistics import mean

from pyevolve.perturbations.CrossoverBinary import (
    G1DBinaryStringXSinglePoint, G1DBinaryStringXTwoPoint, G1DBinaryStringXUniform)
from pyevolve.representations.G1DBinaryString import G1DBinaryString

GENES = 12
CHILDREN = 20000
CROSSOVERS = {
    "one-point": G1DBinaryStringXSinglePoint,
    "two-point": G1DBinaryStringXTwoPoint,
    "uniform": G1DBinaryStringXUniform,
}


def make_parent(bit):
    parent = G1DBinaryString(GENES)
    parent.genomeList = [bit] * GENES
    return parent


def make_children(crossover, number, seed=1):
    """Returns the first child of many crossovers; a 0 comes from mom, and a 1 from dad"""
    random.seed(seed)
    mom, dad = make_parent(0), make_parent(1)
    return [list(crossover(None, mom=mom, dad=dad, count=2)[0]) for _ in range(number)]


def same_parent(children):
    """Returns for every gene how often, in percent, it comes from the same parent as the first gene"""
    return [100 * mean(child[gene] == child[0] for child in children) for gene in range(GENES)]


def text(child):
    return "".join("AB"[gene] for gene in child)


def draw(filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap

    figure, plots = plt.subplots(1, 4, figsize=(10, 3.2), width_ratios=[1, 1, 1, 1.6], layout="constrained")
    for axes, (name, crossover) in zip(plots, CROSSOVERS.items()):
        axes.pcolormesh(make_children(crossover, 15), cmap=ListedColormap(["tab:blue", "tab:orange"]),
                        edgecolors="white", linewidth=1)
        axes.set_title(name)
        axes.set_xticks([])
        axes.set_yticks([])
        axes.set_xlabel("15 children")
        plots[3].plot(range(1, GENES + 1), same_parent(make_children(crossover, CHILDREN)), ".-", label=name)
    plots[3].set_ylim(0, 105)
    plots[3].set_xlabel("gene")
    plots[3].set_ylabel("same parent as gene 1 (%)")
    plots[3].legend(fontsize=8)
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    for name, crossover in CROSSOVERS.items():
        print("%-9s %s" % (name, " ".join(map(text, make_children(crossover, 5)))))
    print("How often does a gene come from the same parent as gene 1, in percent?")
    for name, crossover in CROSSOVERS.items():
        shares = same_parent(make_children(crossover, CHILDREN))
        print("%-9s %s" % (name, " ".join("%3.0f" % share for share in shares)))
    try:
        draw("cut_and_mix.png")
        print("The picture is in cut_and_mix.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
