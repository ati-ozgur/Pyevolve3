"""Build the best PC for games for 1,000 euros: a processor, a graphics card, memory, a disk, a screen and a case.

**One gene means:** the chosen part.
Every gene has its own list of possible values: gene 1 is one of 5 processors, gene 3 one of 4 memory sizes.
In Pyevolve these lists are called *alleles* (`GAlleles`), and a gene can hold any Python object, here a tuple with name, price and points.

**The idea.**
The slower one of processor and graphics card decides how fast a game runs, so both must fit together.
The other parts add a few points, and a PC that is too expensive scores 0.
All prices and points are invented.

**What to look for.**
Only 4,800 PCs are possible, so we can try them all: the best one has 90 points and costs 990 euros.
The GA finds it in 24 of 30 runs, and the other runs end with 88 or 89 points.
The initializator and the mutator know the alleles, so a processor never lands in the place of the disk.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. Go through the parts in the order of the list, and always buy the most expensive one that still fits the budget.
   How good is this PC, and what is wrong with it?
2. Try the budgets 400, 700, 1,300 and 2,300 euros.
   Which one is the most difficult for the GA, and why?
3. What goes wrong with the default mutator of `G1DList`, which swaps two genes?
"""  # noqa: E501
from itertools import product

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorAllele
from pyevolve.perturbations.CrossoverG1DList import G1DListCrossoverUniform
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorAllele
from pyevolve.representations.G1DList import G1DList
from pyevolve.representations.GAllele import GAlleleList, GAlleles
from pyevolve.selections.Selectors import GTournamentSelectorAlternative

BUDGET = 1000  # euros
PARTS = {  # name, price in euros, points; all invented
    "processor": [("4 cores", 90, 40), ("6 cores", 160, 60), ("8 cores", 260, 80), ("12 cores", 390, 95),
                  ("16 cores", 560, 110)],
    "graphics": [("built in", 0, 10), ("small", 180, 45), ("medium", 300, 70), ("large", 480, 90), ("huge", 900, 120)],
    "memory": [("8 GB", 30, -15), ("16 GB", 55, 0), ("32 GB", 100, 6), ("64 GB", 190, 8)],
    "disk": [("500 GB", 40, 0), ("1 TB", 65, 4), ("2 TB", 115, 7), ("4 TB", 220, 9)],
    "screen": [("22 inch", 90, 0), ("24 inch", 130, 4), ("27 inch", 210, 9), ("32 inch", 340, 12)],
    "case": [("plain", 40, 0), ("quiet", 85, 3), ("glass", 130, 4)],
}
SEEDS = range(1, 31)


def price(pc):
    return sum(part[1] for part in pc)


def points(pc):
    """The slower one of processor and graphics card sets the speed for games; the other parts add to it"""
    processor, graphics, *others = pc
    return min(processor[2], graphics[2]) + sum(part[2] for part in others)


def score(pc):
    return max(0, points(pc)) if price(pc) <= BUDGET else 0


def describe(pc):
    return "%3d points, %4d euros: %s" % (points(pc), price(pc), ", ".join(
        "%s %s" % (part[0], name) for name, part in zip(PARTS, pc)))


def all_pcs():
    return product(*PARTS.values())


def run(seed):
    """Returns the best PC that the GA finds"""
    genome = G1DList(len(PARTS))
    genome.setParams(allele=GAlleles([GAlleleList(list(parts)) for parts in PARTS.values()]))
    genome.initializator.set(G1DListInitializatorAllele)
    genome.mutator.set(G1DListMutatorAllele)
    genome.crossover.set(G1DListCrossoverUniform)
    genome.evaluator.set(score)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(30)
    ga.setGenerations(30)
    ga.setMutationRate(0.1)
    ga.selector.set(GTournamentSelectorAlternative)
    ga.setSortType(Consts.sortType["raw"])
    ga.evolve(freq_stats=0)
    return ga.bestIndividual()


if __name__ == "__main__":
    pcs = list(all_pcs())
    best = max(pcs, key=score)
    print("%d possible PCs, %d of them cost at most %d euros" % (
        len(pcs), sum(price(pc) <= BUDGET for pc in pcs), BUDGET))
    print("Best of all: %s" % describe(best))
    print("GA, seed 1:  %s" % describe(run(seed=1)))
    scores = [score(run(seed)) for seed in SEEDS]
    print("The GA finds %d points in %d of %d runs, and never less than %d" % (
        score(best), scores.count(score(best)), len(SEEDS), min(scores)))
