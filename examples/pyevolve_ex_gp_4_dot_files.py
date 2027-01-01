"""Write the trees of a population into a dot file, to look at them.

The problem is the one of [GP 2](/examples/gp/ex_gp_2_formula.md), but the run has only 2 generations: this example is about the pictures.

**What to look for.**

- The step callback (lesson 3.4) writes 40 trees of the first population into `pop.dot`.
  This needs the package pydot-ng.
- Graphviz makes a picture of the file, for example with `dot -Tpng pop.dot -o pop.png`.
- The first trees are random, and most of them are bad: the worst errors are very large.
"""  # noqa: E501
import math

from pyevolve import Consts
from pyevolve import GSimpleGA
from pyevolve import Util
from pyevolve.representations import GTree
from pyevolve.perturbations import MutatorTree as Mutators


rmse_accum = Util.ErrorAccumulator()


def gp_add(a, b):
    return a + b


def gp_sub(a, b):
    return a - b


def gp_mul(a, b):
    return a * b


def gp_sqrt(a):
    return math.sqrt(abs(a))


def eval_func(chromosome):
    global rmse_accum
    rmse_accum.reset()
    code_comp = chromosome.getCompiledCode()

    for a in range(0, 5):
        for b in range(0, 5):
            evaluated = eval(code_comp)
            target = math.sqrt((a * a) + (b * b))
            rmse_accum += (target, evaluated)
    return rmse_accum.getRMSE()


def step_callback(engine):
    if engine.getCurrentGeneration() == 0:
        if not GTree.HAVE_PYDOT:
            print("Install pydot-ng to write pop.dot")
            return False
        GTree.GTreeGP.writePopulationDotRaw(engine, "pop.dot", 0, 40)
    return False


def main_run():
    genome = GTree.GTreeGP()
    genome.setParams(max_depth=6, method="ramped")
    genome.evaluator += eval_func
    genome.mutator.set(Mutators.GTreeGPMutatorSubtree)

    ga = GSimpleGA.GSimpleGA(genome, seed=666)
    ga.stepCallback.set(step_callback)
    ga.setParams(gp_terminals=['a', 'b'], gp_function_set={
        "gp_add": 2, "gp_sub": 2, "gp_mul": 2, "gp_sqrt": 1,
    })

    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(2)
    ga.setCrossoverRate(1.0)
    ga.setMutationRate(0.08)
    ga.setPopulationSize(100)

    ga(freq_stats=5)

    # GTree.GTreeGP.writePopulationDotRaw(ga, "pop.dot", 0, 14)


if __name__ == "__main__":
    main_run()
