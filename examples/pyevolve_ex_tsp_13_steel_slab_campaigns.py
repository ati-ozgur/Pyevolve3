"""
Steel slab sequencing with rolling campaigns, the coffin shape and a warm-up counted in slabs

Same rules as `pyevolve_ex_tsp_12_steel_coffin_campaigns.py`, but the genome is a permutation of **slabs**, so an
order may be split: a few of its slabs can roll in a campaign's warm-up and the rest later, or an order can be
spread over two campaigns.
The evaluator is `pyevolve.planning.steel.SlabCampaignModel`:

- **campaigns**: a new campaign starts when the next slab would push the campaign above `max_weight`;
  every campaign costs `roll_change_cost` and there is no transition penalty across a roll change
- **coffin shape**: the first `warmup_length` slabs of a campaign may widen (the warm-up ends early at the first
  narrowing step); after that every widening costs `coffin_violation_penalty` on top of its width penalty
- **transition penalties** come from the Kosiba, Wright & Cobbs (1992) tables in `pyevolve.planning.steel`
  (width, thickness, hardness)
- **split penalty**: every extra run of an order that already appeared costs `split_penalty`, so the GA keeps
  only the splits that pay off

Operators that keep orders mostly together, so the GA does not have to rediscover them:

- `make_sorted_initializator(unit="slab")`: whole orders as blocks; a `SORTED_SHARE` of the individuals sorted by
  carbon group (groups in a random order) and descending width, the rest in a random order
- `make_order_crossover`: OX on the parents' order sequences; children keep every order as one block, so splits
  come only from mutation; with `CROSSOVER_RATE` 0.5 half of the children keep their parent's useful splits
- `make_block_move_mutator`: moves a run of slabs of one order to another position
- the insertion mutator moves a single slab, which is how orders get split

The pieces of an order are identical in the bundled data, so the penalties are order-to-order matrices indexed
through each slab's order; the model checks this.
"""

import random
import time

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.MutatorG1DListPermutations import G1DListMutatorInsertion
from pyevolve.planning.steel import (
    CampaignRules,
    SlabCampaignModel,
    load_steel_orders,
    make_block_move_mutator,
    make_order_crossover,
    make_sorted_initializator,
)
from pyevolve.representations import G1DList

DATASETS = [
    "slab_data_csp_final_number_of_orders_80_piece_count_per_order_10",
    "slab_data_csp_final_number_of_orders_200_piece_count_per_order_10",
]
RULES = CampaignRules(max_weight=2000, roll_change_cost=200, coffin_violation_penalty=1000, warmup_length=5,
                      split_penalty=50)  # 800 slabs: splits 8 / 5 / 1 / 0 for split_penalty 0 / 50 / 200 / 1000
GENERATIONS = 2000
POPULATION_SIZE = 80
CROSSOVER_RATE = 0.5  # 800 / 2000 slabs: 6017 / 12140 at 0.5, 6150 / 13686 at 1.0 (plain OX at 1.0: 6164 / 12354)
MUTATION_RATE = 0.5  # higher rates work better here (0.1 -> 0.6: 17 -> 10 violations on 800 slabs)
SORTED_SHARE = 0.2  # share of sorted individuals in the initial population (0 = all random order blocks)
RANDOM_SEED = 1024


def evolve(model):
    slab_orders = model.slab_orders
    random.seed(RANDOM_SEED)
    genome = G1DList.G1DList(len(slab_orders.slabs))
    genome.evaluator.set(model.evaluator)
    genome.initializator.set(make_sorted_initializator(slab_orders, sorted_share=SORTED_SHARE, unit="slab"))
    genome.crossover.set(make_order_crossover(slab_orders))
    genome.mutator.set(make_block_move_mutator(slab_orders))
    genome.mutator.add(G1DListMutatorInsertion)  # both mutators run, each with probability MUTATION_RATE

    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(GENERATIONS)
    ga.setPopulationSize(POPULATION_SIZE)
    ga.setCrossoverRate(CROSSOVER_RATE)
    ga.setMutationRate(MUTATION_RATE)

    start = time.time()
    ga.evolve(freq_stats=100)
    return ga.bestIndividual().getInternalList(), time.time() - start


def report(model, sequence, duration):
    slab_orders = model.slab_orders
    result = model.details(sequence)
    print(f"  campaign cost {result.total}, {len(result.campaigns)} campaigns, {result.violations} coffin "
          f"violations, {result.splits} extra order splits ({duration:.1f}s)")
    for number, campaign in enumerate(result.campaigns[:3], start=1):
        profile = [f"{round(slab_orders.slabs[run[0]]['width'])}x{len(run)}" for run in slab_orders.runs(campaign)]
        print(f"    campaign {number} widths (width x slabs):", profile)


if __name__ == "__main__":
    for dataset in DATASETS:
        slab_orders = load_steel_orders(dataset)
        model = SlabCampaignModel(slab_orders, RULES)
        print(f"{dataset}: {len(slab_orders.slabs)} slabs in {len(slab_orders)} orders")
        sequence, duration = evolve(model)
        report(model, sequence, duration)
