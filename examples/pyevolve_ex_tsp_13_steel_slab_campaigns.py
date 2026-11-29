"""
Steel slab sequencing with rolling campaigns, the coffin shape and a warm-up counted in slabs

Same rules as `pyevolve_ex_tsp_12_steel_coffin_campaigns.py`, but the genome is a permutation of **slabs**, so an
order may be split: a few of its slabs can roll in a campaign's warm-up and the rest later, or an order can be
spread over two campaigns.

- **campaigns**: a new campaign starts when the next slab would push the campaign above `CAMPAIGN_MAX_WEIGHT`;
  every campaign costs `ROLL_CHANGE_COST` and there is no transition penalty across a roll change
- **coffin shape**: the first `WARMUP_LENGTH` slabs of a campaign may widen (the warm-up ends early at the first
  narrowing step); after that every widening costs `COFFIN_VIOLATION_PENALTY` on top of its width penalty
- **transition penalties** come from the Kosiba, Wright & Cobbs (1992) tables in `pyevolve.planning.steel`
  (width, thickness, hardness)

Operators that keep orders mostly together, so the GA does not have to rediscover them:

- the initializer lays out whole orders in a random order
- a block-move mutator moves a run of slabs of one order to another position
- the insertion mutator moves a single slab, which is how orders get split

The pieces of an order are identical in the bundled data, so the penalties are order-to-order matrices indexed
through each slab's order; the example checks this.
"""

import random
import time
from collections import defaultdict
from itertools import groupby

from pyevolve import Consts, GSimpleGA, Util
from pyevolve.perturbations.CrossoverG1DListTspPermutations import G1DListCrossoverOX
from pyevolve.perturbations.MutatorG1DListPermutations import G1DListMutatorInsertion
from pyevolve.planning.datasets import DATA_ROOT
from pyevolve.planning.steel import (
    MM_PER_INCH,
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
CAMPAIGN_MAX_WEIGHT = 2000  # same unit as the CSV "weight" column; a slab weighs about 30
ROLL_CHANGE_COST = 200
COFFIN_VIOLATION_PENALTY = 1000
WARMUP_LENGTH = 5  # slabs at the start of a campaign that may widen; None = unlimited
GENERATIONS = 2000
POPULATION_SIZE = 80
MUTATION_RATE = 0.5  # higher rates work better here (0.1 -> 0.6: 17 -> 10 violations on 800 slabs)
RANDOM_SEED = 1024
ORDER_ATTRIBUTES = ("width", "thickness_end", "carbon_content", "carbon_group", "mold_group")


def load_slabs_and_orders(dataset):
    """Return ``(slabs, orders, order_of_slab)``; ``orders`` holds the slab indexes of each order."""
    with DATA_ROOT.joinpath("steel", f"{dataset}.csv").open(newline="") as csv_file:
        slabs = read_slabs(csv_file)
    by_order = defaultdict(list)
    for index, slab in enumerate(slabs):
        by_order[slab["piece_id"].split("_")[0]].append(index)
    orders = list(by_order.values())
    order_of_slab = [0] * len(slabs)
    for order_index, pieces in enumerate(orders):
        first = tuple(slabs[pieces[0]][k] for k in ORDER_ATTRIBUTES)
        for slab in pieces:
            if tuple(slabs[slab][k] for k in ORDER_ATTRIBUTES) != first:
                raise ValueError(f"the pieces of order {slabs[slab]['piece_id']} differ")
            order_of_slab[slab] = order_index
    return slabs, orders, order_of_slab


class SlabCampaignModel:
    """Order-to-order penalties plus the stateful campaign/coffin walk over a slab sequence."""

    def __init__(self, slabs, orders, order_of_slab, warmup_length=WARMUP_LENGTH):
        if warmup_length is not None and warmup_length < 1:
            raise ValueError(f"warmup_length must be at least 1 or None, got {warmup_length}")
        self.slabs = slabs
        self.order_of_slab = order_of_slab
        self.slab_weight = [slab["weight"] for slab in slabs]
        self.warmup_length = warmup_length if warmup_length is not None else len(slabs) + 1
        heads = [slabs[pieces[0]] for pieces in orders]
        self.width_delta = [[b["width"] - a["width"] for b in heads] for a in heads]
        self.transition = [
            [width_jump_penalty(abs(b["width"] - a["width"]) / MM_PER_INCH)
             + thickness_penalty_transition_cost(a, b) + hardness_penalty_transition_cost(a, b) for b in heads]
            for a in heads
        ]

    def walk(self, sequence, details=False):
        """Return the total cost, or with ``details`` ``(total, campaigns as slab lists, coffin violations)``."""
        order_of, weight = self.order_of_slab, self.slab_weight
        total = ROLL_CHANGE_COST
        campaigns = [[sequence[0]]] if details else None
        load = weight[sequence[0]]
        position = 1  # 0-based position in the campaign of the slab being added
        in_body = False
        violations = 0
        previous = order_of[sequence[0]]
        for slab in sequence[1:]:
            current = order_of[slab]
            if load + weight[slab] > CAMPAIGN_MAX_WEIGHT:
                total += ROLL_CHANGE_COST
                load, position, in_body = weight[slab], 1, False
                if details:
                    campaigns.append([slab])
                previous = current
                continue
            load += weight[slab]
            if details:
                campaigns[-1].append(slab)
            if current != previous:  # same order -> same width, thickness and carbon: no penalty
                if position >= self.warmup_length:
                    in_body = True
                total += self.transition[previous][current]
                delta = self.width_delta[previous][current]
                if delta < 0:
                    in_body = True
                elif delta > 0 and in_body:
                    total += COFFIN_VIOLATION_PENALTY
                    violations += 1
            position += 1
            previous = current
        return (total, campaigns, violations) if details else total

    def evaluator(self, chromosome):
        return self.walk(chromosome.getInternalList())


def make_order_block_initializator(orders):
    """Initializer: the orders in a random order, each as one block of its slabs."""

    def initializator(genome, **args):
        shuffled = random.sample(orders, len(orders))
        genome.setInternalList([slab for pieces in shuffled for slab in pieces])

    return initializator


def make_block_move_mutator(order_of_slab):
    """Mutator: move the run of same-order slabs around a random position to another random position."""

    def block_move(genome, **args):
        if not Util.randomFlipCoin(args["pmut"]):
            return 0
        sequence = genome.genomeList
        start = end = random.randrange(len(sequence))
        order = order_of_slab[sequence[start]]
        while start > 0 and order_of_slab[sequence[start - 1]] == order:
            start -= 1
        while end + 1 < len(sequence) and order_of_slab[sequence[end + 1]] == order:
            end += 1
        block = sequence[start:end + 1]
        del sequence[start:end + 1]
        target = random.randint(0, len(sequence))
        sequence[target:target] = block
        return 1

    return block_move


def evolve(model, orders):
    random.seed(RANDOM_SEED)
    genome = G1DList.G1DList(len(model.slabs))
    genome.evaluator.set(model.evaluator)
    genome.initializator.set(make_order_block_initializator(orders))
    genome.crossover.set(G1DListCrossoverOX)
    genome.mutator.set(make_block_move_mutator(model.order_of_slab))
    genome.mutator.add(G1DListMutatorInsertion)  # both mutators run, each with probability MUTATION_RATE

    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(GENERATIONS)
    ga.setPopulationSize(POPULATION_SIZE)
    ga.setCrossoverRate(1.0)
    ga.setMutationRate(MUTATION_RATE)

    start = time.time()
    ga.evolve(freq_stats=100)
    return ga.bestIndividual().getInternalList(), time.time() - start


def report(model, orders, sequence, duration):
    total, campaigns, violations = model.walk(sequence, details=True)
    runs = [order for order, _ in groupby(model.order_of_slab[slab] for slab in sequence)]
    split_orders = len(runs) - len(set(runs))
    print(f"  campaign cost {total}, {len(campaigns)} campaigns, {violations} coffin violations, "
          f"{split_orders} extra order splits ({duration:.1f}s)")
    for number, campaign in enumerate(campaigns[:3], start=1):
        profile = [f"{round(model.slabs[run[0]]['width'])}x{len(run)}" for run in _runs(model, campaign)]
        print(f"    campaign {number} widths (width x slabs):", profile)


def _runs(model, campaign):
    """Split a campaign's slab list into runs of slabs of one order."""
    return [list(group) for _, group in groupby(campaign, key=lambda slab: model.order_of_slab[slab])]


if __name__ == "__main__":
    for dataset in DATASETS:
        slabs, orders, order_of_slab = load_slabs_and_orders(dataset)
        model = SlabCampaignModel(slabs, orders, order_of_slab)
        print(f"{dataset}: {len(slabs)} slabs in {len(orders)} orders")
        sequence, duration = evolve(model, orders)
        report(model, orders, sequence, duration)
