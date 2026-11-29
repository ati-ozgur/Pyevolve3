"""
Steel slab sequencing as a TSP

The bundled steel datasets (`pyevolve/planning/data/steel/*.csv`, 800 and 2000 slabs) are converted
into TSPLIB files with `pyevolve.planning.steel` and the slab order is then optimized by the GA.
Each slab is a city; the distance from slab `a` to slab `b` is the cost of processing `b` right after `a`.

Two transition costs are compared:

- `simple`: weighted width/thickness/carbon differences plus grade and mold change penalties (a symmetric `TSP`)
- `widening`: the same, but moving to a wider slab costs 3x as much as moving to a narrower one (an `ATSP`)

The `.tsp` files are written to `./steel_tsp` in the current working directory (the 2000-slab `ATSP` file is
about 17 MB) and read back with the TSPLIB parser.
The GA minimizes the length of the closed tour, the same objective as the other TSP examples.
"""

import random
import time
from pathlib import Path

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations.CrossoverG1DListTspPermutations import G1DListCrossoverOX
from pyevolve.perturbations.MutatorG1DListPermutations import G1DListMutatorSwap
from pyevolve.planning.datasets import DATA_ROOT
from pyevolve.planning.steel import read_slabs, slabs_to_tsp
from pyevolve.planning.tsplib import parse_tsplib
from pyevolve.representations import G1DList

DATASETS = [
    "slab_data_csp_final_number_of_orders_80_piece_count_per_order_10",
    "slab_data_csp_final_number_of_orders_200_piece_count_per_order_10",
]
COSTS = ["simple", "widening"]
OUTPUT_DIRECTORY = Path("steel_tsp")


def convert(dataset, cost):
    """Write ``steel_tsp/<dataset>-<cost>.tsp`` from the bundled CSV and return its path."""
    OUTPUT_DIRECTORY.mkdir(exist_ok=True)
    tsp_path = OUTPUT_DIRECTORY / f"{dataset}-{cost}.tsp"
    with DATA_ROOT.joinpath("steel", f"{dataset}.csv").open(newline="") as csv_file:
        slabs = read_slabs(csv_file)
    with open(tsp_path, "w") as tsp_file:
        slabs_to_tsp(slabs, cost=cost, name=f"{dataset}-{cost}", out=tsp_file)
    return tsp_path


def distance_matrix(problem):
    nodes = list(problem.get_nodes())
    return [[problem.get_weight(i, j) for j in nodes] for i in nodes]


def tour_cost(matrix, chromosome):
    tour = chromosome.getInternalList()
    return sum(matrix[tour[i - 1]][tour[i]] for i in range(len(tour)))


def run(tsp_path, generations=100, population_size=80, random_seed=1024):
    problem = parse_tsplib(tsp_path.read_text())
    matrix = distance_matrix(problem)

    random.seed(random_seed)
    genome = G1DList.G1DList(problem.dimension)
    genome.setParams(distance_matrix_list=matrix)  # used by distance-aware crossovers (Greedy, IGX, SCX)
    genome.evaluator.set(lambda chromosome: tour_cost(matrix, chromosome))
    genome.initializator.set(G1DListTSPInitializatorRandom)
    genome.crossover.set(G1DListCrossoverOX)
    genome.mutator.set(G1DListMutatorSwap)

    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(generations)
    ga.setPopulationSize(population_size)
    ga.setCrossoverRate(1.0)
    ga.setMutationRate(0.02)

    start = time.time()
    ga.evolve(freq_stats=25)
    best = ga.bestIndividual()
    print(f"{problem.name} ({problem.type}, {problem.dimension} slabs): best tour cost {best.getRawScore()} "
          f"in {time.time() - start:.1f}s")
    return best


if __name__ == "__main__":
    for dataset in DATASETS:
        for cost in COSTS:
            run(convert(dataset, cost))
