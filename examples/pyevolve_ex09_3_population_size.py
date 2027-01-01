"""Population size or generations: how should a GA spend its evaluations?

**The idea.**
In real projects, the evaluation of an individual often costs the most time.
So the fair question is not "how many individuals?", but "how do I spend 6,000 evaluations?".
We can use 10 individuals for 600 generations, 1,000 individuals for 6 generations, or something between them.

We compare seven sizes on two problems with 40 bits, in 30 runs:

- **OneMax:** the more ones, the better.
- **traps:** 10 groups of 4 bits that only pay off together (lesson 7.2).

![The result of every population size](/imgs/ex09_3_population_size.png)

**What to look for.**

| Score in % of the optimum | 10 | 20 | 50 | 100 | 200 | 500 | 1000 |
|---|---|---|---|---|---|---|---|
| OneMax | 100.0 | 100.0 | 100.0 | 100.0 | 99.9 | 94.0 | 85.3 |
| traps | 85.8 | 86.7 | 91.7 | 93.2 | 92.5 | 84.2 | 76.5 |

- A small population exploits: it has many generations, but it sees only a few different individuals.
  For an easy problem this is enough.
- A large population explores, but it has too few generations to use what it finds.
- The traps need the middle: enough different individuals to contain the good groups, and enough generations to collect them.

**Exercises** ([solutions](/examples/09_population/ex09_solutions.md)):

1. Use 2,000 evaluations, and then 30,000 for the traps.
   Where is the best size now?
2. Switch mutation off (rate 0).
   Which sizes suffer?
3. How long does one evaluation take in your own project, and how many can you afford?
"""  # noqa: E501
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverBinary import G1DBinaryStringXSinglePoint
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import SelectorTournament

BITS = 40
GROUP = 4
EVALUATIONS = 6000
SIZES = (10, 20, 50, 100, 200, 500, 1000)
SEEDS = range(1, 31)


def one_max(bits):
    return sum(bits)


def traps(bits):
    """Groups of 4 bits: 4 ones are worth 4 points, but 0, 1, 2 and 3 ones are worth 3, 2, 1 and 0"""
    ones = [sum(bits[start:start + GROUP]) for start in range(0, BITS, GROUP)]
    return sum(GROUP if count == GROUP else GROUP - 1 - count for count in ones)


PROBLEMS = {"OneMax": one_max, "traps": traps}


def run(seed, problem, size, evaluations=EVALUATIONS, rate=1 / BITS):
    """Returns the best score, in percent of the optimum"""
    genome = G1DBinaryString(BITS)
    genome.evaluator.set(problem)
    genome.crossover.set(G1DBinaryStringXSinglePoint)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(size)
    ga.setGenerations(evaluations // size - 1)  # the first population is evaluated too
    ga.setGeneMutationRate(rate)
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    ga.evolve(freq_stats=0)
    return 100 * ga.bestIndividual().score / BITS


def compare(**settings):
    """Returns the average result of every size"""
    return {name: [mean(run(seed, problem, size, **settings) for seed in SEEDS) for size in SIZES]
            for name, problem in PROBLEMS.items()}


def report(results):
    print("%-12s %s" % ("individuals", " ".join("%6d" % size for size in SIZES)))
    for name, scores in results.items():
        print("%-12s %s" % (name, " ".join("%6.1f" % score for score in scores)))


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    for name, scores in results.items():
        axes.plot(SIZES, scores, ".-", label=name)
    axes.set_xscale("log")
    axes.set_xticks(SIZES, ["%d\n%d" % (size, EVALUATIONS // size) for size in SIZES])
    axes.minorticks_off()
    axes.set_xlabel("individuals (above) and generations (below)")
    axes.set_ylabel("score (% of the optimum)")
    axes.legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = compare()
    report(comparison)
    try:
        draw(comparison, "population_size.png")
        print("The picture is in population_size.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
