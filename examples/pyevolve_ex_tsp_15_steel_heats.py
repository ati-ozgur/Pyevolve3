"""
Steel slab sequencing with heats: one carbon content per heat, heat size 200 t

Builds on `pyevolve_ex_tsp_13_steel_slab_campaigns.py` (slab permutation, rolling campaigns, coffin shape, 5-slab warm-up, split penalty) and adds the steel plant's heats: the liquid steel of one melt (`heat_size`, typically 200 t) is cast into consecutive slabs of **one** carbon content.
The evaluator (`SlabCampaignModel`) reads the heats off the slab sequence (`split_into_heats`): a heat takes slabs of the same carbon content until the next slab would exceed `heat_size`; a carbon change or a roll change starts a new heat.
A heat never mixes carbon contents, but every early cut leaves it underfilled: `heat_waste_penalty` is paid per unused tonne, and every carbon change inside a campaign costs one full heat of waste (`heat_size x heat_waste_penalty`, `CampaignRules.carbon_change_penalty`).

Five GA configurations are compared on both datasets (same seed and settings otherwise):

- **order crossover, no heat penalty**: heats are only reported, to show the waste when they are ignored
- **order crossover + heat penalty**: `make_order_crossover` (OX on order sequences) with the heat waste scored
- **heat crossover + heat penalty**: `make_heat_crossover` copies a run of complete heats from one parent and fills in the other parent's slabs, inserting the heats where the carbon content matches
- **... + heat mutator**: `make_heat_mutator` is added to the block-move and insertion mutators; it tops up an underfilled heat with same-carbon slabs, or moves a heat behind another heat of the same carbon content so the two can merge; it gets the evaluator's `CampaignRules`, so it is campaign-aware: it cuts heats at roll changes like the evaluator and prefers moves inside a campaign, which keep the roll changes where they are

The initial population is grouped by exact carbon content (`group=carbon_content_of`), so sorted individuals already form full heats.
The runs are independent, so they run in parallel processes (`run_parallel`, `WORKERS`; `1` = one after another); every run seeds its own random numbers, so the results do not depend on the number of workers.
"""  # noqa: E501

import random
import time

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.MutatorG1DListPermutations import G1DListMutatorInsertion
from pyevolve.planning.parallel import run_parallel
from pyevolve.planning.steel import (
    COFFIN_VIOLATION_PENALTY,
    HEAT_WASTE_PENALTY,
    ROLL_CHANGE_COST,
    CampaignRules,
    SlabCampaignModel,
    carbon_content_of,
    load_steel_orders,
    make_block_move_mutator,
    make_heat_crossover,
    make_heat_mutator,
    make_order_crossover,
    make_sorted_initializator,
)
from pyevolve.representations import G1DList

DATASETS = [
    "slab_data_csp_final_number_of_orders_80_piece_count_per_order_10",
    "slab_data_csp_final_number_of_orders_200_piece_count_per_order_10",
]
HEAT_SIZE = 200  # tonnes per heat
BASE_RULES = {"max_weight": 2000, "roll_change_cost": ROLL_CHANGE_COST,
              "coffin_violation_penalty": COFFIN_VIOLATION_PENALTY, "warmup_length": 5,
              "heat_size": HEAT_SIZE}
CONFIGURATIONS = {  # name -> (crossover, heat waste penalty, heat mutator)
    "order crossover, no heat penalty": ("order", 0, False),
    "order crossover + heat penalty": ("order", HEAT_WASTE_PENALTY, False),
    "heat crossover + heat penalty": ("heat", HEAT_WASTE_PENALTY, False),
    "order crossover + heat mutator": ("order", HEAT_WASTE_PENALTY, True),
    "heat crossover + heat mutator": ("heat", HEAT_WASTE_PENALTY, True),
}
GENERATIONS = 1000
POPULATION_SIZE = 80
CROSSOVER_RATE = 0.9
MUTATION_RATE = 0.5  # both mutators run, each with this probability
SORTED_SHARE = 0.2
RANDOM_SEED = 1024
WORKERS = None  # parallel processes: None = all CPU cores, 1 = run one after another


def evolve(model, crossover_kind, heat_mutator, generations=GENERATIONS):
    slab_orders = model.slab_orders
    random.seed(RANDOM_SEED)
    genome = G1DList.G1DList(len(slab_orders.slabs))
    genome.evaluator.set(model.evaluator)
    genome.initializator.set(make_sorted_initializator(slab_orders, sorted_share=SORTED_SHARE, unit="slab",
                                                       group=carbon_content_of))
    if crossover_kind == "heat":
        genome.crossover.set(make_heat_crossover(slab_orders, heat_size=HEAT_SIZE))
    else:
        genome.crossover.set(make_order_crossover(slab_orders))
    genome.mutator.set(make_block_move_mutator(slab_orders))
    genome.mutator.add(G1DListMutatorInsertion)
    if heat_mutator:
        genome.mutator.add(make_heat_mutator(slab_orders, campaign_rules=model.rules))

    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(generations)
    ga.setPopulationSize(POPULATION_SIZE)
    ga.setCrossoverRate(CROSSOVER_RATE)
    ga.setMutationRate(MUTATION_RATE)

    start = time.time()
    ga.evolve(freq_stats=0)
    return ga.bestIndividual().getInternalList(), time.time() - start


def run_configuration(dataset, name, generations):
    """One run (a parallel task): evolve with configuration ``name``; return ``(CampaignResult, seconds)``.

    Every result is scored with the heat penalty, so the costs of all configurations are comparable.
    """
    crossover_kind, penalty, heat_mutator = CONFIGURATIONS[name]
    slab_orders = load_steel_orders(dataset)
    model = SlabCampaignModel(slab_orders, CampaignRules(**BASE_RULES, heat_waste_penalty=penalty))
    sequence, duration = evolve(model, crossover_kind, heat_mutator, generations)
    scoring = SlabCampaignModel(slab_orders, CampaignRules(**BASE_RULES, heat_waste_penalty=HEAT_WASTE_PENALTY))
    return scoring.details(sequence), duration


if __name__ == "__main__":
    tasks = [(dataset, name, GENERATIONS) for dataset in DATASETS for name in CONFIGURATIONS]
    results = run_parallel(run_configuration, tasks, WORKERS)
    for dataset in DATASETS:
        slab_orders = load_steel_orders(dataset)
        total_weight = sum(slab_orders.weights)
        print(f"{dataset}: {len(slab_orders.slabs)} slabs, {total_weight:.0f} t, "
              f"at least {total_weight / HEAT_SIZE:.1f} heats of {HEAT_SIZE} t")
        print(f"  {'configuration':<34} {'cost':>8} {'heats':>6} {'waste t':>8} {'C changes':>9} {'violations':>10} "
              f"{'splits':>6} {'seconds':>7}")
        for name in CONFIGURATIONS:
            result, duration = next(results)
            print(f"  {name:<34} {result.total:>8.0f} {result.heats:>6} {result.heat_waste:>8.0f} "
                  f"{result.carbon_changes:>9} {result.violations:>10} {result.splits:>6} {duration:>7.1f}", flush=True)
        print()
