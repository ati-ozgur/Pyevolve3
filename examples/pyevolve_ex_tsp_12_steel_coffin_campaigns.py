"""
Steel order sequencing with rolling campaigns and the coffin shape

Builds on the order-level example (`pyevolve_ex_tsp_11_steel_orders.py`): the GA evolves a permutation of orders, but the evaluator (`pyevolve.planning.steel.OrderCampaignModel`) walks the sequence with **state**, which a TSP edge cost cannot express:

- **campaigns**: the sequence is cut greedily into rolling campaigns (rounds between roll changes); a new campaign starts when the next order would push the campaign above `max_weight`, and every campaign costs `roll_change_cost`; there is no transition penalty across a roll change
- **coffin shape**: within a campaign the widths may rise during the warm-up, which is at most the first `warmup_length` **slabs** (default 5; `None` = unlimited) and ends early at the first narrowing step; after it the campaign is in its body and must only get narrower; each widening in the body costs `coffin_violation_penalty` on top of its width penalty
- **transition penalties** inside a campaign come from the Kosiba, Wright & Cobbs (1992) tables in `pyevolve.planning.steel`: width (looked up in both directions, the coffin rule takes care of widening), thickness and hardness

The rules are a `CampaignRules` object.
The campaign GA starts from `make_sorted_initializator`: a `SORTED_SHARE` of the individuals are sorted by carbon content (carbon contents in a random order) and descending width inside one carbon content, a coffin-friendly start; the rest are random.
For comparison, the same GA is also run on the plain order-level objective (combined penalty, no campaigns, no coffin rule) and its best sequence is scored by the campaign rules: it ignores the coffin and pays for it.
The pieces of an order are identical in the bundled data, so an order is represented by its first piece and its total weight; the model checks this.
"""  # noqa: E501

import random
import time

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations.CrossoverG1DListTspPermutations import G1DListCrossoverOX
from pyevolve.perturbations.MutatorG1DListPermutations import G1DListMutatorInsertion
from pyevolve.planning.steel import (
    COFFIN_VIOLATION_PENALTY,
    ROLL_CHANGE_COST,
    CampaignRules,
    OrderCampaignModel,
    combined_penalty_transition_cost,
    load_steel_orders,
    make_order_sequence_cost,
    make_sorted_initializator,
)
from pyevolve.representations import G1DList

DATASETS = [
    "slab_data_csp_final_number_of_orders_80_piece_count_per_order_10",
    "slab_data_csp_final_number_of_orders_200_piece_count_per_order_10",
]
RULES = CampaignRules(max_weight=2000, roll_change_cost=ROLL_CHANGE_COST,
                      coffin_violation_penalty=COFFIN_VIOLATION_PENALTY, warmup_length=5)
GENERATIONS = 1000
SORTED_SHARE = 0.2  # share of sorted individuals in the initial population (0 = all random)
POPULATION_SIZE = 80
RANDOM_SEED = 1024


def evolve(order_count, evaluator, initializator=G1DListTSPInitializatorRandom):
    random.seed(RANDOM_SEED)
    genome = G1DList.G1DList(order_count)
    genome.evaluator.set(evaluator)
    genome.initializator.set(initializator)
    genome.crossover.set(G1DListCrossoverOX)
    genome.mutator.set(G1DListMutatorInsertion)

    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(GENERATIONS)
    ga.setPopulationSize(POPULATION_SIZE)
    ga.setCrossoverRate(1.0)
    ga.setMutationRate(0.02)

    start = time.time()
    ga.evolve(freq_stats=100)
    return ga.bestIndividual().getInternalList(), time.time() - start


def report(label, model, sequence, duration):
    result = model.details(sequence)
    print(f"  {label}: campaign cost {result.total}, {len(result.campaigns)} campaigns, "
          f"{result.violations} coffin violations ({duration:.1f}s)")
    for number, campaign in enumerate(result.campaigns[:3], start=1):
        print(f"    campaign {number} widths:", [round(model.slab_orders.heads[o]["width"]) for o in campaign])


if __name__ == "__main__":
    for dataset in DATASETS:
        slab_orders = load_steel_orders(dataset)
        model = OrderCampaignModel(slab_orders, RULES)
        print(f"{dataset}: {len(slab_orders)} orders, total weight {sum(slab_orders.weights):.0f}")
        sorted_start = make_sorted_initializator(slab_orders, sorted_share=SORTED_SHARE)
        sequence, duration = evolve(len(slab_orders), model.evaluator, sorted_start)
        report("campaign + coffin objective, sorted start", model, sequence, duration)
        sequence, duration = evolve(len(slab_orders), model.evaluator)
        report("campaign + coffin objective, random start", model, sequence, duration)
        plain = make_order_sequence_cost(slab_orders, combined_penalty_transition_cost)
        sequence, duration = evolve(len(slab_orders), plain)
        report("plain order objective,       random start", model, sequence, duration)
