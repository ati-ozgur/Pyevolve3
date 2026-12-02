"""
Steel order sequencing: evolve orders instead of slabs

In the bundled steel datasets (`pyevolve/planning/data/steel/*.csv`) every order has 10 pieces, identified by the `piece_id` prefix (`"12_118"` is a piece of order `12`).
Its pieces are identical, so they cost nothing to cast one after another and stay together in a good sequence anyway.

Instead of a permutation of 800/2000 slabs, the GA evolves a permutation of the 80/200 **orders** (`pyevolve.planning.steel.SlabOrders` groups the slabs, `make_order_sequence_cost` scores an order permutation):

- each order keeps its pieces in file order; the cost inside an order is a constant computed once
- the evaluator adds the transition cost from the last piece of an order to the first piece of the next one, which is exact even when the pieces of an order differ
- the sequence is an open path, as in the previous example, and the best order sequence is expanded back to slabs

The search space shrinks from 800! (2000!) to 80! (200!) and every evaluation is 10x cheaper, so with the same GA settings the result is far better than sequencing slabs directly.
"""  # noqa: E501

import random
import time

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations.CrossoverG1DListTspPermutations import G1DListCrossoverOX
from pyevolve.perturbations.MutatorG1DListPermutations import G1DListMutatorInsertion
from pyevolve.planning.steel import TRANSITION_COSTS, load_steel_orders, make_order_sequence_cost, sequence_cost
from pyevolve.representations import G1DList

DATASETS = [
    "slab_data_csp_final_number_of_orders_80_piece_count_per_order_10",
    "slab_data_csp_final_number_of_orders_200_piece_count_per_order_10",
]
COSTS = ["simple", "widening", "combined_penalty"]
GENERATIONS = 100  # same GA settings as the slab examples; runs take < 1 s, so try 1000+
POPULATION_SIZE = 80
RANDOM_SEED = 1024


def run(slab_orders, cost):
    random.seed(RANDOM_SEED)
    genome = G1DList.G1DList(len(slab_orders))
    genome.evaluator.set(make_order_sequence_cost(slab_orders, cost))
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
        slab_orders = load_steel_orders(dataset)
        slabs = slab_orders.slabs
        for cost_name in COSTS:
            cost = TRANSITION_COSTS[cost_name]
            best, duration = run(slab_orders, cost)
            slab_sequence = slab_orders.expand(best.getInternalList())
            print(f"{dataset} ({len(slab_orders)} orders, {len(slabs)} slabs), cost {cost_name}: "
                  f"best sequence cost {best.getRawScore()} in {duration:.1f}s")
            # the order-level score is the exact slab-level cost of the expanded sequence
            assert sequence_cost(slabs, cost, slab_sequence) == best.getRawScore()
            first_orders = best.getInternalList()[:12]
            print("  first orders:", [slab_orders.order_ids[o] for o in first_orders])
            print("  widths:", [round(slab_orders.heads[o]["width"]) for o in first_orders])
