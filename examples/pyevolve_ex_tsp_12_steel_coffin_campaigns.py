"""
Steel order sequencing with rolling campaigns and the coffin shape

Builds on the order-level example (`pyevolve_ex_tsp_11_steel_orders.py`): the GA evolves a permutation of orders,
but the evaluator now walks the sequence with **state**, which a TSP edge cost cannot express:

- **campaigns**: the sequence is cut greedily into rolling campaigns (rounds between roll changes); a new campaign
  starts when the next order would push the campaign above `CAMPAIGN_MAX_WEIGHT`, and every campaign costs
  `ROLL_CHANGE_COST`; there is no transition penalty across a roll change
- **coffin shape**: within a campaign the widths may rise during the warm-up, which is at most the first
  `warmup_length` **slabs** (default `WARMUP_LENGTH = 5`; `None` = unlimited) and ends early at the first
  narrowing step; after it the campaign is in its body and must only get narrower; each widening in the body costs
  `COFFIN_VIOLATION_PENALTY` on top of its width penalty
- **transition penalties** inside a campaign come from the Kosiba, Wright & Cobbs (1992) tables in
  `pyevolve.planning.steel`: width (looked up in both directions, the coffin rule takes care of widening),
  thickness and hardness

For comparison, the same GA is also run on the plain order-level objective (combined penalty, no campaigns, no
coffin rule) and its best sequence is scored by the campaign rules: it ignores the coffin and pays for it.
The pieces of an order are identical in the bundled data, so an order is represented by its first piece and its
total weight; the example checks this.
"""

import random
import time
from collections import defaultdict

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations.CrossoverG1DListTspPermutations import G1DListCrossoverOX
from pyevolve.perturbations.MutatorG1DListPermutations import G1DListMutatorInsertion
from pyevolve.planning.datasets import DATA_ROOT
from pyevolve.planning.steel import (
    MM_PER_INCH,
    combined_penalty_transition_cost,
    hardness_penalty_transition_cost,
    read_slabs,
    thickness_penalty_transition_cost,
    width_jump_penalty,
)
from pyevolve.representations import G1DList

DATASETS = [
    "slab_data_csp_final_number_of_orders_80_piece_count_per_order_10",
    "slab_data_csp_final_number_of_orders_200_piece_count_per_order_10",
]
CAMPAIGN_MAX_WEIGHT = 2000  # same unit as the CSV "weight" column; an order weighs about 300
ROLL_CHANGE_COST = 200
COFFIN_VIOLATION_PENALTY = 1000
WARMUP_LENGTH = 5  # slabs at the start of a campaign that may widen; None = unlimited
GENERATIONS = 1000  # violations keep dropping with longer runs (0 at 3000 on the 80-order data)
POPULATION_SIZE = 80
RANDOM_SEED = 1024
ORDER_ATTRIBUTES = ("width", "thickness_end", "carbon_content", "carbon_group", "mold_group")


def load_orders(dataset):
    """Return one representative slab per order (``piece_id`` prefix) with the order's total ``weight``."""
    with DATA_ROOT.joinpath("steel", f"{dataset}.csv").open(newline="") as csv_file:
        slabs = read_slabs(csv_file)
    pieces = defaultdict(list)
    for slab in slabs:
        pieces[slab["piece_id"].split("_")[0]].append(slab)
    orders = []
    for order_id, order_pieces in pieces.items():
        first = order_pieces[0]
        if any(tuple(p[k] for k in ORDER_ATTRIBUTES) != tuple(first[k] for k in ORDER_ATTRIBUTES)
               for p in order_pieces):
            raise ValueError(f"the pieces of order {order_id} differ; sequence slabs instead of orders")
        orders.append({**first, "order_id": order_id, "weight": sum(p["weight"] for p in order_pieces),
                       "pieces": len(order_pieces)})
    return orders


class CampaignModel:
    """Precomputed order-to-order penalties plus the stateful campaign/coffin walk."""

    def __init__(self, orders, warmup_length=WARMUP_LENGTH):
        if warmup_length is not None and warmup_length < 1:
            raise ValueError(f"warmup_length must be at least 1 or None, got {warmup_length}")
        self.warmup_length = warmup_length
        self.orders = orders
        self.weights = [order["weight"] for order in orders]
        self.pieces = [order["pieces"] for order in orders]
        self.width_delta = [[b["width"] - a["width"] for b in orders] for a in orders]
        self.width_penalty = [[width_jump_penalty(abs(delta) / MM_PER_INCH) for delta in row]
                              for row in self.width_delta]
        self.other_penalty = [[thickness_penalty_transition_cost(a, b) + hardness_penalty_transition_cost(a, b)
                               for b in orders] for a in orders]

    def walk(self, sequence):
        """Return ``(total cost, campaigns as lists of order indexes, number of coffin violations)``."""
        total = ROLL_CHANGE_COST
        campaigns = [[sequence[0]]]
        load = self.weights[sequence[0]]
        slabs = self.pieces[sequence[0]]  # slabs rolled so far in the current campaign
        in_body = False
        violations = 0
        for previous, current in zip(sequence, sequence[1:]):
            if load + self.weights[current] > CAMPAIGN_MAX_WEIGHT:
                total += ROLL_CHANGE_COST
                campaigns.append([current])
                load = self.weights[current]
                slabs = self.pieces[current]
                in_body = False
                continue
            load += self.weights[current]
            campaigns[-1].append(current)
            # The pieces of an order share one width, so the width only changes at order boundaries: the first
            # slab of the current order is slab number `slabs` (0-based) of the campaign.
            if self.warmup_length is not None and slabs >= self.warmup_length:
                in_body = True  # the current order starts after the warm-up slabs
            slabs += self.pieces[current]
            total += self.width_penalty[previous][current] + self.other_penalty[previous][current]
            delta = self.width_delta[previous][current]
            if delta < 0:
                in_body = True
            elif delta > 0 and in_body:
                total += COFFIN_VIOLATION_PENALTY
                violations += 1
        return total, campaigns, violations

    def evaluator(self, chromosome):
        return self.walk(chromosome.getInternalList())[0]


def make_plain_evaluator(orders):
    """The order-level objective of the previous example: combined penalty along an open path."""
    between = [[combined_penalty_transition_cost(a, b) for b in orders] for a in orders]

    def plain_cost(chromosome):
        sequence = chromosome.getInternalList()
        return sum(between[a][b] for a, b in zip(sequence, sequence[1:]))

    return plain_cost


def evolve(order_count, evaluator):
    random.seed(RANDOM_SEED)
    genome = G1DList.G1DList(order_count)
    genome.evaluator.set(evaluator)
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
    ga.evolve(freq_stats=100)
    return ga.bestIndividual().getInternalList(), time.time() - start


def report(label, model, sequence, duration):
    total, campaigns, violations = model.walk(sequence)
    print(f"  {label}: campaign cost {total}, {len(campaigns)} campaigns, {violations} coffin violations "
          f"({duration:.1f}s)")
    for number, campaign in enumerate(campaigns[:3], start=1):
        print(f"    campaign {number} widths:", [round(model.orders[o]["width"]) for o in campaign])


if __name__ == "__main__":
    for dataset in DATASETS:
        orders = load_orders(dataset)
        model = CampaignModel(orders)
        print(f"{dataset}: {len(orders)} orders, total weight {sum(model.weights):.0f}")
        sequence, duration = evolve(len(orders), model.evaluator)
        report("campaign + coffin objective", model, sequence, duration)
        sequence, duration = evolve(len(orders), make_plain_evaluator(orders))
        report("plain order objective      ", model, sequence, duration)
