"""Who gets chosen: ask each selector 10,000 times, and count how often it chooses each individual.

**The idea.**
Selection decides who becomes a parent.
We take one population of 10 individuals, without any evolution, and only look at the choices.
One individual is much better than the others: the scores are 30, 9, 8, 7, 6, 5, 4, 3, 2 and 1.

- **Roulette wheel:** every individual gets a slice as large as its score.
- **Linear ranking:** only the place counts, and the chance falls in equal steps from the first to the last.
- **Tournament of k:** draw k individuals at random, and the best of them wins.

![How often each individual is chosen](/imgs/ex06_1_who_gets_chosen.png)

**What to look for.**
The blue bars are counted and the orange points are computed, and they agree.

| Chosen | Best one | Second one | Worst one |
|---|---|---|---|
| roulette | 40.0% | 12.0% | 1.3% |
| linear ranking | 15.0% | 13.9% | 5.0% |
| tournament of 2 | 19.0% | 17.0% | 1.0% |
| tournament of 5 | 41.0% | 26.3% | 0.001% |

A selector that prefers the best ones strongly has a high *selection pressure*: it exploits more and explores less.
The roulette wheel sees that 30 is much more than 9, and the others only see that it is the first.
The size of the tournament is the simplest way to set the pressure.

**Exercises** ([solutions](/examples/06_selection/ex06_solutions.md)):

1. Change the best score from 30 to 9.5, and then to 1000.
   Which selectors notice it?
2. Compute by hand how often a tournament of 3 chooses the best one and the worst one.
   Then count it.
3. `GRankBestSelector` always chooses the best one.
   What does crossover do then?
4. Pyevolve has a second tournament, `GTournamentSelector`.
   Count its choices with a pool of 2: what is different?
"""
from collections import Counter

from pyevolve import Consts, GSimpleGA
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.SelectionRank import SelectorLinearRanking
from pyevolve.selections.Selectors import GRouletteWheel, GTournamentSelectorAlternative

SCORES = [30, 9, 8, 7, 6, 5, 4, 3, 2, 1]
DRAWS = 10000


def make_population(scores):
    """A population whose individuals have these scores, best first"""
    genome = G1DList(1)
    ga = GSimpleGA.GSimpleGA(genome, seed=1)
    ga.setPopulationSize(len(scores))
    ga.setSortType(Consts.sortType["raw"])
    population = ga.getPopulation()
    population.create(minimax=Consts.minimaxType["maximize"])
    for place, (individual, score) in enumerate(zip(population, sorted(scores, reverse=True))):
        individual.genomeList = [place]  # the gene is the place, so that we can recognize the individual
        individual.score = score
    population.sort()
    return population


def count_choices(selector, scores=SCORES, draws=DRAWS, **params):
    """Returns how often, in percent, the selector chooses each individual, best first"""
    population = make_population(scores)
    population.setParams(**params)
    key = (selector.__name__, tuple(scores))  # some selectors keep their wheel for one population and generation
    chosen = Counter(selector(population, popID=key)[0] for _ in range(draws))
    return [100 * chosen[place] / draws for place in range(len(scores))]


def roulette_chances(scores):
    """Every score is a slice of the wheel"""
    return [100 * score / sum(scores) for score in scores]


def ranking_chances(scores, pressure=1.5):
    """The chance falls in equal steps from the best place to the last one"""
    size = len(scores)
    return [100 * ((2 - pressure) / size + 2 * (size - 1 - place) * (pressure - 1) / (size * (size - 1)))
            for place in range(size)]


def tournament_chances(scores, pool):
    """An individual wins if nobody better is in the pool, and the pool is not only filled with worse ones"""
    size = len(scores)
    return [100 * ((size - place) ** pool - (size - place - 1) ** pool) / size ** pool for place in range(size)]


def compare(scores=SCORES):
    """Returns for every selector the counted and the computed percentages"""
    return {
        "roulette": (count_choices(GRouletteWheel, scores), roulette_chances(scores)),
        "linear ranking": (count_choices(SelectorLinearRanking, scores), ranking_chances(scores)),
        "tournament of 2": (count_choices(GTournamentSelectorAlternative, scores, tournamentPool=2),
                            tournament_chances(scores, 2)),
        "tournament of 5": (count_choices(GTournamentSelectorAlternative, scores, tournamentPool=5),
                            tournament_chances(scores, 5)),
    }


def report(results, scores=SCORES):
    print("%-24s %s" % ("score", " ".join("%5d" % score for score in scores)))
    for name, (counted, computed) in results.items():
        print("%-15s %-8s %s" % (name, "counted", " ".join("%5.1f" % percent for percent in counted)))
        print("%-15s %-8s %s" % ("", "computed", " ".join("%5.1f" % percent for percent in computed)))


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, plots = plt.subplots(1, len(results), figsize=(10, 3), sharey=True, layout="constrained")
    places = range(len(SCORES))
    for axes, (name, (counted, computed)) in zip(plots, results.items()):
        axes.bar(places, counted, color="tab:blue", label="counted")
        axes.plot(places, computed, "o", color="tab:orange", markersize=4, label="computed")
        axes.set_title(name)
        axes.set_xticks(places, SCORES, fontsize=8)
        axes.set_xlabel("score")
    plots[0].set_ylabel("chosen (%)")
    plots[0].legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = compare()
    report(comparison)
    try:
        draw(comparison, "who_gets_chosen.png")
        print("The picture is in who_gets_chosen.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
