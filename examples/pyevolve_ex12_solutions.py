"""Solutions of the exercises of chapter 12, constraints.

**12.1, exercise 1: other crossovers.**

| Crossover | 16 queens: attacks left | Solved | 32 queens: attacks left | Solved |
|---|---|---|---|---|
| cycle (CX) | 0.27 | 22 of 30 | 0.20 | 24 of 30 |
| PMX | 0.50 | 16 of 30 | 2.03 | 1 of 30 |
| OX | 0.63 | 12 of 30 | 4.17 | 0 of 30 |
| none | 0.03 | 29 of 30 | 1.03 | 5 of 30 |

In a child of CX, every queen stands where it stood in one of the parents.
PMX moves some queens, and OX moves many: it keeps the *order* of the genes, which is good for tours but means nothing for queens.
With 16 queens, the GA without crossover is even the best one, and with 32 queens CX is.
So always test your GA without crossover too (lesson 8.3).

**12.1, exercise 2: 32 queens.**
Only the permutation with CX solves it often: 24 of 30 runs, with 0.20 attacks left on average.
One queen per column solves it in 2 runs (1.57 attacks left), and any square never (6.57).

**12.1, exercise 3: your own project.**
Examples: a permutation for "everything exactly once", a list of allowed values for each gene, or one gene per group for "choose one of these".
"""  # noqa: E501
from statistics import mean
from unittest.mock import patch

import pyevolve_ex12_1_n_queens as queens

from pyevolve.perturbations.permutation import G1DListCrossoverCycle, G1DListCrossoverOX, G1DListCrossoverPMX
from pyevolve.planning import run_parallel


def attacks_left(seed, name, crossover, rate, number):
    """The result of one run with another number of queens"""
    decode, _, permutation, size = queens.GENOMES[name]
    largest = number ** 2 - 1 if name == "any square" else number - 1
    with patch.object(queens, "QUEENS", number), \
            patch.dict(queens.GENOMES, {name: (decode, largest, permutation, size)}):
        return queens.run(seed, name, crossover, rate)[-1]


def print_queens(title, *settings):
    results = list(run_parallel(attacks_left, [(seed, *settings) for seed in queens.SEEDS]))
    print("%s: %.2f attacks left, solved %d of %d" % (title, mean(results), results.count(0), len(results)))


def solve_n_queens():
    permutation = "permutation of the rows"
    for number in (16, 32):
        for name, crossover, rate in (("CX", G1DListCrossoverCycle, 0.9), ("PMX", G1DListCrossoverPMX, 0.9),
                                      ("OX", G1DListCrossoverOX, 0.9), ("none", G1DListCrossoverOX, 0)):
            print_queens("12.1, 1 %d queens, crossover %-4s" % (number, name), permutation, crossover, rate, number)
    for name in queens.GENOMES:
        print_queens("12.1, 2 32 queens, %-23s" % name, name, G1DListCrossoverCycle, 0.9, 32)


if __name__ == "__main__":
    solve_n_queens()
