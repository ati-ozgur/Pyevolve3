"""Several objectives: what if we want two things at the same time?

**One gene means:** take this item (1) or leave it (0), as in lesson 4.1.

**The idea.**
The thief of lesson 4.1 may carry 20 kg and wants a valuable bag, but now also a quiet one.
Every item makes some noise, and the quietest bag is not the most valuable one.
A GA needs one score, so we add both objectives:

score = (1 - share) x value / 5050 + share x (1 - noise / 58)

- The value is divided by 5050, the best possible value, and the noise by 58, the noise of all items together.
  Without this, the larger numbers would decide alone (exercise 1).
- The *share* says how important the noise is, from 0 (not at all) to 1 (only the noise counts).

This is the *weighted sum*.
It gives one answer for one share, so we run the GA for 21 shares.

![Every grey dot is a bag that is light enough](/imgs/ex12_6_several_objectives.png)

**What to look for.**

| Share of the noise | Value in euros | Noise |
|---|---|---|
| 0.00 | 5050 | 21 |
| 0.35 | 4850 | 16 |
| 0.40 | 4700 | 13 |
| 0.55 | 4400 | 10 |
| 0.70 | 3450 | 5 |
| 0.85 | 3050 | 4 |
| 0.90 | 1400 | 1 |
| 0.95 | 450 | 0 |

- There is no best bag any more.
  The orange dots are the *Pareto front*: for each of them, no other bag is at least as good in both objectives and better in one.
- Choosing one of them is the decision of a person, and the GA only shows what is possible.
  Here 650 euros less make the bag more than twice as quiet (from 21 to 10).
- The shares are hard to guess: between 0 and 0.30 nothing changes, and between 0.85 and 0.90 we lose more than half of the value.
- The front has 13 bags, and the weighted sum finds only 8.
  The bags with the noise 8, 9 and 18 lie below the blue line, and no share can find them (exercise 2).

The cost of the staff rostering (lessons 12.3 and 12.5) is a weighted sum too: of fair weekends, fair totals and days of rest.

**There are also GAs for several objectives.**
NSGA-II is the best known one: it keeps a whole Pareto front in its population, so one run is enough.
Pyevolve does not have it, and this course does not cover it.

**Exercises** ([solutions](/examples/12_constraints/ex12_solutions.md)):

1. Use the plain numbers: score = value - noise.
   Which bag do you get, and why?
2. Use 1,001 shares instead of 21, and try all 32,768 bags instead of a GA.
   Does the weighted sum find more of the 13 bags?
3. Use only the value as the score, and make the noise a constraint: a bag that is louder than a limit scores 0.
   Run the GA for every limit from 0 to 21.
   How many of the 13 bags does it find?
"""  # noqa: E501
from itertools import product

from pyevolve import Consts, GSimpleGA
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import SelectorTournament

LIMIT = 20  # kg
ITEMS = [  # name, weight in kg, value in euros, noise when it is carried out
    ("television", 9, 600, 4),
    ("laptop", 2.5, 950, 1),
    ("painting", 7.5, 1500, 5),
    ("gold ring", 0.5, 450, 0),
    ("silver candlestick", 2.5, 450, 6),
    ("game console", 4.5, 550, 2),
    ("camera", 2, 550, 1),
    ("vase", 4.5, 750, 7),
    ("guitar", 5, 600, 9),
    ("coffee machine", 8, 650, 8),
    ("watch", 0.5, 400, 1),
    ("carpet", 11, 1100, 2),
    ("telephone", 1, 300, 3),
    ("microwave", 10, 300, 6),
    ("books", 6, 150, 3),
]
MOST_VALUE, MOST_NOISE = 5050, sum(item[3] for item in ITEMS)
SHARES = [step / 20 for step in range(21)]  # the weight of the noise: 0, 0.05, ..., 1
SEEDS = range(1, 6)


def totals(bag):
    """Returns the weight, the value and the noise of a bag"""
    chosen = [item for gene, item in zip(bag, ITEMS) if gene]
    return tuple(sum(item[place] for item in chosen) for place in (1, 2, 3))


def weighted_sum(bag, share):
    """Both objectives go from 0 to 1, and `share` says how important the noise is"""
    kilos, value, noise = totals(bag)
    if kilos > LIMIT:
        return 0
    return (1 - share) * value / MOST_VALUE + share * (1 - noise / MOST_NOISE)


def run(seed, share):
    """Returns (noise, value) of the best bag"""
    genome = G1DBinaryString(len(ITEMS))
    genome.evaluator.set(lambda bag: weighted_sum(bag, share))

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(60)
    ga.setGenerations(50)
    ga.setGeneMutationRate(1 / len(ITEMS))
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    ga.evolve(freq_stats=0)
    return list(ga.bestIndividual())


def best_bag(share):
    """The best bag of a few runs"""
    return max((run(seed, share) for seed in SEEDS), key=lambda bag: weighted_sum(bag, share))


def all_points():
    """(noise, value) of every bag that is light enough"""
    bags = (totals(bag) for bag in product((0, 1), repeat=len(ITEMS)))
    return {(noise, value) for kilos, value, noise in bags if kilos <= LIMIT}


def pareto_front(points):
    """The points that no other point beats: nobody is more valuable and not louder"""
    front = []
    for noise, value in sorted(points, key=lambda point: (point[0], -point[1])):
        if not front or value > front[-1][1]:
            front.append((noise, value))
    return front


def draw(points, front, found, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(7, 4.5), layout="constrained")
    axes.plot(*zip(*points), ".", color="lightgrey", markersize=3, label="all bags")
    axes.plot(*zip(*front), "o", color="tab:orange", label="Pareto front")
    axes.plot(*zip(*sorted(found)), "x-", color="tab:blue", markersize=9, label="found with the weighted sum")
    axes.set_xlabel("noise (less is better)")
    axes.set_ylabel("value in euros (more is better)")
    axes.legend(loc="lower right")
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    found_points = []
    for number in SHARES:
        result = best_bag(number)
        _, euros, loud = totals(result)
        if (loud, euros) not in found_points:
            found_points.append((loud, euros))
            print("importance of the noise %.2f: %4d euros, noise %2d: %s" % (
                number, euros, loud, ", ".join(item[0] for gene, item in zip(result, ITEMS) if gene)))
    possible = all_points()
    best_points = pareto_front(possible)
    print("%d bags are on the Pareto front, and the weighted sum finds %d of them" % (
        len(best_points), len(set(best_points) & set(found_points))))
    print("Pareto front: %s" % " ".join("%d:%d" % point for point in best_points))
    try:
        draw(possible, best_points, found_points, "several_objectives.png")
        print("The picture is in several_objectives.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
