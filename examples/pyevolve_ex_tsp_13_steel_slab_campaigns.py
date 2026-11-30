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

- `make_sorted_initializator(unit="slab")`: whole orders as blocks; a share of the individuals sorted by carbon
  group (groups in a random order) and descending width, the rest in a random order
- `make_order_crossover`: a permutation crossover applied to the parents' order sequences; children keep every
  order as one block, so splits come only from mutation
- `make_block_move_mutator`: moves a run of slabs of one order to another position
- the insertion mutator moves a single slab, which is how orders get split

The example compares the library's permutation crossovers (`CROSSOVERS`: PMX, OX, OX2, CX, POS, MPX, ERX, EPMX, GX,
IGX, SCX from `dict_crossoever_operators`) wrapped by `make_order_crossover`; the distance-aware ones (GX, IGX, SCX)
get the model's order-to-order transition matrix.
The row `none` is a baseline without recombination (the children are copies of the parents): a crossover only helps
if it beats `none`.
Every crossover runs once per seed in `SEEDS` and the table shows the mean and best campaign cost.

Two GA setups (`SETUPS`) are compared:

- **sorted start**: 20% sorted individuals, rank selection, crossover rate 0.5; the best schedules, but the
  recombination hardly matters because the sorted individuals dominate and the best sequence is built by mutation
  (crossovers that draw the same random numbers, PMX and OX, OX2 and POS, then give identical results)
- **random start**: no sorted individuals, tournament selection (pool of 3), crossover rate 0.9; worse schedules,
  but a setup where the crossover shapes the result, so it measures the crossovers

The runs are independent, so they run in parallel processes (`run_parallel`, `WORKERS`; `1` = one after another);
every run seeds its own random numbers, so the results do not depend on the number of workers.
Shorten `CROSSOVERS`, `SEEDS`, `SETUPS` or `GENERATIONS` for a quick run, or add the 2000-slab dataset to `DATASETS`.

The pieces of an order are identical in the bundled data, so the penalties are order-to-order matrices indexed
through each slab's order; the model checks this.
"""

import random
import time
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.MutatorG1DListPermutations import G1DListMutatorInsertion
from pyevolve.planning.parallel import run_parallel
from pyevolve.planning.steel import (
    COFFIN_VIOLATION_PENALTY,
    ROLL_CHANGE_COST,
    SPLIT_PENALTY,
    CampaignRules,
    SlabCampaignModel,
    load_steel_orders,
    make_block_move_mutator,
    make_order_crossover,
    make_sorted_initializator,
)
from pyevolve.planning.tsp_helper import dict_crossoever_operators
from pyevolve.representations import G1DList
from pyevolve.selections.Selectors import GRankSelector, GTournamentSelectorAlternative

DATASETS = [
    "slab_data_csp_final_number_of_orders_80_piece_count_per_order_10",
    # "slab_data_csp_final_number_of_orders_200_piece_count_per_order_10",  # about 2.5x slower per run
]
RULES = CampaignRules(max_weight=2000, roll_change_cost=ROLL_CHANGE_COST,
                      coffin_violation_penalty=COFFIN_VIOLATION_PENALTY, warmup_length=5, split_penalty=SPLIT_PENALTY)
GENERATIONS = 1000
POPULATION_SIZE = 80
MUTATION_RATE = 0.5  # both mutators run, each with this probability
SEEDS = [1, 2, 3]
WORKERS = None  # parallel processes: None = all CPU cores, 1 = run one after another
SETUPS = {
    "sorted start": {"sorted_share": 0.2, "selector": GRankSelector, "tournament_pool": None,
                     "crossover_rate": 0.5},
    "random start": {"sorted_share": 0.0, "selector": GTournamentSelectorAlternative, "tournament_pool": 3,
                     "crossover_rate": 0.9},
}


def no_recombination(genome, **args):
    """Baseline "crossover": the children are copies of the parents."""
    sister = args["mom"].clone()
    brother = args["dad"].clone() if args["count"] == 2 else None
    return sister, brother


# name -> crossover on order sequences (wrapped by make_order_crossover), e.g. {"OX": G1DListCrossoverOX}
CROSSOVERS = {"none": no_recombination, **dict_crossoever_operators}


def evolve(model, crossover, setup, seed, generations=GENERATIONS):
    slab_orders = model.slab_orders
    random.seed(seed)
    genome = G1DList.G1DList(len(slab_orders.slabs))
    genome.evaluator.set(model.evaluator)
    genome.initializator.set(make_sorted_initializator(slab_orders, sorted_share=setup["sorted_share"], unit="slab"))
    genome.crossover.set(make_order_crossover(slab_orders, crossover, distance_matrix=model.transition))
    genome.mutator.set(make_block_move_mutator(slab_orders))
    genome.mutator.add(G1DListMutatorInsertion)

    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(generations)
    ga.setPopulationSize(POPULATION_SIZE)
    ga.setCrossoverRate(setup["crossover_rate"])
    ga.setMutationRate(MUTATION_RATE)
    ga.selector.set(setup["selector"])
    if setup["tournament_pool"] is not None:
        ga.setSortType(Consts.sortType["raw"])  # the tournament then picks the lowest raw cost
        ga.getPopulation().setParams(tournamentPool=setup["tournament_pool"])

    start = time.time()
    ga.evolve(freq_stats=0)
    return model.details(ga.bestIndividual().getInternalList()), time.time() - start


def print_table(rows):
    """Print one row per crossover ``(name, [(result, seconds) per seed])``, sorted by mean campaign cost."""
    print(f"  {'crossover':<10} {'mean cost':>10} {'best cost':>10} {'violations':>10} {'splits':>7} "
          f"{'seconds':>8}")
    summary = []
    for name, runs in rows:
        results = [result for result, _ in runs]
        summary.append((
            mean(result.total for result in results),
            min(result.total for result in results),
            mean(result.violations for result in results),
            mean(result.splits for result in results),
            mean(seconds for _, seconds in runs),
            name,
        ))
    for mean_cost, best_cost, violations, splits, seconds, name in sorted(summary):
        print(f"  {name:<10} {mean_cost:>10.0f} {best_cost:>10} {violations:>10.1f} {splits:>7.1f} {seconds:>8.1f}")


def print_campaigns(model, result, count=3):
    slab_orders = model.slab_orders
    for number, campaign in enumerate(result.campaigns[:count], start=1):
        profile = [f"{round(slab_orders.slabs[run[0]]['width'])}x{len(run)}" for run in slab_orders.runs(campaign)]
        print(f"    campaign {number} widths (width x slabs):", profile)


_MODELS = {}  # dataset -> campaign model, built once per worker process


def run_one(dataset, setup_name, crossover_name, seed, generations):
    """One run (a parallel task); returns ``(CampaignResult, seconds)``."""
    if dataset not in _MODELS:
        _MODELS[dataset] = SlabCampaignModel(load_steel_orders(dataset), RULES)
    return evolve(_MODELS[dataset], CROSSOVERS[crossover_name], SETUPS[setup_name], seed, generations)


if __name__ == "__main__":
    tasks = [(dataset, setup_name, name, seed, GENERATIONS)
             for dataset in DATASETS for setup_name in SETUPS for name in CROSSOVERS for seed in SEEDS]
    results = run_parallel(run_one, tasks, WORKERS)
    for dataset in DATASETS:
        slab_orders = load_steel_orders(dataset)
        model = SlabCampaignModel(slab_orders, RULES)
        print(f"{dataset}: {len(slab_orders.slabs)} slabs in {len(slab_orders)} orders")
        for setup_name in SETUPS:
            print(f"\n  setup: {setup_name} ({GENERATIONS} generations, seeds {SEEDS})")
            rows = []
            for name in CROSSOVERS:
                runs = [next(results) for _ in SEEDS]
                rows.append((name, runs))
                print(f"  {name}: costs {[result.total for result, _ in runs]}", flush=True)
            print(f"\n  comparison, {setup_name} (sorted by mean campaign cost over {len(SEEDS)} seeds):")
            print_table(rows)
            best_name, best_result = min(
                ((name, result) for name, runs in rows for result, _ in runs), key=lambda item: item[1].total
            )
            print(f"  best run: {best_name}, campaign cost {best_result.total}")
            print_campaigns(model, best_result)
        print()
