"""The mutation rate: how many genes should a mutation change?

**The idea.**
The mutation rate is the chance that a gene mutates.
We run the same GA with eight rates, from 0.0003 to 0.5.
The problem is OneMax with 100 bits: the more ones, the better.
A run has 50 individuals and 50 generations, and every point is the average of 20 runs.

![The result with every mutation rate](/imgs/ex08_2_mutation_rate.png)

**What to look for.**

| Ones at the end | 0.0003 | 0.001 | 0.003 | 0.01 | 0.03 | 0.1 | 0.3 | 0.5 |
|---|---|---|---|---|---|---|---|---|
| with crossover | 98.2% | 99.2% | 99.8% | 99.7% | 91.7% | 77.2% | 68.6% | 67.0% |
| without crossover | 69.4% | 74.2% | 80.0% | 84.3% | 82.9% | 77.2% | 70.0% | 67.2% |

- A rate that is too low finds too few new genes, and the search is slow.
- A rate that is too high destroys good individuals faster than selection collects them.
  With 0.5, every child is a completely random individual, so the GA is only a random search.
- The best rates are near 1 / number of genes, here 0.01: one mutation per child on average.
  This is a well-known rule of thumb and a good first try, but not a law.
- With crossover, a low rate does little harm, because crossover does most of the work here.

**Pyevolve and the books.**
In books, the mutation rate is the chance of each gene, and `ga.setGeneMutationRate(0.01)` does this.
The older `ga.setMutationRate(0.01)` does it only if the rate times the number of genes is below 1.
Here it is 1, so every child gets exactly one mutation (exercise 2).
The page [What does the mutation rate mean?](/mutation_rate.md) explains the difference.

**Exercises** ([solutions](/examples/08_mutation/ex08_solutions.md)):

1. Use 20 bits instead of 100.
   Where are the best rates without crossover now?
2. Compare `setGeneMutationRate(0.01)`, `setGenomeMutationCount(1)` and `setMutationRate(0.01)`.
   How many children get no mutation at all?
3. Switch elitism off with `ga.setElitism(False)` and try the rates again.
   Which rates suffer most?
"""
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverBinary import G1DBinaryStringXUniform
from pyevolve.perturbations.MutatorBinary import G1DBinaryStringMutatorFlip
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import SelectorTournament

BITS = 100
RATES = (0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 0.5)
SEEDS = range(1, 21)


def run(seed, set_mutation, crossover=True, bits=BITS, elitism=True):
    """Returns the share of ones, in percent, of the best individual after 50 generations"""
    genome = G1DBinaryString(bits)
    genome.evaluator.set(sum)
    genome.mutator.set(G1DBinaryStringMutatorFlip)
    if crossover:
        genome.crossover.set(G1DBinaryStringXUniform)
    else:
        genome.crossover.clear()

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(50)
    ga.setGenerations(50)
    ga.setElitism(elitism)
    set_mutation(ga)
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    ga.evolve(freq_stats=0)
    return 100 * ga.bestIndividual().score / bits


def average(set_mutation, **settings):
    return mean(run(seed, set_mutation, **settings) for seed in SEEDS)


def try_rates(**settings):
    """Returns the average result for every mutation rate"""
    return [average(lambda ga, rate=rate: ga.setGeneMutationRate(rate), **settings) for rate in RATES]


def report(results):
    print("%-18s %s" % ("rate per gene", " ".join("%6g" % rate for rate in RATES)))
    for name, shares in results.items():
        print("%-18s %s" % (name, " ".join("%6.1f" % share for share in shares)))


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    for name, shares in results.items():
        axes.plot(RATES, shares, ".-", label=name)
    axes.axvline(1 / BITS, color="grey", linestyle=":", label="1 / number of genes")
    axes.set_xscale("log")
    axes.set_xlabel("mutation rate per gene (log scale)")
    axes.set_ylabel("ones in the best individual (%)")
    axes.legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = {"with crossover": try_rates(), "without crossover": try_rates(crossover=False)}
    report(comparison)
    try:
        draw(comparison, "mutation_rate.png")
        print("The picture is in mutation_rate.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
