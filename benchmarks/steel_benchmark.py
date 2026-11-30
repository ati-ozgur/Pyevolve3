"""Speed benchmark for the steel sequencing code (pyevolve.planning.steel).

Runs fixed, seeded workloads and reports their time and result:

- GA runs like the steel examples (heat crossover + campaign-aware heat mutator, order crossover + heat penalty,
  order-level campaign model), with a fixed seed and number of generations
- micro benchmarks of the hot functions (campaign evaluation, cutting a sequence into heats)
- every TSP crossover of ``dict_crossoever_operators`` called directly on random 800-slab permutations (the
  distance-aware ones with the slab-to-slab campaign penalties), as example 14 does

Every workload also produces a result (best cost, or a checksum for the micro benchmarks). Optimizations must not
change results: save a baseline before a change and compare after it::

    python benchmarks/steel_benchmark.py --save baseline.json      # before the change
    python benchmarks/steel_benchmark.py --compare baseline.json   # after it: identical results + speed-up

``--quick`` uses fewer generations and repetitions (a smoke test, not for timing); ``--only`` selects workloads by
name.
"""

import argparse
import json
import random
import sys
import time

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations.CrossoverG1DListTspPermutations import G1DListCrossoverOX
from pyevolve.perturbations.MutatorG1DListPermutations import G1DListMutatorInsertion
from pyevolve.planning.steel import (
    CampaignRules,
    OrderCampaignModel,
    SlabCampaignModel,
    carbon_content_of,
    load_steel_orders,
    make_block_move_mutator,
    make_heat_crossover,
    make_heat_mutator,
    make_order_crossover,
    make_sorted_initializator,
    split_into_heats,
)
from pyevolve.planning.tsp_helper import dict_crossoever_operators
from pyevolve.representations import G1DList

SMALL = "slab_data_csp_final_number_of_orders_80_piece_count_per_order_10"
LARGE = "slab_data_csp_final_number_of_orders_200_piece_count_per_order_10"
SEED = 1024
_ORDERS = {}


def orders(dataset):
    if dataset not in _ORDERS:
        _ORDERS[dataset] = load_steel_orders(dataset)
    return _ORDERS[dataset]


def slab_ga(dataset, generations, crossover_kind, heat_mutator):
    """A slab-permutation GA like example 15; returns the best campaign cost."""
    slab_orders = orders(dataset)
    model = SlabCampaignModel(slab_orders, CampaignRules())
    random.seed(SEED)
    genome = G1DList.G1DList(len(slab_orders.slabs))
    genome.evaluator.set(model.evaluator)
    genome.initializator.set(make_sorted_initializator(slab_orders, sorted_share=0.2, unit="slab",
                                                       group=carbon_content_of))
    if crossover_kind == "heat":
        genome.crossover.set(make_heat_crossover(slab_orders, heat_size=model.rules.heat_size))
    else:
        genome.crossover.set(make_order_crossover(slab_orders))
    genome.mutator.set(make_block_move_mutator(slab_orders))
    genome.mutator.add(G1DListMutatorInsertion)
    if heat_mutator:
        genome.mutator.add(make_heat_mutator(slab_orders, campaign_rules=model.rules))
    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(generations)
    ga.setPopulationSize(80)
    ga.setCrossoverRate(0.9)
    ga.setMutationRate(0.5)
    ga.evolve(freq_stats=0)
    return model.walk(ga.bestIndividual().getInternalList())


def order_ga(dataset, generations):
    """An order-permutation GA like example 12; returns the best campaign cost."""
    slab_orders = orders(dataset)
    model = OrderCampaignModel(slab_orders, CampaignRules())
    random.seed(SEED)
    genome = G1DList.G1DList(len(slab_orders))
    genome.evaluator.set(model.evaluator)
    genome.initializator.set(G1DListTSPInitializatorRandom)
    genome.crossover.set(G1DListCrossoverOX)
    genome.mutator.set(G1DListMutatorInsertion)
    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(generations)
    ga.setPopulationSize(80)
    ga.setCrossoverRate(1.0)
    ga.setMutationRate(0.02)
    ga.evolve(freq_stats=0)
    return model.walk(ga.bestIndividual().getInternalList())


def random_sequences(dataset, count):
    size = len(orders(dataset).slabs)
    generator = random.Random(SEED)
    return [generator.sample(range(size), size) for _ in range(count)]


def evaluate_many(dataset, count):
    """Score ``count`` random slab sequences with the campaign model; returns the sum of the costs."""
    model = SlabCampaignModel(orders(dataset), CampaignRules())
    return round(sum(model.walk(sequence) for sequence in random_sequences(dataset, count)), 6)


def split_many(dataset, count):
    """Cut ``count`` random slab sequences into heats; returns a checksum of the heat sizes."""
    slabs = orders(dataset).slabs
    checksum = 0
    for sequence in random_sequences(dataset, count):
        checksum += sum(index * len(heat) for index, heat in enumerate(split_into_heats(slabs, sequence)))
    return checksum


_SLAB_MATRIX = {}


def slab_matrix(dataset):
    """Slab-to-slab transition penalties (rows shared per order), as example 14 builds them."""
    if dataset not in _SLAB_MATRIX:
        model = SlabCampaignModel(orders(dataset), CampaignRules())
        order_of = model.slab_orders.order_of_slab
        order_rows = [[row[order_of[slab]] for slab in range(len(order_of))] for row in model.transition]
        _SLAB_MATRIX[dataset] = [order_rows[order] for order in order_of]
    return _SLAB_MATRIX[dataset]


def crossover_calls(name, dataset, calls):
    """Call a library crossover on seeded random slab permutations; returns a checksum of the children."""
    size = len(orders(dataset).slabs)
    matrix = slab_matrix(dataset)
    crossover = dict_crossoever_operators[name]
    generator = random.Random(SEED)
    random.seed(SEED)
    checksum = 0
    for _ in range(calls):
        mom, dad = G1DList.G1DList(size), G1DList.G1DList(size)
        mom.setInternalList(generator.sample(range(size), size))
        dad.setInternalList(generator.sample(range(size), size))
        mom.setParams(distance_matrix_list=matrix)
        dad.setParams(distance_matrix_list=matrix)
        for child in crossover(None, mom=mom, dad=dad, count=2):
            checksum = (checksum * 31 + sum(position * slab for position, slab in enumerate(child.getInternalList()))) \
                % 1_000_000_007
    return checksum


def workloads(quick):
    """Return ``{name: (function, args)}``; ``quick`` shrinks every workload."""
    scale = 0.1 if quick else 1.0

    def n(value):
        return max(1, int(value * scale))

    return {
        "slab GA 800, heat crossover + heat mutator": (slab_ga, (SMALL, n(60), "heat", True)),
        "slab GA 800, order crossover + heat penalty": (slab_ga, (SMALL, n(60), "order", False)),
        "slab GA 2000, heat crossover + heat mutator": (slab_ga, (LARGE, n(20), "heat", True)),
        "order GA 200 orders, campaign model": (order_ga, (LARGE, n(300))),
        "evaluate 2000 random 800-slab sequences": (evaluate_many, (SMALL, n(2000))),
        "split 2000 random 800-slab sequences into heats": (split_many, (SMALL, n(2000))),
        **{f"crossover {name}, 800 slabs x{calls}": (crossover_calls, (name, SMALL, calls))
           for name, calls in (("PMX", 20), ("OX", 20), ("OX2", 20), ("CX", 20), ("POS", 20), ("MPX", 20),
                               ("ERX", 20), ("EPMX", 20), ("GX", 2), ("IGX", 2), ("SCX", 2))},
    }


def run(selected, quick):
    results = {}
    for name, (function, args) in workloads(quick).items():
        if selected and not any(part in name for part in selected):
            continue
        start = time.perf_counter()
        result = function(*args)
        seconds = time.perf_counter() - start
        results[name] = {"seconds": round(seconds, 3), "result": result, "quick": quick}
        print(f"{seconds:8.2f}s  {name}: {result}", flush=True)
    return results


def compare(results, baseline_path):
    """Print the speed-up against a saved baseline; return False if any result differs."""
    with open(baseline_path) as baseline_file:
        baseline = json.load(baseline_file)
    identical = True
    print(f"\n{'workload':<52} {'before':>8} {'after':>8} {'speed-up':>8}  result")
    for name, now in results.items():
        before = baseline.get(name)
        if before is None or before["quick"] != now["quick"]:
            print(f"{name:<52} {'-':>8} {now['seconds']:>7.2f}s {'-':>8}  no comparable baseline")
            continue
        same = before["result"] == now["result"]
        identical &= same
        status = "identical" if same else f"CHANGED: {before['result']} -> {now['result']}"
        speed_up = before["seconds"] / now["seconds"]
        print(f"{name:<52} {before['seconds']:>7.2f}s {now['seconds']:>7.2f}s {speed_up:>7.1f}x  {status}")
    return identical


def main(argv=None):
    parser = argparse.ArgumentParser(description="Speed benchmark for pyevolve.planning.steel.")
    parser.add_argument("--quick", action="store_true", help="small workloads (smoke test, not for timing)")
    parser.add_argument("--only", nargs="+", metavar="TEXT", help="run the workloads whose name contains TEXT")
    parser.add_argument("--save", metavar="JSON", help="save the results as a baseline")
    parser.add_argument("--compare", metavar="JSON", help="compare with a saved baseline")
    args = parser.parse_args(argv)

    results = run(args.only, args.quick)
    if args.save:
        with open(args.save, "w") as baseline_file:
            json.dump(results, baseline_file, indent=2)
        print(f"saved {args.save}")
    if args.compare and not compare(results, args.compare):
        print("\nRESULTS CHANGED: the optimization is not behaviour-preserving")
        sys.exit(1)


if __name__ == "__main__":
    main()
