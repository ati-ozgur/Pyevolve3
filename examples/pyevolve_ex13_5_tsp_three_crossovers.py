"""Solve the same random cities with three permutation crossovers: PMX, IGX and Greedy (GX).

Everything else is equal: the cities, the displacement mutator and the seed.
PMX only looks at the two parents, while IGX and Greedy also use the distances between the cities.

Run all three, or only some of them::

    python examples/pyevolve_ex13_5_tsp_three_crossovers.py
    python examples/pyevolve_ex13_5_tsp_three_crossovers.py PMX IGX
"""
import argparse

from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations.permutation import (
    G1DListCrossoverGreedy,
    G1DListCrossoverIGX,
    G1DListCrossoverPMX,
    G1DListMutatorDisplacement,
)
from pyevolve.planning import run_tsp

CROSSOVERS = {"PMX": G1DListCrossoverPMX, "IGX": G1DListCrossoverIGX, "Greedy": G1DListCrossoverGreedy}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compare three crossovers on the same random cities")
    parser.add_argument("crossovers", nargs="*", metavar="CROSSOVER", help="PMX, IGX, Greedy (default: all)")
    args = parser.parse_args()
    unknown = set(args.crossovers) - set(CROSSOVERS)
    if unknown:
        parser.error("unknown crossover: %s (known: %s)" % (", ".join(sorted(unknown)), ", ".join(CROSSOVERS)))

    for name in args.crossovers or CROSSOVERS:
        run_tsp(
            problem_name="tsp_random_cities_Crossover" + name,
            crossover_method=CROSSOVERS[name],
            mutation_method=G1DListMutatorDisplacement,
            initialization_method=G1DListTSPInitializatorRandom,
        )
