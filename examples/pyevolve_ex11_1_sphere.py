"""The sphere function: the easiest landscape for real numbers.

**One gene means:** one variable of the function, a real number between -5.12 and 5.13.

**The problem.**
Find the numbers with the smallest sum of squares.
We know the answer: all numbers are 0.
That is why functions like this one are used to test an algorithm.

**What to look for.**

- There is only one hill (here a pit), so every step in the right direction helps: this is "one hill" of lesson 2.1.
- It is still a lot of work, because the genome has 140 genes.
  The best score falls from 1023 to 26 in the first 500 generations, and then only to 9.5 and 6.7.
- The mutation makes steps of the same size during the whole run.
  At the end they are too large for the last details (lesson 8.1).
"""
from pyevolve.representations import G1DList
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorReal
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealGaussian
from pyevolve import GSimpleGA, Consts


# This is the Sphere Function
def sphere(xlist):
    total = 0
    for i in xlist:
        total += i**2
    return total


def run_main():
    genome = G1DList.G1DList(140)
    genome.setParams(rangemin=-5.12, rangemax=5.13)
    genome.initializator.set(G1DListInitializatorReal)
    genome.mutator.set(G1DListMutatorRealGaussian)
    genome.evaluator.set(sphere)

    ga = GSimpleGA.GSimpleGA(genome, seed=666)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(1500)
    ga.setGeneMutationRate(0.01)
    ga.evolve(freq_stats=500)
    print("best score: %.2f" % ga.bestIndividual().score)


if __name__ == "__main__":
    run_main()
