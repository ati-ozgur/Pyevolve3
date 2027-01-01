"""The thief in the warehouse: what should a GA do with solutions that break a rule?

**One gene means:** load this item into the van (1) or leave it (0).

**The idea.**
The thief of lesson 4.1 is back, now with a van and a warehouse of 100 items.
All items together weigh 5703 kg, and the van carries 1140 kg.
The weight limit is a *constraint*: a rule that every solution must keep.
There are four usual ways to treat a load that is too heavy:

| Way | What happens to a load that is too heavy |
|---|---|
| **score 0** | it is worth nothing |
| **penalty** | every kilo too much costs 5 points |
| **repair** | take the worst items out until it fits, and write the new load into the genome |
| **decoder** | load the chosen items one after the other, and skip those that do not fit |

![The best legal load with the four ways](/imgs/ex12_2_thief_in_the_warehouse.png)

**What to look for.**
The numbers are averages of 30 runs, in percent of the optimum.

| Way | First generation | Generation 50 | Generation 200 |
|---|---|---|---|
| score 0 | 0.00 | 0.00 | 0.00 |
| penalty | 0.00 | 93.65 | 97.13 |
| repair | 94.70 | 100.00 | 100.00 |
| decoder | 89.77 | 98.26 | 98.64 |
| greedy, without a GA | 99.22 | | |

- Random loads hold half of the items, and the van only a fifth of their weight: not one of 100,000 random loads fits.
  So with score 0 all individuals are equally bad, and the GA gets no direction at all.
- The penalty gives a direction: a load with 10 kg too much is better than one with 500 kg too much.
- Repair and decoder never make an illegal load.
  The repair is the best here, because it knows which items are bad.

**Two baselines.**

- The *greedy* rule takes the items with the most value per kilo first.
  It reaches 99.22% at once, more than three of our four GAs.
- *Dynamic programming* computes the optimum, 1660 points, in less than a second.

So nobody needs a GA for this problem, and we use it only because we can check the answer.
With more rules, e.g. several limits at once or items that are only useful together, the exact method becomes too slow, and the GA becomes interesting.

**Exercises** ([solutions](/examples/12_constraints/ex12_solutions.md)):

1. Try the penalties 1, 1.2, 2, 20 and 100 points per kilo.
   Why does the GA never find a legal load with a small penalty?
2. Start with fewer ones: every gene is 1 with a chance of 10% (`share=0.1`).
   Which ways does this help?
3. Sort the items by their value per kilo before the GA starts.
   What does this change for the decoder?
"""  # noqa: E501
import random
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverBinary import G1DBinaryStringXUniform
from pyevolve.planning import run_parallel
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import SelectorTournament

ITEMS = 100
PENALTY = 5  # points for every kilo too much
SEEDS = range(1, 31)


def warehouse(seed=1):
    """Returns (weight, value) of every item; heavy items are worth more, so the choice is hard"""
    chance = random.Random(seed)
    weights = [chance.randint(10, 100) for _ in range(ITEMS)]
    return [(weight, weight + chance.randint(1, 20)) for weight in weights]


GOODS = warehouse()
TOTAL = sum(weight for weight, _ in GOODS)
LIMIT = TOTAL // 5  # the van holds a fifth of everything


def weight(load):
    return sum(item[0] for gene, item in zip(load, GOODS) if gene)


def value(load):
    return sum(item[1] for gene, item in zip(load, GOODS) if gene)


def best_first(places):
    """Sorts the places of items by their value per kilo"""
    return sorted(places, key=lambda place: GOODS[place][1] / GOODS[place][0], reverse=True)


# The four ways to treat a load that is too heavy
def zero(load):
    return value(load) if weight(load) <= LIMIT else 0


def penalty(load):
    """Every kilo too much costs points; the constant keeps the score above 0 and does not change the order"""
    too_much = max(0, weight(load) - LIMIT)
    return value(load) - PENALTY * too_much + PENALTY * (TOTAL - LIMIT)


def repair(load):
    """Takes the worst items out, until the load is light enough, and writes the new load into the genome"""
    too_much = weight(load) - LIMIT
    for place in reversed(best_first(range(ITEMS))):
        if too_much <= 0:
            break
        if load[place]:
            load[place] = 0
            too_much -= GOODS[place][0]
    return value(load)


def decode(load):
    """Loads the chosen items one after the other, and skips those that do not fit"""
    left = LIMIT
    result = []
    for gene, item in zip(load, GOODS):
        fits = gene and item[0] <= left
        result.append(int(fits))
        left -= item[0] if fits else 0
    return result


def decoder(load):
    return value(decode(load))


WAYS = {"score 0": zero, "penalty": penalty, "repair": repair, "decoder": decoder}


# The baselines
def greedy():
    """Takes the item with the most value per kilo that still fits"""
    load, left = [0] * ITEMS, LIMIT
    for place in best_first(range(ITEMS)):
        if GOODS[place][0] <= left:
            load[place] = 1
            left -= GOODS[place][0]
    return value(load)


def optimum():
    """Dynamic programming: best[k] is the best value of a load with at most k kilos"""
    best = [0] * (LIMIT + 1)
    for kilos, points in GOODS:
        for limit in range(LIMIT, kilos - 1, -1):
            best[limit] = max(best[limit], best[limit - kilos] + points)
    return best[LIMIT]


def run(seed, way, share=0.5):
    """Returns the best value of a load that is light enough, in every generation

    `share` is the chance of a one in the first population.
    """
    def start(genome, **args):
        genome.genomeList = [int(random.random() < share) for _ in range(ITEMS)]

    genome = G1DBinaryString(ITEMS)
    genome.initializator.set(start)
    genome.evaluator.set(WAYS[way])
    genome.crossover.set(G1DBinaryStringXUniform)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(100)
    ga.setGenerations(200)
    ga.setGeneMutationRate(1 / ITEMS)
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    values = []

    def remember(engine):
        loads = (decode(load) if way == "decoder" else load for load in engine.getPopulation())
        best = max((value(load) for load in loads if weight(load) <= LIMIT), default=0)
        values.append(max(best, values[-1]) if values else best)

    ga.stepCallback.set(remember)
    ga.evolve(freq_stats=0)
    remember(ga)
    return values


def compare(share=0.5, workers=None):
    """Returns the average run for every way"""
    tasks = [(seed, way, share) for way in WAYS for seed in SEEDS]
    runs = list(run_parallel(run, tasks, workers=workers))
    size = len(SEEDS)
    return {way: [mean(values) for values in zip(*runs[index * size:(index + 1) * size])]
            for index, way in enumerate(WAYS)}


def draw(results, best, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    for way, values in results.items():
        axes.plot([100 * number / best for number in values], label=way)
    axes.axhline(100 * greedy() / best, color="grey", linestyle=":", label="greedy")
    axes.set_xlabel("generation")
    axes.set_ylabel("value (% of the optimum)")
    axes.legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    best_value = optimum()
    print("%d items, %d kg together, limit %d kg" % (ITEMS, TOTAL, LIMIT))
    print("optimum %d, greedy %d (%.2f%%)" % (best_value, greedy(), 100 * greedy() / best_value))
    comparison = compare()
    for name, numbers in comparison.items():
        print("%-8s first generation %6.2f%%, generation 50 %6.2f%%, at the end %6.2f%%" % (
            name, *(100 * numbers[place] / best_value for place in (0, 50, -1))))
    try:
        draw(comparison, best_value, "thief_in_the_warehouse.png")
        print("The picture is in thief_in_the_warehouse.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
