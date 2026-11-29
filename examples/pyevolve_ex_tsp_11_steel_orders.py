"""
Steel order sequencing: evolve orders instead of slabs

In the bundled steel datasets (`pyevolve/planning/data/steel/*.csv`) every order has 10 pieces, identified by the
`piece_id` prefix (`"12_118"` is a piece of order `12`).
Its pieces are identical, so they cost nothing to cast one after another and stay together in a good sequence anyway.

Instead of a permutation of 800/2000 slabs, the GA evolves a permutation of the 80/200 **orders**:

- each order keeps its pieces in file order; the cost inside an order is a constant computed once
- the evaluator adds the transition cost from the last piece of an order to the first piece of the next one,
  which is exact even when the pieces of an order differ
- the sequence is an open path, as in the previous example, and the best order sequence is expanded back to slabs

The search space shrinks from 800! (2000!) to 80! (200!) and every evaluation is 10x cheaper, so with the same
GA settings the result is far better than sequencing slabs directly.
"""

import random
import time
from collections import defaultdict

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
COSTS = ["simple", "widening", "combined_penalty"]
GENERATIONS = 100  # same GA settings as the slab examples; runs take < 1 s, so try 1000+
POPULATION_SIZE = 80
RANDOM_SEED = 1024


def load_slabs(dataset):
    with DATA_ROOT.joinpath("steel", f"{dataset}.csv").open(newline="") as csv_file:
        return read_slabs(csv_file)


def group_into_orders(slabs):
    """Return a list of orders, each a list of slab indexes (orders and pieces in file order)."""
    orders = defaultdict(list)
    for index, slab in enumerate(slabs):
        orders[slab["piece_id"].split("_")[0]].append(index)
    return list(orders.values())


def path_cost(slabs, cost, slab_order):
    """Summed transition cost along a slab sequence (an open path)."""
    return sum(cost(slabs[a], slabs[b]) for a, b in zip(slab_order, slab_order[1:]))


def make_order_sequence_cost(slabs, orders, cost):
    """Return an evaluator for a permutation of order indexes.

    The transition between two orders (last piece -> first piece) is precomputed once: with 80/200 orders the
    matrix is tiny, unlike the slab matrix.
    """
    internal = sum(path_cost(slabs, cost, pieces) for pieces in orders)
    between = [[cost(slabs[a[-1]], slabs[b[0]]) for b in orders] for a in orders]

    def order_sequence_cost(chromosome):
        sequence = chromosome.getInternalList()
        return internal + sum(between[a][b] for a, b in zip(sequence, sequence[1:]))

    return order_sequence_cost


def expand(orders, order_sequence):
    """Turn a sequence of order indexes into the sequence of slab indexes."""
    return [slab for order in order_sequence for slab in orders[order]]


def run(slabs, orders, cost):
    random.seed(RANDOM_SEED)
    genome = G1DList.G1DList(len(orders))
    genome.evaluator.set(make_order_sequence_cost(slabs, orders, cost))
    genome.initializator.set(G1DListTSPInitializatorRandom)
    genome.crossover.set(G1DListCrossoverOX)
    genome.mutator.set(G1DListMutatorInsertion)

    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(GENERATIONS)
    ga.setPopulationSize(POPULATION_SIZE)
    ga.setCrossoverRate(1.0)
    ga.setMutationRate(0.02)

    start = time.time()
    ga.evolve(freq_stats=25)
    return ga.bestIndividual(), time.time() - start


if __name__ == "__main__":
    for dataset in DATASETS:
        slabs = load_slabs(dataset)
        orders = group_into_orders(slabs)
        for cost_name in COSTS:
            cost = TRANSITION_COSTS[cost_name]
            best, duration = run(slabs, orders, cost)
            slab_sequence = expand(orders, best.getInternalList())
            print(f"{dataset} ({len(orders)} orders, {len(slabs)} slabs), cost {cost_name}: "
                  f"best sequence cost {best.getRawScore()} in {duration:.1f}s")
            # the order-level score is the exact slab-level cost of the expanded sequence
            assert path_cost(slabs, cost, slab_sequence) == best.getRawScore()
            first_orders = best.getInternalList()[:12]
            print("  first orders:", [slabs[orders[o][0]]["piece_id"].split("_")[0] for o in first_orders])
            print("  widths:", [round(slabs[orders[o][0]]["width"]) for o in first_orders])
