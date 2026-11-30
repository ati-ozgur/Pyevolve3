"""
Steel slab sequencing: compare all permutation crossovers, applied directly and wrapped by make_order_crossover

Same problem as `pyevolve_ex_tsp_13_steel_slab_campaigns.py` (a permutation of slabs scored by
`SlabCampaignModel`: rolling campaigns, coffin shape, 5-slab warm-up, split penalty), plus the heats of
`pyevolve_ex_tsp_15_steel_heats.py` (200 t heats of one carbon content; `--heat-waste-penalty` per unused tonne,
default `HEAT_WASTE_PENALTY`, so every crossover is scored on the same objective including heats), on **both** steel
datasets.
Every crossover of `dict_crossoever_operators` (PMX, OX, OX2, CX, POS, MPX, ERX, EPMX, GX, IGX, SCX) and the `none`
baseline (children are copies of the parents) is run in two modes:

- **direct**: the standard TSP crossover on the slab permutation; it may split orders anywhere
- **order**: the same crossover wrapped by `make_order_crossover`, recombining the parents' order sequences;
  the children keep every order as one block

The heat-size aware crossover `heat` (`make_heat_crossover`: copies a run of complete heats from one parent and
inserts them where the carbon content matches) works on the slab sequence itself, so it runs in direct mode only.

The distance-aware crossovers (GX, IGX, SCX) get the campaign model's transition penalties: order-to-order in order
mode, slab-to-slab (looked up through each slab's order) in direct mode.
Each combination runs for every seed and both GA setups of example 13 (`sorted start`: 20% sorted individuals, rank
selection, crossover rate 0.5; `random start`: tournament selection, crossover rate 0.9).

Some library crossovers are very slow on 800-2000 slabs (one direct IGX or SCX call on 800 slabs takes over a
second), so every run stops at `--generations` or after `--max-minutes`, whichever comes first; the table reports
the generations each run reached, so compare costs together with that column.

The full comparison takes many hours.
It is meant to run in the cloud: the GitHub Actions workflow `.github/workflows/steel-crossover-comparison.yml`
runs one job per dataset, mode and crossover (`--dataset`, `--mode`, `--crossover`, writing `--csv`), and a final job
prints the report (`--report`): a podium table with the three best crossovers and the no-crossover baselines per
scenario (dataset and GA setup), and one table of all results ranked within each scenario.
Run it locally with a selection, e.g.::

    python examples/pyevolve_ex_tsp_14_steel_crossover_comparison.py --dataset 80 --mode order --crossover OX \\
        --generations 100 --seeds 1

Without arguments it runs everything and prints the table at the end.
The runs are independent, so they run in parallel processes (`--workers`, default all CPU cores; `1` = one after
another); every run seeds its own random numbers, so the results do not depend on the number of workers. The time
cap is per run, so on a busy machine (more workers than free cores) runs reach fewer generations before the cap.
"""

import argparse
import csv
import random
import sys
import time
from collections import defaultdict
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.MutatorG1DListPermutations import G1DListMutatorInsertion
from pyevolve.planning.parallel import run_parallel
from pyevolve.planning.steel import (
    COFFIN_VIOLATION_PENALTY,
    HEAT_WASTE_PENALTY,
    ROLL_CHANGE_COST,
    CampaignRules,
    SlabCampaignModel,
    list_steel_datasets,
    load_steel_orders,
    make_block_move_mutator,
    make_heat_crossover,
    make_order_crossover,
    make_sorted_initializator,
)
from pyevolve.planning.tsp_helper import dict_crossoever_operators
from pyevolve.representations import G1DList
from pyevolve.selections.Selectors import GRankSelector, GTournamentSelectorAlternative

# plus heat_waste_penalty from --heat-waste-penalty
RULE_SETTINGS = {"max_weight": 2000, "roll_change_cost": ROLL_CHANGE_COST,
                 "coffin_violation_penalty": COFFIN_VIOLATION_PENALTY, "warmup_length": 5,
                 "heat_size": 200}
POPULATION_SIZE = 80
MUTATION_RATE = 0.5  # both mutators run, each with this probability
SETUPS = {
    "sorted start": {"sorted_share": 0.2, "selector": GRankSelector, "tournament_pool": None,
                     "crossover_rate": 0.5},
    "random start": {"sorted_share": 0.0, "selector": GTournamentSelectorAlternative, "tournament_pool": 3,
                     "crossover_rate": 0.9},
}
MODES = ["direct", "order"]
CSV_FIELDS = ["dataset", "slabs", "setup", "mode", "crossover", "seed", "cost", "violations", "splits", "campaigns",
              "heats", "heat_waste", "heat_waste_penalty", "generations", "target_generations", "seconds"]
HEAT = "heat"  # the heat crossover is built per dataset by make_heat_crossover; direct mode only


def no_recombination(genome, **args):
    """Baseline "crossover": the children are copies of the parents."""
    sister = args["mom"].clone()
    brother = args["dad"].clone() if args["count"] == 2 else None
    return sister, brother


CROSSOVERS = {"none": no_recombination, **dict_crossoever_operators, HEAT: make_heat_crossover}


def slab_distance_matrix(model):
    """Slab-to-slab transition penalties for the direct distance-aware crossovers (rows shared per order)."""
    order_of = model.slab_orders.order_of_slab
    order_rows = [[row[order_of[slab]] for slab in range(len(order_of))] for row in model.transition]
    return [order_rows[order] for order in order_of]


def evolve(model, crossover, mode, setup, budget):
    """Run one GA; return ``(CampaignResult, generations reached, seconds)``.

    ``budget`` holds ``seed``, ``generations``, ``max_seconds`` and ``slab_matrix`` (direct GX/IGX/SCX, else None).
    """
    slab_orders = model.slab_orders
    slab_matrix = budget["slab_matrix"]
    random.seed(budget["seed"])
    genome = G1DList.G1DList(len(slab_orders.slabs))
    genome.evaluator.set(model.evaluator)
    genome.initializator.set(make_sorted_initializator(slab_orders, sorted_share=setup["sorted_share"], unit="slab"))
    if crossover is make_heat_crossover:
        genome.crossover.set(make_heat_crossover(slab_orders, heat_size=model.rules.heat_size))
    elif mode == "order":
        genome.crossover.set(make_order_crossover(slab_orders, crossover, distance_matrix=model.transition))
    else:
        genome.crossover.set(crossover)
        if slab_matrix is not None:
            genome.setParams(distance_matrix_list=slab_matrix)
    genome.mutator.set(make_block_move_mutator(slab_orders))
    genome.mutator.add(G1DListMutatorInsertion)

    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(budget["generations"])
    ga.setMaxTime(budget["max_seconds"])
    ga.setPopulationSize(POPULATION_SIZE)
    ga.setCrossoverRate(setup["crossover_rate"])
    ga.setMutationRate(MUTATION_RATE)
    ga.selector.set(setup["selector"])
    if setup["tournament_pool"] is not None:
        ga.setSortType(Consts.sortType["raw"])  # the tournament then picks the lowest raw cost
        ga.getPopulation().setParams(tournamentPool=setup["tournament_pool"])

    start = time.time()
    ga.evolve(freq_stats=0)
    result = model.details(ga.bestIndividual().getInternalList())
    return result, ga.getCurrentGeneration(), time.time() - start


def select(names, choice, what):
    """Return the names matching ``choice`` (``"all"``, an exact name or a unique substring)."""
    if choice == "all":
        return list(names)
    if choice in names:
        return [choice]
    matches = [name for name in names if choice in name]
    if len(matches) != 1:
        raise SystemExit(f"--{what} {choice!r} matches {matches or 'nothing'}; choose from {list(names)} or 'all'")
    return matches


def combinations(args):
    """Yield the selected ``(dataset, setup, mode, crossover)`` combinations (the heat crossover: direct only)."""
    datasets = select(sorted(list_steel_datasets(), key=len), args.dataset, "dataset")
    modes = select(MODES, args.mode, "mode")
    crossovers = select(list(CROSSOVERS), args.crossover, "crossover")
    setups = select(list(SETUPS), args.setup, "setup")
    for dataset in datasets:
        for setup_name in setups:
            for mode in modes:
                for name in crossovers:
                    if name == HEAT and mode != "direct":
                        continue  # the heat crossover recombines slab sequences, there is no order variant
                    yield dataset, setup_name, mode, name


_MODELS = {}  # (dataset, heat waste penalty) -> [campaign model, slab matrix or None], per worker process


def run_task(task):
    """One run (a parallel task, a dict of plain values); returns its CSV row."""
    key = (task["dataset"], task["heat_waste_penalty"])
    if key not in _MODELS:
        rules = CampaignRules(**RULE_SETTINGS, heat_waste_penalty=task["heat_waste_penalty"])
        _MODELS.clear()  # keep one dataset in memory per process
        _MODELS[key] = [SlabCampaignModel(load_steel_orders(task["dataset"]), rules), None]
    model, slab_matrix = _MODELS[key]
    if task["mode"] == "direct" and task["crossover"] in ("GX", "IGX", "SCX") and slab_matrix is None:
        slab_matrix = _MODELS[key][1] = slab_distance_matrix(model)
    budget = {"seed": task["seed"], "generations": task["generations"], "max_seconds": task["max_seconds"],
              "slab_matrix": slab_matrix}
    result, reached, seconds = evolve(model, CROSSOVERS[task["crossover"]], task["mode"], SETUPS[task["setup"]],
                                      budget)
    return {
        "dataset": task["dataset"], "slabs": len(model.slab_orders.slabs), "setup": task["setup"],
        "mode": task["mode"], "crossover": task["crossover"], "seed": task["seed"], "cost": result.total,
        "violations": result.violations, "splits": result.splits, "campaigns": len(result.campaigns),
        "heats": result.heats, "heat_waste": round(result.heat_waste, 1),
        "heat_waste_penalty": task["heat_waste_penalty"], "generations": reached,
        "target_generations": task["generations"], "seconds": round(seconds, 1),
    }


def run(args):
    """Run every selected combination and seed (in parallel, ``--workers``); return the CSV rows in task order."""
    tasks = [({"dataset": dataset, "setup": setup_name, "mode": mode, "crossover": name, "seed": seed,
               "generations": args.generations, "max_seconds": args.max_minutes * 60,
               "heat_waste_penalty": args.heat_waste_penalty},)
             for dataset, setup_name, mode, name in combinations(args) for seed in args.seeds]
    rows = []
    writer = None
    csv_file = open(args.csv, "w", newline="") if args.csv else None
    if csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        writer.writeheader()
    try:
        for row in run_parallel(run_task, tasks, args.workers):
            rows.append(row)
            if writer:
                writer.writerow(row)
                csv_file.flush()
            print(f"{row['slabs']} slabs, {row['setup']}, {row['mode']} {row['crossover']}, seed {row['seed']}: "
                  f"cost {row['cost']:.0f}, {row['heats']} heats, {row['generations']} generations, "
                  f"{row['seconds']:.0f}s", flush=True)
    finally:
        if csv_file:
            csv_file.close()
    return rows


def read_csv_rows(paths):
    rows = []
    for path in paths:
        with open(path, newline="") as csv_file:
            rows.extend(csv.DictReader(csv_file))
    return rows


def summarize(rows):
    """Group the CSV rows by scenario (slabs, setup) and mode/crossover; return ``{scenario: [stats, ...]}``.

    Every stats dict holds the means over the seeds; the lists are sorted by mean cost (rank 1 first).
    """
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        groups[(int(row["slabs"]), row["setup"])][(row["mode"], row["crossover"])].append(row)
    scenarios = {}
    for scenario, combos in sorted(groups.items()):
        stats = []
        for (mode, crossover), runs in combos.items():
            costs = [float(run["cost"]) for run in runs]
            stats.append({
                "mode": mode, "crossover": crossover, "mean": mean(costs), "best": min(costs),
                "violations": mean(float(run["violations"]) for run in runs),
                "splits": mean(float(run["splits"]) for run in runs),
                "heats": mean(float(run.get("heats") or 0) for run in runs),
                "waste": mean(float(run.get("heat_waste") or 0) for run in runs),
                "generations": f"{mean(int(run['generations']) for run in runs):.0f} / {runs[0]['target_generations']}",
                "seconds": mean(float(run["seconds"]) for run in runs), "seeds": len(runs),
            })
        stats.sort(key=lambda entry: (entry["mean"], entry["mode"], entry["crossover"]))
        scenarios[scenario] = stats
    return scenarios


def _label(entry):
    return f"{entry['mode']} {entry['crossover']} {entry['mean']:,.0f}"


def print_podium(scenarios, out=sys.stdout):
    """Print one row per scenario: the three best mode/crossover combinations and the no-crossover baselines."""
    print("\n### Best crossovers per scenario (mean cost over the seeds, lower is better)\n", file=out)
    print("| scenario | 1st | 2nd | 3rd | no crossover (direct / order) |", file=out)
    print("|---|---|---|---|---|", file=out)
    for (slabs, setup), stats in scenarios.items():
        podium = [_label(entry) for entry in stats[:3]] + [""] * (3 - min(3, len(stats)))
        baselines = {entry["mode"]: f"{entry['mean']:,.0f}" for entry in stats if entry["crossover"] == "none"}
        baseline = f"{baselines.get('direct', '-')} / {baselines.get('order', '-')}"
        print(f"| {slabs} slabs, {setup} | {' | '.join(podium)} | {baseline} |", file=out)


def print_results_table(scenarios, out=sys.stdout):
    """Print every scenario, mode and crossover in one table, ranked by mean cost within each scenario."""
    print("\n### All results (rank within the scenario, means over the seeds)\n", file=out)
    print("| scenario | rank | mode | crossover | mean cost | best cost | violations | splits | heats | waste t "
          "| generations | seconds | seeds |", file=out)
    print("|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|", file=out)
    for (slabs, setup), stats in scenarios.items():
        for rank, entry in enumerate(stats, start=1):
            print(f"| {slabs} slabs, {setup} | {rank} | {entry['mode']} | {entry['crossover']} | {entry['mean']:.0f} "
                  f"| {entry['best']:.0f} | {entry['violations']:.1f} | {entry['splits']:.1f} | {entry['heats']:.0f} "
                  f"| {entry['waste']:.0f} | {entry['generations']} | {entry['seconds']:.0f} | {entry['seeds']} |",
                  file=out)


def print_report(rows, out=sys.stdout):
    """Print the podium table (best crossovers per scenario) and the table of all results, as markdown."""
    scenarios = summarize(rows)
    print_podium(scenarios, out)
    print_results_table(scenarios, out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--dataset", default="all", help="dataset name or unique part of it (e.g. 80, 200), or all")
    parser.add_argument("--mode", default="all", help="direct, order or all")
    parser.add_argument("--crossover", default="all", help=f"one of {list(CROSSOVERS)} or all")
    parser.add_argument("--setup", default="all", help=f"one of {list(SETUPS)} or all")
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--generations", type=int, default=1000)
    parser.add_argument("--max-minutes", type=float, default=50, help="time cap per run")
    parser.add_argument("--heat-waste-penalty", type=float, default=HEAT_WASTE_PENALTY,
                        help="cost per unused tonne of a 200 t heat")
    parser.add_argument("--workers", type=int, help="parallel processes (default: all CPU cores; 1 = sequential)")
    parser.add_argument("--csv", help="write one row per run to this CSV file")
    parser.add_argument("--report", nargs="+", metavar="CSV", help="only print the table of these result files")
    args = parser.parse_args(argv)

    if args.report:
        print_report(read_csv_rows(args.report))
        return
    rows = run(args)
    print_report(rows)


if __name__ == "__main__":
    main()
