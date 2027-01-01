"""Genetic programming: find a formula from examples.

**One gene means:** one part of a formula, a variable or an operation.

**The problem.**
Which formula gives the longest side of a right triangle, if we know the two short sides a and b? We know the answer, sqrt(a² + b²), but the GA sees only 25 pairs of numbers and the right results.

**The idea.**
The genome is a tree that can be calculated: the leaves are `a` and `b`, and the other nodes are `gp_add`, `gp_sub`, `gp_mul` and `gp_sqrt`.
The score is the average error (RMSE), so 0 is perfect.

**What to look for.**

- The GA finds the formula of the books, with the error 0.
- Try the seeds 2 to 9: two of them find this formula, three find a longer one that is also right, and three only come close.
  The longer ones have parts like a - a that do nothing: in genetic programming this is called *bloat*.

The [tutorial](gp_tutorial.md) explains the program.
"""  # noqa: E501
from pyevolve import Consts
from pyevolve import GSimpleGA
from pyevolve import Util
from pyevolve.representations import GTree
import math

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


def main_run():
    genome = GTree.GTreeGP()
    genome.setParams(max_depth=4, method="ramped")
    genome.evaluator += eval_func

    ga = GSimpleGA.GSimpleGA(genome, seed=1)
    ga.setParams(
        gp_terminals=['a', 'b'],
        gp_function_set={"gp_add": 2, "gp_sub": 2, "gp_mul": 2, "gp_sqrt": 1},
    )

    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(50)
    ga.setCrossoverRate(1.0)
    ga.setMutationRate(0.25)
    ga.setPopulationSize(800)

    ga(freq_stats=10)
    best = ga.bestIndividual()
    print(best)


if __name__ == "__main__":
    main_run()
