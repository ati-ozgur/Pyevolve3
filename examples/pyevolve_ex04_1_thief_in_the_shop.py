"""A thief is in a shop at night, and the bag holds only 20 kg: which of the 15 items should go into it?

**One gene means:** take this item (1) or leave it (0).
So the genome is a `G1DBinaryString` with one bit per item, and every genome is one possible bag.

**The idea.**
The score is the value of the bag, but a bag that is too heavy scores 0.
This is the *knapsack problem*: the same question appears when a company chooses projects for a budget, or loads a van.

**What to look for.**
There are 2^15 = 32,768 possible bags, few enough to try them all, so we know the best one: 5050 euros, and exactly 20 kg.
The GA looks at about 2,000 bags and finds it in 25 of 30 runs; the other runs end with 4900 or 4750 euros.
A GA gives you a good answer, but it does not promise the best one.

For a problem as small as this nobody needs a GA.
We use it because we can check the answer.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. Fill the bag without a GA: first always take the most valuable item that still fits, then the item with the most value per kilo.
   How good are these two simple rules?
2. What does the GA do if `score` forgets the limit?
   Think first, then try it.
3. How many bags are there with 30 items, and with 50?
   How long does it take to try them all, with a million bags per second?
4. Try the limits 10, 5 and 2 kg.
   Why does the GA get worse, although there are fewer bags to choose from?
"""  # noqa: E501
from collections import Counter
from itertools import product

from pyevolve import Consts, GSimpleGA
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import GTournamentSelectorAlternative

LIMIT = 20  # kg
ITEMS = [  # name, weight in kg, value in euros
    ("television", 9, 600),
    ("laptop", 2.5, 950),
    ("painting", 7.5, 1500),
    ("gold ring", 0.5, 450),
    ("silver candlestick", 2.5, 450),
    ("game console", 4.5, 550),
    ("camera", 2, 550),
    ("vase", 4.5, 750),
    ("guitar", 5, 600),
    ("coffee machine", 8, 650),
    ("watch", 0.5, 400),
    ("carpet", 11, 1100),
    ("telephone", 1, 300),
    ("microwave", 10, 300),
    ("books", 6, 150),
]
SEEDS = range(1, 31)


def weight(genome):
    return sum(item[1] for gene, item in zip(genome, ITEMS) if gene)


def value(genome):
    return sum(item[2] for gene, item in zip(genome, ITEMS) if gene)


def score(genome):
    return value(genome) if weight(genome) <= LIMIT else 0


def describe(genome):
    names = [item[0] for gene, item in zip(genome, ITEMS) if gene]
    return "%s  %4.1f kg  %d euros: %s" % ("".join(map(str, genome)), weight(genome), value(genome), ", ".join(names))


def all_bags():
    """Every possible genome: 2 choices for each of the 15 items"""
    return product((0, 1), repeat=len(ITEMS))


def run(seed, evaluator=score):
    """Returns the best bag that the GA finds"""
    genome = G1DBinaryString(len(ITEMS))
    genome.evaluator.set(evaluator)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(40)
    ga.setGenerations(50)
    ga.setMutationRate(0.05)
    ga.selector.set(GTournamentSelectorAlternative)
    ga.setSortType(Consts.sortType["raw"])
    ga.evolve(freq_stats=0)
    return ga.bestIndividual()


if __name__ == "__main__":
    bags = list(all_bags())
    fitting = sum(1 for bag in bags if weight(bag) <= LIMIT)
    print("%d possible bags, %d of them are light enough (%.0f%%)" % (len(bags), fitting, 100 * fitting / len(bags)))
    print("Best of all: %s" % describe(max(bags, key=score)))
    print("GA, seed 1:  %s" % describe(run(seed=1)))

    print("\nValue of the bag that the GA finds, over %d seeds:" % len(SEEDS))
    for euros, runs in sorted(Counter(score(run(seed)) for seed in SEEDS).items(), reverse=True):
        print("%5d euros: %2d runs" % (euros, runs))
