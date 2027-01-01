"""Why scaling: when all scores are close together, the roulette wheel hardly prefers the better ones.

**One gene means:** one bit, as in OneMax (lesson 3.1).

**The idea.**
The roulette wheel gives every individual a slice as large as its score.
With the scores 5, 4, 3, 2 and 1, the best one gets a third of the wheel.
Now everybody gets 1000 extra points.
The best one is still 4 points better than the worst one, but the five slices are nearly the same.

*Scaling* computes a new number from the score before the selection: the *fitness*.
The chance to be chosen, in percent:

| Scaling | 1005 | 1004 | 1003 | 1002 | 1001 |
|---|---|---|---|---|---|
| no scaling | 20.0 | 20.0 | 20.0 | 20.0 | 20.0 |
| linear | 24.0 | 22.0 | 20.0 | 18.0 | 16.0 |
| sigma truncation | 32.6 | 26.3 | 20.0 | 13.7 | 7.4 |
| rank | 30.9 | 21.9 | 17.9 | 15.5 | 13.8 |

- **Linear** scaling gives the best one 1.2 times the chance of an average one.
- **Sigma truncation** compares every score with the average, measured in standard deviations.
- **Rank** scaling uses only the place, first to last, and not the score.

The GA then solves OneMax with 50 bits and 1000 extra points, without elitism, so only the selection keeps good individuals.

![The average number of ones in 30 runs](/imgs/ex05_2_why_scaling.png)

**What to look for.**
Without scaling the GA learns nothing: it starts with 25.0 ones and ends with 25.1.
Linear scaling reaches 35.5, and sigma truncation and rank scaling reach 48.7 and 48.5.
The problem is not harder than before: only the selection cannot see the differences any more.

Pyevolve scales by default, with linear scaling, and `ga.setSortType(Consts.sortType["raw"])` switches it off.
Its default selector, linear ranking, uses only the order of the individuals, so you need to think about scaling when you choose the roulette wheel.

**Exercises** ([solutions](/examples/05_fitness/ex05_solutions.md)):

1. Give everybody 0 or 100 extra points instead of 1000.
   Which of the two curves, no scaling or linear, changes?
2. Use tournament selection without scaling.
   How much do the 1000 extra points hurt now?
3. Linear scaling is slow here, because the best one only gets 1.2 times the average (`Consts.CDefScaleLinearMultiplier`).
   Try 1.5 and 2.
   What happens to the chance of the worst one?
4. Your project has a large fixed cost that no solution can avoid.
   What does this do to the roulette wheel?
"""  # noqa: E501
from statistics import mean

from pyevolve import Consts, GSimpleGA, Scaling
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import GRouletteWheel, GRouletteWheel_PrepareWheel

BITS = 50
EXTRA = 1000
SEEDS = range(1, 31)
SCALINGS = {
    "no scaling": None,
    "linear": Scaling.LinearScaling,
    "sigma truncation": Scaling.SigmaTruncScaling,
    "rank": Scaling.RankScaling,
}


def set_scaling(ga, scaling):
    if scaling is None:
        ga.setSortType(Consts.sortType["raw"])  # selection uses the raw scores
    else:
        ga.getPopulation().scaleMethod.set(scaling)


def chances(scores, scaling):
    """Returns how often, in percent, the roulette wheel chooses each of these individuals, best first"""
    ga = GSimpleGA.GSimpleGA(G1DBinaryString(1))
    ga.setPopulationSize(len(scores))
    set_scaling(ga, scaling)
    population = ga.getPopulation()
    population.create(minimax=Consts.minimaxType["maximize"])
    for individual, score in zip(population, sorted(scores, reverse=True)):
        individual.score = score
    population.scale()
    wheel = GRouletteWheel_PrepareWheel(population)
    return [100 * (end - start) for start, end in zip([0] + wheel, wheel)]


def run(seed, scaling, extra=EXTRA, selector=GRouletteWheel):
    """OneMax with some extra points for everybody; returns the average number of ones in every generation"""
    genome = G1DBinaryString(BITS)
    genome.evaluator.set(lambda bits: extra + sum(bits))

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(50)
    ga.setGenerations(100)
    ga.setGeneMutationRate(0.01)
    ga.setElitism(False)  # only the selection keeps good individuals
    ga.selector.set(selector)
    set_scaling(ga, scaling)
    ones = []
    ga.stepCallback.set(lambda engine: ones.append(mean(sum(bits) for bits in engine.getPopulation())))
    ga.evolve(freq_stats=0)
    return ones


def average_run(scaling, **settings):
    """Returns the average of all seeds for every generation"""
    return [mean(ones) for ones in zip(*(run(seed, scaling, **settings) for seed in SEEDS))]


def draw(curves, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    for name, ones in curves.items():
        axes.plot(ones, label=name)
    axes.set_xlabel("generation")
    axes.set_ylabel("average number of ones (of %d)" % BITS)
    axes.legend(loc=(0.7, 0.53))
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    for scores in ([5, 4, 3, 2, 1], [1005, 1004, 1003, 1002, 1001]):
        print("Chance in %% for the scores %s" % scores)
        for name, method in SCALINGS.items():
            print("  %-16s %s" % (name, " ".join("%4.1f" % chance for chance in chances(scores, method))))
    results = {name: average_run(method) for name, method in SCALINGS.items()}
    for name, curve in results.items():
        print("%-16s ones at the start %.1f, at the end %.1f" % (name, curve[0], curve[-1]))
    try:
        draw(results, "why_scaling.png")
        print("The picture is in why_scaling.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
