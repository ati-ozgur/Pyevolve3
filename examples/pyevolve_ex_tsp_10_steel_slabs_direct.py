"""
Steel slab sequencing without a TSP file

Same datasets as the previous example (`pyevolve/planning/data/steel/*.csv`), but no `.tsp` file and no
distance matrix: the GA evolves a permutation of the slabs and the evaluator computes the transition cost
directly from the slab rows (`pyevolve.planning.steel.read_slabs`).

- the sequence is an **open path** (no cost from the last slab back to the first), as on a caster
- memory is O(n) instead of O(n²), and any `cost(from_slab, to_slab)` function can be plugged in
- only matrix-free crossovers can be used (OX, PMX, Edge, Cycle, POS, ...); the distance-aware ones
  (Greedy, IGX, SCX) need `distance_matrix_list` on the genome

Both bundled transition costs are run: `simple` (symmetric) and `widening` (moving to a wider slab costs 3x).
"""

import random
import time

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations.CrossoverG1DListTspPermutations import G1DListCrossoverOX
from pyevolve.perturbations.MutatorG1DListPermutations import G1DListMutatorInsertion
from pyevolve.planning.datasets import DATA_ROOT
from pyevolve.planning.steel import TRANSITION_COSTS, read_slabs
from pyevolve.representations import G1DList

DATASETS = [
    "slab_data_csp_final_number_of_orders_80_piece_count_per_order_10",
    "slab_data_csp_final_number_of_orders_200_piece_count_per_order_10",
]
COSTS = ["simple", "widening"]


def load_slabs(dataset):
    with DATA_ROOT.joinpath("steel", f"{dataset}.csv").open(newline="") as csv_file:
        return read_slabs(csv_file)


def make_sequence_cost(slabs, cost):
    """Return an evaluator: the summed transition cost along the slab order (an open path)."""

    def sequence_cost(chromosome):
        order = chromosome.getInternalList()
        return sum(cost(slabs[a], slabs[b]) for a, b in zip(order, order[1:]))

    return sequence_cost


def run(slabs, cost, generations=100, population_size=80, random_seed=1024):
    random.seed(random_seed)
    genome = G1DList.G1DList(len(slabs))
    genome.evaluator.set(make_sequence_cost(slabs, cost))
    genome.initializator.set(G1DListTSPInitializatorRandom)
    genome.crossover.set(G1DListCrossoverOX)
    genome.mutator.set(G1DListMutatorInsertion)

    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(generations)
    ga.setPopulationSize(population_size)
    ga.setCrossoverRate(1.0)
    ga.setMutationRate(0.02)

    start = time.time()
    ga.evolve(freq_stats=25)
    best = ga.bestIndividual()
    return best, time.time() - start


if __name__ == "__main__":
    for dataset in DATASETS:
        slabs = load_slabs(dataset)
        for cost_name in COSTS:
            best, duration = run(slabs, TRANSITION_COSTS[cost_name])
            print(f"{dataset} ({len(slabs)} slabs), cost {cost_name}: best sequence cost {best.getRawScore()} "
                  f"in {duration:.1f}s")
            print("  first slabs:", [slabs[i]["piece_id"] for i in best.getInternalList()[:12]])
