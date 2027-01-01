"""A tree as the genome: the first step to genetic programming.

**One gene means:** the number in one node of a tree.

**The idea.**
A list has a fixed length, but a tree can grow and shrink.
The crossover exchanges two branches, and the parameters `max_depth` and `max_siblings` keep the trees small.

**What to look for.**

- Every node gives more points the smaller its number is: a 0 gives 10 points.
- So a good tree has many nodes, and small numbers in them.
  With a depth of 3 and two branches per node, a tree has at most 15 nodes, and the best possible score is 150.
"""
from pyevolve import GSimpleGA
from pyevolve.representations import GTree
from pyevolve.perturbations.CrossoverTree import GTreeCrossoverSinglePointStrict


def eval_func(chromosome):
    score = 0.0
    # If you want to add score values based in the height of the Tree, the extra code is commented.

    # height = chromosome.getHeight()

    for node in chromosome:
        score += (100 - node.getData()) * 0.1

    # if height <= chromosome.getParam("max_depth"):
    #   score += (score*0.8)

    return score


def run_main():
    genome = GTree.GTree()
    root = GTree.GTreeNode(2)
    genome.setRoot(root)
    genome.processNodes()

    genome.setParams(max_depth=3, max_siblings=2, method="grow")
    genome.evaluator.set(eval_func)
    genome.crossover.set(GTreeCrossoverSinglePointStrict)

    ga = GSimpleGA.GSimpleGA(genome, seed=1)
    ga.setGenerations(100)
    ga.setMutationRate(0.05)

    ga.evolve(freq_stats=10)
    print(ga.bestIndividual())


if __name__ == "__main__":
    run_main()
