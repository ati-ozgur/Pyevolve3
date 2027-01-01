"""Genetic programming with lists: the variables can be more than numbers.

**One gene means:** one part of a formula, a list or an operation on lists.

**The problem.**
Find a formula for 2 · a · b, where `a` and `b` are lists with five numbers, and the operations work on every position of the lists.

**What to look for.**

- The GA finds a short formula for it, with the score 1.00.
- The lists are new random ones in every evaluation, so the same formula can get another score the next time.
  Only a formula that is always right keeps the score 1.00.
- With pydot-ng and Graphviz, the program also draws the best tree into `tree.png`.
"""  # noqa: E501
from pyevolve import GSimpleGA
from pyevolve import Consts
from pyevolve.representations import GTree
from pyevolve.perturbations import MutatorTree as Mutators
from math import sqrt
import random

try:
    import pydot_ng as pydot
except ImportError:
    pydot = None


def gp_add(a, b):
    assert len(a) == len(b)
    new_list = [x + y for x, y in zip(a, b)]
    return new_list


def gp_mul(a, b):
    assert len(a) == len(b)
    new_list = [x * y for x, y in zip(a, b)]
    return new_list


def random_lists(size):
    list_a = [random.randint(1, 20) for i in range(size)]
    list_b = [random.randint(1, 20) for i in range(size)]

    return list_a, list_b


def eval_func(chromosome):
    sz = 20
    code_comp = chromosome.getCompiledCode()
    square_accum = 0.0

    for j in range(sz):
        a, b = random_lists(5)
        target_list = gp_add(gp_mul(a, b), gp_mul(a, b))
        ret_list = eval(code_comp)
        square_accum += (sum(target_list) - sum(ret_list))**2

    RMSE = sqrt(square_accum / float(sz))
    score = (1.0 / (RMSE + 1.0))
    return score


def main_run():
    genome = GTree.GTreeGP()
    root = GTree.GTreeNodeGP('a', Consts.nodeType["TERMINAL"])
    genome.setRoot(root)

    genome.setParams(max_depth=2, method="ramped")
    genome.evaluator += eval_func
    genome.mutator.set(Mutators.GTreeGPMutatorSubtree)

    ga = GSimpleGA.GSimpleGA(genome, seed=1)
    ga.setParams(gp_terminals=['a', 'b'], gp_function_set={"gp_add": 2, "gp_mul": 2})

    ga.setMinimax(Consts.minimaxType["maximize"])
    ga.setGenerations(500)
    ga.setCrossoverRate(1.0)
    ga.setMutationRate(0.08)
    ga.setPopulationSize(80)

    ga(freq_stats=1)
    print(ga.bestIndividual())

    if pydot is None:
        print("Install pydot-ng and Graphviz to write tree.png")
    else:
        graph = pydot.Dot()
        try:
            ga.bestIndividual().writeDotGraph(graph)
            graph.write_jpeg('tree.png', prog='dot')
        except pydot.InvocationException:
            print('Graphviz not installed')


if __name__ == "__main__":
    main_run()
