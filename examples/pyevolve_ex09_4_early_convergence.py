"""Early convergence: what can we do if the GA gets stuck too soon?

**The idea.**
A population *converges* when its individuals become more and more alike.
At the end this is good, because the GA exploits what it has found.
But if it happens too early, all individuals are nearly the same, crossover has nothing to mix, and the search stops far from the optimum.

Our GA has this problem: 60 individuals, a strong selection (tournament of 5) and nearly no mutation, on 15 traps of 4 bits.
We try four cures, always with 12,000 evaluations and 30 runs.
*Diversity* is the average share of bits in which two individuals differ: about 50% for random ones.

![The best score and the diversity with every cure](/imgs/ex09_4_early_convergence.png)

**What to look for.**

| Setup | Score (of 60) | Diversity after 1,200 evaluations |
|---|---|---|
| the GA that gets stuck | 52.2 | 1.0% |
| weaker selection (tournament of 2) | 52.9 | 11.8% |
| more mutation (1 / number of bits) | 52.9 | 7.5% |
| larger population (300) | 57.4 | 46.1% |
| restarts (5 short runs, keep the best) | 53.8 | 1.0% |

- The first GA has used only a tenth of its evaluations when its diversity is gone.
  The other nine tenths are wasted.
- The larger population is the slowest at the start, and the best at the end.
- More mutation keeps some diversity until the end, but here it does not bring new solved groups: 4 bits must change together.
- Restarts cost nothing when the search is stuck anyway.

So draw the diversity of your own GA, and not only its best score.

**Exercises** ([solutions](/examples/09_population/ex09_solutions.md)):

1. Combine the larger population with weaker selection, and with more mutation.
   Is it better than the larger population alone?
2. *Random immigrants*: replace the 6 or the 20 worst individuals by random ones in every generation.
   Does this cure work here?
"""  # noqa: E501
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverBinary import G1DBinaryStringXSinglePoint
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import SelectorTournament

BITS = 60
GROUP = 4
EVALUATIONS = 12000
SEEDS = range(1, 31)
USUAL = {"size": 60, "tournament": 5, "rate": 0.002}
CURES = {
    "the GA that gets stuck": {},
    "weaker selection": {"tournament": 2},
    "more mutation": {"rate": 1 / BITS},
    "larger population": {"size": 300},
    "restarts": {"runs": 5},
}


def traps(bits):
    """Groups of 4 bits: 4 ones are worth 4 points, but 0, 1, 2 and 3 ones are worth 3, 2, 1 and 0"""
    ones = [sum(bits[start:start + GROUP]) for start in range(0, BITS, GROUP)]
    return sum(GROUP if count == GROUP else GROUP - 1 - count for count in ones)


def diversity(population):
    """The average share of bits, in percent, in which two individuals differ"""
    size = len(population)
    ones = [sum(column) for column in zip(*population)]
    different = sum(count * (size - count) for count in ones)
    return 100 * different / (size * (size - 1) / 2) / BITS


def run_once(seed, size, tournament, rate, evaluations, callback=None):  # noqa: PLR0913
    """Returns after every generation the evaluations so far, the best score and the diversity"""
    genome = G1DBinaryString(BITS)
    genome.evaluator.set(traps)
    genome.crossover.set(G1DBinaryStringXSinglePoint)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(size)
    ga.setGenerations(evaluations // size - 1)
    ga.setGeneMutationRate(rate)
    ga.selector.set(SelectorTournament)
    ga.getPopulation().setParams(tournamentPool=tournament)
    ga.setSortType(Consts.sortType["raw"])
    history = []
    ga.stepCallback.set(lambda engine: history.append(
        (size * (len(history) + 1), engine.bestIndividual().score, diversity(engine.getPopulation()))))
    if callback is not None:
        ga.stepCallback.add(callback)
    ga.evolve(freq_stats=0)
    return history


def run(seed, runs=1, **settings):
    """One GA, or several shorter ones after each other that share the evaluations"""
    share = EVALUATIONS // runs
    history, best = [], 0
    for restart in range(runs):
        for evaluations, score, different in run_once(seed + 1000 * restart, evaluations=share,
                                                      **{**USUAL, **settings}):
            best = max(best, score)
            history.append((restart * share + evaluations, best, different))
    return history


def average_run(**settings):
    """Returns the evaluations, the average best score and the average diversity"""
    histories = [run(seed, **settings) for seed in SEEDS]
    return [[mean(values) for values in zip(*([step[which] for step in history] for history in histories))]
            for which in range(3)]


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, plots = plt.subplots(1, 2, figsize=(10, 3.8), layout="constrained")
    for axes, which, label in zip(plots, (1, 2), ("best score (of %d)" % BITS, "diversity (% of the bits)")):
        for name, curves in results.items():
            axes.plot(curves[0], curves[which], label=name)
        axes.set_xlabel("evaluations")
        axes.set_ylabel(label)
    plots[1].set_ylim(bottom=0)
    plots[0].legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = {name: average_run(**settings) for name, settings in CURES.items()}
    for name, (evaluations, best, different) in comparison.items():
        tenth = next(step for step, count in enumerate(evaluations) if count >= EVALUATIONS // 10)
        print("%-23s score %4.1f; diversity after %d evaluations %4.1f%%, at the end %4.1f%%" % (
            name, best[-1], EVALUATIONS // 10, different[tenth], different[-1]))
    try:
        draw(comparison, "early_convergence.png")
        print("The picture is in early_convergence.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
