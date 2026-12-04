"""
Steel slab sequencing: compare all permutation crossovers, applied directly and wrapped by make_order_crossover

Same problem as `pyevolve_ex_tsp_13_steel_slab_campaigns.py` (a permutation of slabs scored by `SlabCampaignModel`: rolling campaigns, coffin shape, 5-slab warm-up), plus the heats of `pyevolve_ex_tsp_15_steel_heats.py` (200 t heats of one carbon content, unused tonnes are penalized, so every crossover is scored on the same objective including heats), on **both** steel datasets.

Two text options set the problem, as space-separated ``key=value`` pairs (keys left out keep their default):

- ``--plant-rules``: ``max_weight`` (campaign tonnes, 2000), ``heat_size`` (tonnes per heat, 200), ``warmup_length`` (slabs that may widen at a campaign's start, 5; ``none`` = unlimited)
- ``--costs``: ``coffin_violation_penalty``, ``roll_change_cost``, ``heat_waste_penalty`` (defaults: the constants of `pyevolve/planning/steel/costs.py`), ``carbon_change_penalty`` (per carbon change between heats; ``none``, the default, = one full heat of waste: ``heat_size x heat_waste_penalty``) and ``thickness_down_factor`` (thinner-next penalty relative to thicker-next, ``THICKNESS_DOWN_FACTOR``)

Every CSV row records both settings, and the report shows them.
Every crossover of `pyevolve.planning.CROSSOVERS` (PMX, OX, OX2, CX, POS, MPX, ERX, EPMX, GX, IGX, SCX, CutCrossfill, OX6, HX, SRX, PropMC, TPX, UX, CSOX) and the `none` baseline (children are copies of the parents) is run in two modes:

- **direct**: the standard TSP crossover on the slab permutation; it may split orders anywhere
- **order**: the same crossover wrapped by `make_order_crossover`, recombining the parents' order sequences; the children keep every order as one block

The heat-aware crossover `heat` runs in both modes too:

- **direct heat** (`make_heat_crossover` with the campaign tonnage): copies a run of complete heats (cut at roll changes like the evaluator) from one parent and inserts it where the carbon content matches; it splits orders
- **order heat** (`make_order_heat_crossover`): copies a run of whole carbon runs (consecutive orders of one carbon content) of one parent's order sequence and inserts it where the carbon content matches, preferring places where the width does not widen; orders stay whole

`heatIGX` (order mode only) is the order heat crossover with the distance matrix below (`make_order_heat_crossover(..., distance_matrix=...)`): it copies a run of carbon runs the same way, but chains the other orders like IGX (nearest neighbour in either parent) and inserts the run where it adds the least distance, instead of keeping the other parent's order.

The distance-aware crossovers (`DISTANCE_AWARE_CROSSOVERS`: GX, IGX, SCX, CSOX) get the campaign model's `distance_matrix`: its transition penalties plus the expected cost of a carbon change (`carbon_change_pair_cost`: the carbon change penalty plus half a heat of waste, 1500 with the defaults) between orders of different carbon content (``--ga carbon_aware_distances=0`` leaves the carbon penalty out, as up to version 0.8), order-to-order in order mode, slab-to-slab (looked up through each slab's order) in direct mode.
Each combination runs for every seed and both GA setups of example 13 (`sorted start`: a share of sorted individuals, the GA's default linear ranking selection; `random start`: tournament selection); ``--ga`` sets the GA as ``key=value`` pairs: ``generations`` (1000), ``population_size`` (80), ``mutation_rate`` (0.5, every mutator), ``heat_mutator`` (1: use the campaign-aware `make_heat_mutator`, which tops up underfilled heats and moves heats next to a heat of the same carbon content; 0: off), ``carbon_aware_distances`` (1, see above), ``insertion_mutator`` (0: off; 1: also `G1DListMutatorInsertion`, which moves single slabs and so splits orders; up to version 0.8 the only mutators were the block move and this one), ``sorted_share`` (0.2), ``sorted_crossover_rate`` (0.5), ``random_crossover_rate`` (0.9) and ``tournament_pool`` (3).

Some library crossovers are very slow on 800-2000 slabs (one direct IGX or SCX call on 800 slabs takes over a second), so every run stops after its generations or after `--max-minutes`, whichever comes first; the table reports the generations each run reached, so compare costs together with that column.

`--crossover` (like `--dataset`) takes names or unique parts of names separated by spaces or commas, e.g. `--crossover "none PMX CSOX"`, or `all` (the default).

The full comparison takes many hours.
It is meant to run in the cloud: the GitHub Actions workflow `.github/workflows/steel-crossover-comparison.yml` runs one job per dataset, mode and crossover (`--dataset`, `--mode`, `--crossover`, writing `--csv`), and a final job prints the report (`--report`): a podium table with the three best crossovers and the no-crossover baselines per scenario (dataset and GA setup), one table of all results ranked within each scenario, and a critical difference (CD) comparison over all scenarios.
Its `crossovers` input picks the crossovers (default: `none`, the 11 crossovers of version 0.7, `heat` and `heatIGX`, the latter in order mode only; `all` for every one).
The smaller workflow `.github/workflows/steel-crossover-shortlist.yml` runs a shortlist of crossovers in order mode only (`order_crossovers` input, default `none heat heatIGX GX IGX SCX CSOX OX6 CutCrossfill TPX PMX`) plus direct-mode baselines (`direct_crossovers`, default `none heat`), one job per dataset and mode + crossover, with the same report.

The CD comparison (`pyevolve.cd_diagram`, Demšar 2006) treats every mode + crossover (``direct ERX``, ``order ERX``, ``direct heat``, ...) as one algorithm and every dataset x GA setup x seed as one problem, ranks the algorithms by cost within each problem and tests the average ranks (Friedman test, Nemenyi critical difference).
Its table lists the average ranks with letters for the groups that are not significantly different; ``--cd-diagram FILE`` also draws the diagram (needs matplotlib; the file extension sets the format, e.g. ``cd.png`` or ``cd.svg``) and ``--alpha`` sets the significance level (0.05).
An algorithm missing from some problem (e.g. a failed job) is left out of the CD comparison, and the report says so.
``--dataset`` takes one or more dataset names or unique parts of them (``"80 200"``), or ``all``.
Run it locally with a selection, e.g.::

    python examples/pyevolve_ex_tsp_14_steel_crossover_comparison.py --dataset 80 --mode order --crossover OX \\
        --ga "generations=100" --seeds 1

Without arguments it runs everything and prints the table at the end.

**Results file, resuming and progress.**
Every finished run is appended at once to ``--csv`` (default ``steel_crossover_comparison.csv`` in the current directory).
Started again with the same file, the example skips the runs already in it, so an interrupted comparison (Ctrl+C, a crash, a reboot) resumes where it stopped; the report at the end covers every run in the file.
A resume must use the same ``--plant-rules``, ``--costs``, ``--ga`` and ``--max-minutes`` as the runs in the file (otherwise the example stops), and ``--fresh`` starts over.
Each finished run prints a line like ``[137/1968] ... 1h12m elapsed, ~9h40m left``: the runs done out of all selected ones, and an estimate of the time left from the average time per run so far.
The ``stop_reason`` column says whether a run reached its generations (``generations``) or was stopped by ``--max-minutes`` (``time limit``).
The report can be printed again from the file at any time, even while the runs go on, with ``--report steel_crossover_comparison.csv``.

**Coffin-shape figures.**
Every CSV row also stores the best slab order of its run (column ``sequence``).
``--coffin-dir DIR`` draws, for every dataset and GA setup, the first campaign of the best run like the classic coffin figure (slab widths in rolling order between two roll changes, the warm-up and the body bracketed as the campaign model sees them), all campaigns of that run, and one campaign (the one with the most coffin violations) of the best run of every mode + crossover (`pyevolve.planning.steel.plot`).
``--coffin-color`` sets the line color (``carbon``, the default, ``hardness``, ``thickness``, ``weight``, ``heat``, ``order``, ``phase`` or ``none``) and ``--coffin-y tonnes`` makes the row height the slab weight; heat changes, carbon changes and violations are always marked.
It works with ``--report`` too::

    python examples/pyevolve_ex_tsp_14_steel_crossover_comparison.py --report results/*.csv --coffin-dir coffins

**GA graphs with pyevolve_graph.**
``--db FILE`` records every run with ``DBAdapters.DBSQLite`` (statistics and population every ``--db-frequency`` generations, default 10) into one SQLite file, which the ``pyevolve_graph`` tool plots.
A run's identify is ``<mode>_<crossover>@<dataset>_<setup>_seed<seed>``, with the dataset's short name (``csp_80orders``, ``synthetic_1day_seed1``, ...), e.g. ``direct_heat@csp_80orders_sorted_start_seed1`` (also stored in the CSV column ``identify``).
For example::

    python examples/pyevolve_ex_tsp_14_steel_crossover_comparison.py --dataset 80 --mode direct --crossover heat \
        --ga "generations=200" --seeds 1 --db steel.db
    pyevolve_graph -f steel.db -m -i direct_heat@csp_80orders_sorted_start_seed1 --stats-raw  # best/average/worst cost
    pyevolve_graph -f steel.db -m -i direct_heat@csp_80orders_sorted_start_seed1 --hm-raw     # population heat map
    pyevolve_graph -f steel.db -m --compare-raw \
        -i direct_heat@csp_80orders_sorted_start_seed1,order_ERX@csp_80orders_sorted_start_seed1  # compare (up to 6)
    pyevolve_graph -f steel.db -m --cd  # CD diagram

The runs write separate database files that are merged into ``FILE`` as they finish, so parallel workers never share a database; ``--merge-db TARGET SOURCE...`` merges such files (e.g. the databases of the GitHub Actions jobs).
The runs are independent, so they run in parallel processes (`--workers`, default all CPU cores; `1` = one after another); every run seeds its own random numbers, so the results do not depend on the number of workers.
The time cap is per run, so on a busy machine (more workers than free cores) runs reach fewer generations before the cap.
"""  # noqa: E501

import argparse
import contextlib
import csv
import io
import json
import os
import random
import re
import sqlite3
import sys
import tempfile
import time
from collections import defaultdict
from statistics import mean

from pyevolve import Consts, DBAdapters, GSimpleGA, cd_diagram
from pyevolve.perturbations.MutatorG1DListPermutations import G1DListMutatorInsertion
from pyevolve.planning.parallel import run_parallel_as_completed
from pyevolve.planning.steel import (
    COFFIN_VIOLATION_PENALTY,
    HEAT_WASTE_PENALTY,
    ROLL_CHANGE_COST,
    THICKNESS_DOWN_FACTOR,
    THICKNESS_UP_PENALTY_TABLE,
    COLOR_OPTIONS,
    CampaignRules,
    SlabCampaignModel,
    list_steel_datasets,
    load_steel_orders,
    make_block_move_mutator,
    make_combined_penalty_cost,
    make_heat_crossover,
    make_heat_mutator,
    make_order_crossover,
    make_order_heat_crossover,
    make_sorted_initializator,
    make_thickness_penalty_cost,
    make_width_penalty_cost,
    scale_penalty_table,
)
from pyevolve.planning.tsp_helper import CROSSOVERS as LIBRARY_CROSSOVERS, DISTANCE_AWARE_CROSSOVERS
from pyevolve.representations import G1DList
from pyevolve.selections.Selectors import GTournamentSelectorAlternative

#: ``--plant-rules`` keys and defaults (the problem: campaigns, heats, warm-up)
PLANT_RULE_DEFAULTS = {"max_weight": 2000, "heat_size": 200, "warmup_length": 5}
#: ``--costs`` keys and defaults (the weights of the cost, see pyevolve/planning/steel/costs.py)
COST_DEFAULTS = {"coffin_violation_penalty": COFFIN_VIOLATION_PENALTY, "roll_change_cost": ROLL_CHANGE_COST,
                 "heat_waste_penalty": HEAT_WASTE_PENALTY, "carbon_change_penalty": None,
                 "thickness_down_factor": THICKNESS_DOWN_FACTOR}
#: settings that may be ``none``
OPTIONAL_SETTINGS = {"warmup_length", "carbon_change_penalty"}
#: ``--ga`` keys and defaults (the search: run length, population, operator rates, the two setups)
GA_DEFAULTS = {"generations": 1000, "population_size": 80, "mutation_rate": 0.5, "sorted_share": 0.2,
               "sorted_crossover_rate": 0.5, "random_crossover_rate": 0.9, "tournament_pool": 3, "heat_mutator": 1,
               "insertion_mutator": 0, "carbon_aware_distances": 1}
#: settings that must be whole numbers
INTEGER_SETTINGS = {"generations", "population_size", "tournament_pool", "warmup_length", "heat_mutator",
                    "insertion_mutator", "carbon_aware_distances"}
SETUPS = ["sorted start", "random start"]


def make_setup(name, ga):
    """Return the GA setup ``name`` (initial population, selection, crossover rate) for the ``--ga`` settings."""
    if name == "sorted start":
        # selector None: the GA default (linear ranking)
        return {"sorted_share": ga["sorted_share"], "selector": None, "tournament_pool": None,
                "crossover_rate": ga["sorted_crossover_rate"]}
    return {"sorted_share": 0.0, "selector": GTournamentSelectorAlternative, "tournament_pool": ga["tournament_pool"],
            "crossover_rate": ga["random_crossover_rate"]}


MODES = ["direct", "order"]
CSV_FIELDS = ["dataset", "slabs", "setup", "mode", "crossover", "seed", "cost", "violations", "splits", "campaigns",
              "heats", "heat_waste", "carbon_changes", "generations", "target_generations", "seconds", "max_minutes",
              "stop_reason", "plant_rules", "costs", "ga", "identify", "sequence"]
#: columns that must be equal in every row of a results file (a resumed run must use the same settings)
SETTING_FIELDS = ["plant_rules", "costs", "ga", "max_minutes"]
DEFAULT_CSV = "steel_crossover_comparison.csv"
HEAT = "heat"  # built per dataset: make_heat_crossover (direct) or make_order_heat_crossover (order)
HEAT_IGX = "heatIGX"  # built per dataset: make_order_heat_crossover with the order distance matrix (order mode only)
#: crossovers that have no direct mode
ORDER_ONLY_CROSSOVERS = {HEAT_IGX}


def _number(text, key):
    if text.lower() == "none" and key in OPTIONAL_SETTINGS:
        return None
    try:
        value = float(text)
    except ValueError:
        raise SystemExit(f"{key}={text!r} is not a number") from None
    if key in INTEGER_SETTINGS and not value.is_integer():
        raise SystemExit(f"{key}={text!r} must be a whole number")
    return int(value) if value.is_integer() else value


def parse_settings(text, defaults, what):
    """Parse ``"key=value key=value"`` (spaces or commas) into ``{**defaults, **given}``; unknown keys are errors."""
    settings = dict(defaults)
    for item in (text or "").replace(",", " ").split():
        key, separator, value = item.partition("=")
        if not separator or key not in defaults:
            raise SystemExit(f"--{what}: {item!r} is not key=value with a key of {list(defaults)}")
        settings[key] = _number(value, key)
    return settings


def format_settings(settings):
    """``{"a": 1, "b": None}`` -> ``"a=1 b=none"``."""
    return " ".join(f"{key}={'none' if value is None else value}" for key, value in settings.items())


def make_model(dataset, plant_rules, costs):
    """Build the campaign model of a dataset for the given ``--plant-rules`` and ``--costs`` settings."""
    rules = CampaignRules(max_weight=plant_rules["max_weight"], heat_size=plant_rules["heat_size"],
                          warmup_length=plant_rules["warmup_length"],
                          coffin_violation_penalty=costs["coffin_violation_penalty"],
                          roll_change_cost=costs["roll_change_cost"], heat_waste_penalty=costs["heat_waste_penalty"],
                          carbon_change_penalty=costs["carbon_change_penalty"])
    thickness_down_table = scale_penalty_table(THICKNESS_UP_PENALTY_TABLE, costs["thickness_down_factor"])
    transition_cost = make_combined_penalty_cost(width=make_width_penalty_cost(outward_factor=1),
                                                 thickness=make_thickness_penalty_cost(down_table=thickness_down_table))
    return SlabCampaignModel(load_steel_orders(dataset), rules, transition_cost=transition_cost)


def no_recombination(genome, **args):
    """Baseline "crossover": the children are copies of the parents."""
    sister = args["mom"].clone()
    brother = args["dad"].clone() if args["count"] == 2 else None
    return sister, brother


CROSSOVERS = {"none": no_recombination, **LIBRARY_CROSSOVERS, HEAT: make_heat_crossover,
              HEAT_IGX: make_order_heat_crossover}


def slab_distance_matrix(model, order_matrix):
    """Slab-to-slab distances for the direct distance-aware crossovers from the order-to-order ``order_matrix`` (rows shared per order)."""  # noqa: E501
    order_of = model.slab_orders.order_of_slab
    order_rows = [[row[order_of[slab]] for slab in range(len(order_of))] for row in order_matrix]
    return [order_rows[order] for order in order_of]


def set_crossover(genome, model, crossover, mode, budget):
    """Set the crossover of ``genome`` for ``mode``: heat crossovers are built for the dataset, the others wrapped by make_order_crossover (order) or used as they are (direct, with the slab distances when distance-aware)."""  # noqa: E501
    slab_orders = model.slab_orders
    if crossover is make_order_heat_crossover:
        genome.crossover.set(make_order_heat_crossover(slab_orders, distance_matrix=budget["order_matrix"]))
    elif crossover is make_heat_crossover and mode == "order":
        genome.crossover.set(make_order_heat_crossover(slab_orders))
    elif crossover is make_heat_crossover:
        genome.crossover.set(make_heat_crossover(slab_orders, heat_size=model.rules.heat_size,
                                                 max_weight=model.rules.max_weight))
    elif mode == "order":
        genome.crossover.set(make_order_crossover(slab_orders, crossover, distance_matrix=budget["order_matrix"]))
    else:
        genome.crossover.set(crossover)
        if budget["slab_matrix"] is not None:
            genome.setParams(distance_matrix_list=budget["slab_matrix"])


def evolve(model, crossover, mode, setup, budget):
    """Run one GA; return ``(CampaignResult, best slab sequence, generations reached, seconds)``.

    ``budget`` holds ``seed``, ``generations``, ``population_size``, ``mutation_rate``, ``max_seconds``, ``heat_mutator`` / ``insertion_mutator`` (0 or 1), ``order_matrix`` (order-to-order distances for the order-mode distance-aware crossovers), ``slab_matrix`` (direct GX/IGX/SCX/CSOX, else None) and ``db_adapter`` (a ``DBAdapters`` instance or None).
    """  # noqa: E501
    slab_orders = model.slab_orders
    random.seed(budget["seed"])
    genome = G1DList.G1DList(len(slab_orders.slabs))
    genome.evaluator.set(model.evaluator)
    genome.initializator.set(make_sorted_initializator(slab_orders, sorted_share=setup["sorted_share"], unit="slab"))
    set_crossover(genome, model, crossover, mode, budget)
    genome.mutator.set(make_block_move_mutator(slab_orders))
    if budget["heat_mutator"]:
        genome.mutator.add(make_heat_mutator(slab_orders, campaign_rules=model.rules))
    if budget["insertion_mutator"]:
        genome.mutator.add(G1DListMutatorInsertion)

    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(budget["generations"])
    ga.setMaxTime(budget["max_seconds"])
    ga.setPopulationSize(budget["population_size"])
    ga.setCrossoverRate(setup["crossover_rate"])
    ga.setMutationRate(budget["mutation_rate"])
    if setup["selector"] is not None:
        ga.selector.set(setup["selector"])
    if setup["tournament_pool"] is not None:
        ga.setSortType(Consts.sortType["raw"])  # the tournament then picks the lowest raw cost
        ga.getPopulation().setParams(tournamentPool=setup["tournament_pool"])
    if budget["db_adapter"] is not None:
        ga.setDBAdapter(budget["db_adapter"])

    start = time.time()
    ga.evolve(freq_stats=0)
    sequence = list(ga.bestIndividual().getInternalList())
    return model.details(sequence), sequence, ga.getCurrentGeneration(), time.time() - start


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


def select_datasets(text):
    """Return the datasets of ``text``: ``"all"`` or names / unique parts of names, separated by spaces or commas."""
    names = sorted(list_steel_datasets(), key=len)
    selected = []
    for choice in text.replace(",", " ").split() or ["all"]:
        for dataset in select(names, choice, "dataset"):
            if dataset not in selected:
                selected.append(dataset)
    return selected


def select_crossovers(text):
    """Return the crossovers of ``text``: ``"all"`` or names / unique parts of names, separated by spaces or commas."""
    selected = []
    for choice in text.replace(",", " ").split() or ["all"]:
        for name in select(list(CROSSOVERS), choice, "crossover"):
            if name not in selected:
                selected.append(name)
    return selected


def combinations(args):
    """Yield the selected ``(dataset, setup, mode, crossover)`` combinations."""
    datasets = select_datasets(args.dataset)
    modes = select(MODES, args.mode, "mode")
    crossovers = select_crossovers(args.crossover)
    setups = select(SETUPS, args.setup, "setup")
    for dataset in datasets:
        for setup_name in setups:
            for mode in modes:
                for name in crossovers:
                    if mode == "direct" and name in ORDER_ONLY_CROSSOVERS:
                        continue
                    yield dataset, setup_name, mode, name


#: (dataset, plant rules, costs, carbon-aware distances) -> [campaign model, order matrix, slab matrix or None], per
#: worker process
_MODELS = {}


def run_task(task):
    """One run (a parallel task, a dict of plain values); returns its CSV row."""
    plant_rules, costs = format_settings(task["plant_rules"]), format_settings(task["costs"])
    ga = task["ga"]
    key = (task["dataset"], plant_rules, costs, ga["carbon_aware_distances"])
    if key not in _MODELS:
        _MODELS.clear()  # keep one dataset in memory per process
        model = make_model(task["dataset"], task["plant_rules"], task["costs"])
        _MODELS[key] = [model, model.distance_matrix(carbon_aware=bool(ga["carbon_aware_distances"])), None]
    model, order_matrix, slab_matrix = _MODELS[key]
    if task["mode"] == "direct" and task["crossover"] in DISTANCE_AWARE_CROSSOVERS and slab_matrix is None:
        slab_matrix = _MODELS[key][2] = slab_distance_matrix(model, order_matrix)
    identify = run_identify(task["mode"], task["crossover"], task["dataset"], task["setup"], task["seed"])
    db_adapter = None
    if task["db_part"]:
        db_adapter = DBAdapters.DBSQLite(dbname=task["db_part"], identify=identify, resetDB=True,
                                         frequency=task["db_frequency"])
    budget = {"seed": task["seed"], "generations": ga["generations"], "population_size": ga["population_size"],
              "mutation_rate": ga["mutation_rate"], "heat_mutator": ga["heat_mutator"],
              "insertion_mutator": ga["insertion_mutator"], "max_seconds": task["max_seconds"],
              "order_matrix": order_matrix, "slab_matrix": slab_matrix, "db_adapter": db_adapter}
    result, sequence, reached, seconds = evolve(model, CROSSOVERS[task["crossover"]], task["mode"],
                                                make_setup(task["setup"], ga), budget)
    return {
        "dataset": task["dataset"], "slabs": len(model.slab_orders.slabs), "setup": task["setup"],
        "mode": task["mode"], "crossover": task["crossover"], "seed": task["seed"], "cost": result.total,
        "violations": result.violations, "splits": result.splits, "campaigns": len(result.campaigns),
        "heats": result.heats, "heat_waste": round(result.heat_waste, 1), "carbon_changes": result.carbon_changes,
        "generations": reached,
        "target_generations": ga["generations"], "seconds": round(seconds, 1), "max_minutes": task["max_minutes"],
        # the only other way a run stops early: the GA checks --max-minutes after every generation
        "stop_reason": "generations" if reached >= ga["generations"] else "time limit",
        "plant_rules": plant_rules,
        "costs": costs, "ga": format_settings(ga), "identify": identify,
        "sequence": " ".join(map(str, sequence)),  # the best slab order, for the coffin figures (--coffin-dir)
    }


def dataset_label(dataset):
    """Short name of a dataset for the report and the DB identify: without the ``slab_data_`` prefix, and ``csp_final_number_of_orders_80_piece_count_per_order_10`` shortened to ``csp_80orders``.

    Datasets are told apart by name, not by slab count: several datasets have the same number of slabs (e.g. the two seeds of each synthetic horizon).
    """  # noqa: E501
    label = dataset[len("slab_data_"):] if dataset.startswith("slab_data_") else dataset
    match = re.fullmatch(r"csp_final_number_of_orders_(\d+)_piece_count_per_order_\d+", label)
    return f"csp_{match.group(1)}orders" if match else label


def run_identify(mode, crossover, dataset, setup, seed):
    """The DB identify of a run, ``"<mode>_<crossover>@<dataset>_<setup>_seed<seed>"`` (:func:`dataset_label`): the ``algorithm@problem`` form that ``pyevolve_graph --cd`` reads, one problem per dataset, setup and seed as in the report."""  # noqa: E501
    return f"{mode}_{crossover}@{dataset_label(dataset)}_{setup.replace(' ', '_')}_seed{seed}"


def merge_databases(target, sources, delete_sources=False):
    """Append the ``statistics`` and ``population`` tables of the SQLite files ``sources`` to ``target``.

    The tables are created in ``target`` when missing.
    Rows of an identify already in ``target`` are replaced, so merging a run again does not duplicate it.
    """
    connection = sqlite3.connect(target)
    try:
        for source in sources:
            connection.execute("attach database ? as source", (source,))
            tables = dict(connection.execute("select name, sql from source.sqlite_master where type = 'table'"))
            for table in (Consts.CDefSQLiteDBTable, Consts.CDefSQLiteDBTablePop):
                if table not in tables:
                    continue
                if connection.execute("select 1 from main.sqlite_master where type = 'table' and name = ?",
                                      (table,)).fetchone() is None:
                    connection.execute(tables[table])  # the source's create statement, in the main database
                connection.execute(f"delete from {table} where identify in (select identify from source.{table})")
                connection.execute(f"insert into {table} select * from source.{table}")
            connection.commit()
            connection.execute("detach database source")
            if delete_sources:
                os.remove(source)
    finally:
        connection.close()


def run(args):
    """Run every selected combination and seed that is not yet in ``--csv`` (in parallel, ``--workers``); return all rows of ``--csv``.

    Every finished run is appended to ``--csv`` at once, so an interrupted comparison resumes where it stopped when started again with the same file (``--fresh`` starts over).
    With ``--db`` every run writes its own database file in a temporary directory next to the target, merged into the target as soon as the run's result arrives (a fresh start replaces the target).
    """  # noqa: E501
    finished = [] if args.fresh else read_finished_rows(args.csv)
    check_settings(finished, args)
    write_csv(args.csv, finished)  # also drops a line cut off by an interruption
    parts = None
    if args.db:
        if not finished and os.path.exists(args.db):
            os.remove(args.db)
        parts = tempfile.TemporaryDirectory(prefix=".steel-db-", dir=os.path.dirname(os.path.abspath(args.db)))
    try:
        _run_tasks(args, {row["identify"] for row in finished}, parts.name if parts else None)
    finally:
        if parts:
            parts.cleanup()
    return read_csv_rows([args.csv])


def make_tasks(args, parts_directory=None):
    """Return the tasks of every selected combination and seed (a tuple holding one dict of plain values each)."""
    tasks = []
    for dataset, setup_name, mode, name in combinations(args):
        for seed in args.seeds:
            db_part = None
            if parts_directory:
                db_part = os.path.join(parts_directory, f"run{len(tasks)}.db")
            tasks.append(({"dataset": dataset, "setup": setup_name, "mode": mode, "crossover": name, "seed": seed,
                           "max_seconds": args.max_minutes * 60, "max_minutes": format_minutes(args.max_minutes),
                           "plant_rules": args.plant_rules, "costs": args.costs, "ga": args.ga, "db_part": db_part,
                           "db_frequency": args.db_frequency},))
    return tasks


def _run_tasks(args, finished, parts_directory):
    tasks = make_tasks(args, parts_directory)
    todo = [task for task in tasks
            if run_identify(task[0]["mode"], task[0]["crossover"], task[0]["dataset"], task[0]["setup"],
                            task[0]["seed"]) not in finished]
    done_before = len(tasks) - len(todo)
    print(f"{len(tasks)} runs selected, {done_before} already in {args.csv}, {len(todo)} to run", flush=True)
    start = time.time()
    with open(args.csv, "a", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        for count, ((task,), row) in enumerate(run_parallel_as_completed(run_task, todo, args.workers), 1):
            writer.writerow(row)
            csv_file.flush()
            if task["db_part"]:
                merge_databases(args.db, [task["db_part"]], delete_sources=True)
            stopped = " (stopped by the time limit)" if row["stop_reason"] == "time limit" else ""
            elapsed = time.time() - start
            left = elapsed / count * (len(todo) - count)
            print(f"[{done_before + count}/{len(tasks)}] {dataset_label(row['dataset'])} ({row['slabs']} slabs), "
                  f"{row['setup']}, {row['mode']} {row['crossover']}, seed {row['seed']}: "
                  f"cost {row['cost']:.0f}, {row['heats']} heats, {row['generations']} generations, "
                  f"{row['seconds']:.0f}s{stopped}; {format_duration(elapsed)} elapsed, ~{format_duration(left)} left",
                  flush=True)


def format_minutes(minutes):
    """``50.0`` -> ``"50"``: the ``--max-minutes`` value as stored in the CSV."""
    return f"{minutes:g}"


def format_duration(seconds):
    """``4000`` -> ``"1h06m"``, ``250`` -> ``"4m10s"``, ``12`` -> ``"12s"``."""
    seconds = round(seconds)
    hours, rest = divmod(seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    if hours:
        return f"{hours}h{minutes:02d}m"
    return f"{minutes}m{seconds:02d}s" if minutes else f"{seconds}s"


def read_finished_rows(path):
    """Return the complete rows of the results file ``path`` (``[]`` if it does not exist), one per run.

    A row cut off by an interruption is dropped, so that run is done again; a file with other columns (written by another version of this example) is an error.
    """  # noqa: E501
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return []
    with open(path, newline="") as csv_file:
        text = csv_file.read()
    if not text.endswith("\n"):
        text = text[:text.rfind("\n") + 1]  # the last line was cut off by an interruption
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames is None:
        return []
    if reader.fieldnames != CSV_FIELDS:
        raise SystemExit(f"{path} has other columns than this version of the example writes, so the runs "
                         "cannot be resumed; use --fresh to start over or another --csv file")
    rows, seen = [], set()
    for row in reader:
        if None in row or None in row.values() or row["identify"] in seen:
            continue  # malformed or a duplicate
        seen.add(row["identify"])
        rows.append(row)
    return rows


def check_settings(rows, args):
    """Stop if the rows of the results file were run with other settings than ``args`` (they are not comparable)."""
    current = {"plant_rules": format_settings(args.plant_rules), "costs": format_settings(args.costs),
               "ga": format_settings(args.ga), "max_minutes": format_minutes(args.max_minutes)}
    differences = [f"{field}: {value!r} in the file, {current[field]!r} now"
                   for field in SETTING_FIELDS for value in sorted({row[field] for row in rows})
                   if value != current[field]]
    if differences:
        raise SystemExit(f"{args.csv} holds runs with other settings ({'; '.join(differences)}); run with the same "
                         "settings to resume, --fresh to start over or another --csv file")


def write_csv(path, rows):
    """Write ``rows`` (with the header) to ``path``, replacing it in one step."""
    temporary = f"{path}.tmp"
    with open(temporary, "w", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temporary, path)


def read_csv_rows(paths):
    rows = []
    for path in paths:
        with open(path, newline="") as csv_file:
            rows.extend(csv.DictReader(csv_file))
    return rows


def summarize(rows):
    """Group the CSV rows by scenario (slabs, dataset, setup) and mode/crossover; return ``{scenario: [stats, ...]}``.

    Scenarios are sorted by slab count, then dataset name; :func:`scenario_name` labels them.

    Every stats dict holds the means over the seeds; the lists are sorted by mean cost (rank 1 first).
    """
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        scenario = (int(row["slabs"]), dataset_label(row["dataset"]), row["setup"])
        groups[scenario][(row["mode"], row["crossover"])].append(row)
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
                "carbon_changes": mean(float(run.get("carbon_changes") or 0) for run in runs),
                "generations": f"{mean(int(run['generations']) for run in runs):.0f} / {runs[0]['target_generations']}",
                "seconds": mean(float(run["seconds"]) for run in runs), "seeds": len(runs),
            })
        stats.sort(key=lambda entry: (entry["mean"], entry["mode"], entry["crossover"]))
        scenarios[scenario] = stats
    return scenarios


def scenario_name(scenario):
    """``(slabs, dataset label, setup)`` -> ``"synthetic_1day_seed1 (500 slabs), sorted start"``."""
    slabs, label, setup = scenario
    return f"{label} ({slabs} slabs), {setup}"


def _label(entry):
    return f"{entry['mode']} {entry['crossover']} {entry['mean']:,.0f}"


def print_podium(scenarios, out=sys.stdout):
    """Print one row per scenario: the three best mode/crossover combinations and the no-crossover baselines."""
    print("\n### Best crossovers per scenario (mean cost over the seeds, lower is better)\n", file=out)
    print("| scenario | 1st | 2nd | 3rd | no crossover (direct / order) |", file=out)
    print("|---|---|---|---|---|", file=out)
    for scenario, stats in scenarios.items():
        podium = [_label(entry) for entry in stats[:3]] + [""] * (3 - min(3, len(stats)))
        baselines = {entry["mode"]: f"{entry['mean']:,.0f}" for entry in stats if entry["crossover"] == "none"}
        baseline = f"{baselines.get('direct', '-')} / {baselines.get('order', '-')}"
        print(f"| {scenario_name(scenario)} | {' | '.join(podium)} | {baseline} |", file=out)


def print_results_table(scenarios, out=sys.stdout):
    """Print every scenario, mode and crossover in one table, ranked by mean cost within each scenario."""
    print("\n### All results (rank within the scenario, means over the seeds)\n", file=out)
    print("| scenario | rank | mode | crossover | mean cost | best cost | violations | splits | heats | waste t "
          "| carbon changes | generations | seconds | seeds |", file=out)
    print("|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|", file=out)
    for scenario, stats in scenarios.items():
        for rank, entry in enumerate(stats, start=1):
            print(f"| {scenario_name(scenario)} | {rank} | {entry['mode']} | {entry['crossover']} "
                  f"| {entry['mean']:.0f} "
                  f"| {entry['best']:.0f} | {entry['violations']:.1f} | {entry['splits']:.1f} | {entry['heats']:.0f} "
                  f"| {entry['waste']:.0f} | {entry['carbon_changes']:.1f} | {entry['generations']} "
                  f"| {entry['seconds']:.0f} | {entry['seeds']} |",
                  file=out)


def print_settings(rows, out=sys.stdout):
    """Print the plant rules, costs and GA settings of the rows (a warning if they differ: not comparable)."""
    settings = sorted({tuple(row.get(key) or "not recorded" for key in ("plant_rules", "costs", "ga")) for row in rows})
    for plant_rules, costs, ga in settings:
        print(f"\n**Plant rules:** `{plant_rules}`  \n**Costs:** `{costs}`  \n**GA:** `{ga}`", file=out)
    if len(settings) > 1:
        print("\n**Warning:** the results were run with different settings; they are not comparable.", file=out)


def cd_comparison(rows, alpha=0.05):
    """Critical difference comparison of the mode + crossover combinations over all scenarios and seeds.

    Every ``(dataset, setup, seed)`` is one problem and every ``"<mode> <crossover>"`` one algorithm, scored by its cost (lower is better).
    Algorithms without a cost on every problem are left out.

    Returns ``(cd_diagram.CDResult, left-out algorithms)``; the result is ``None`` when fewer than two algorithms or problems remain.
    """  # noqa: E501
    table = defaultdict(dict)
    for row in rows:
        problem = f"{dataset_label(row['dataset'])}, {row['setup']}, seed {row['seed']}"
        table[problem][f"{row['mode']} {row['crossover']}"] = float(row["cost"])
    algorithms = {algorithm for scores in table.values() for algorithm in scores}
    complete = sorted(algorithm for algorithm in algorithms if all(algorithm in scores for scores in table.values()))
    left_out = sorted(algorithms - set(complete))
    table = {problem: {algorithm: scores[algorithm] for algorithm in complete} for problem, scores in table.items()}
    try:
        return cd_diagram.compute_cd(table, minimize=True, alpha=alpha), left_out
    except ValueError:
        return None, left_out


def _group_letters(index):
    """0 -> a, 25 -> z, 26 -> aa, ..."""
    letters = ""
    index += 1
    while index:
        index, remainder = divmod(index - 1, 26)
        letters = chr(ord("a") + remainder) + letters
    return letters


def print_cd_comparison(result, left_out, image=None, out=sys.stdout):
    """Print the CD comparison: test results, CD and the average ranks with their groups (markdown)."""
    print("\n### Critical difference comparison over all scenarios\n", file=out)
    if left_out:
        print(f"Left out (no cost on every dataset, setup and seed): {', '.join(left_out)}.\n", file=out)
    if result is None:
        print("Not enough results: the comparison needs at least two mode + crossover combinations and two "
              "dataset / setup / seed problems with a cost for each.", file=out)
        return
    friedman = result.friedman
    print(f"{len(result.average_ranks)} mode + crossover combinations ranked by cost on {len(result.problems)} "
          f"problems (every dataset x GA setup x seed); rank 1 is the lowest cost.  ", file=out)
    print(f"Friedman test: chi2 = {friedman.chi2:.2f}, p = {friedman.chi2_pvalue:.3g}; Iman-Davenport "
          f"F = {friedman.f_statistic:.2f}, p = {friedman.f_pvalue:.3g}.  ", file=out)
    print(f"Nemenyi critical difference (alpha = {result.alpha:g}): **CD = {result.cd:.2f}**: two combinations "
          f"whose average ranks differ by less than the CD are not significantly different.", file=out)
    if friedman.f_pvalue > result.alpha:
        print(f"\n**The Friedman test finds no significant difference (p > {result.alpha:g}),** so the groups below "
              "are not meaningful.", file=out)
    print("\nCombinations sharing a letter are not significantly different; `-`: significantly different from "
          "every other combination.\n", file=out)
    groups_of = defaultdict(list)
    for index, group in enumerate(result.cliques):
        for algorithm in group:
            groups_of[algorithm].append(_group_letters(index))
    print("| rank | mode | crossover | average rank | groups |", file=out)
    print("|---:|---|---|---:|---|", file=out)
    ranked = sorted(result.average_ranks, key=lambda algorithm: (result.average_ranks[algorithm], algorithm))
    for position, algorithm in enumerate(ranked, start=1):
        mode, crossover = algorithm.split(" ", 1)
        print(f"| {position} | {mode} | {crossover} | {result.average_ranks[algorithm]:.2f} "
              f"| {' '.join(groups_of[algorithm]) or '-'} |", file=out)
    if image:
        print(f"\nThe diagram is in `{image}`.", file=out)


def draw_cd_diagram(result, filename):
    """Draw the CD diagram of a ``cd_comparison`` result to ``filename`` (needs matplotlib)."""
    import matplotlib
    matplotlib.use("Agg")
    from pyevolve.graph import graph_cd_diagram

    note = None
    if result.friedman.f_pvalue > result.alpha:
        note = f"Friedman test: no significant difference (p = {result.friedman.f_pvalue:.3g} > {result.alpha:g})"
    with contextlib.redirect_stdout(sys.stderr):  # the report goes to stdout, the "saved" message does not
        graph_cd_diagram(result.average_ranks, result.cd, result.cliques, note, filename)


def _file_part(text):
    """``"sorted start"`` -> ``"sorted_start"`` (safe in file names)."""
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", text)


def draw_coffins(rows, directory, color_by="carbon", y="slab", out=sys.stdout):
    """Draw the coffin figures of the best runs into ``directory`` and print a markdown list of them.

    For every scenario (dataset and GA setup), from the rows that recorded their ``sequence``:

    - ``<dataset>_<setup>_best_campaign.png``: the first campaign of the best run, like the classic coffin figure
    - ``<dataset>_<setup>_best_schedule.png``: every campaign of the best run
    - ``<dataset>_<setup>_crossovers.png``: the best run of every mode + crossover, ranked by cost, each with its campaign with the most coffin violations

    The campaign model is rebuilt from the dataset and the ``plant_rules`` / ``costs`` recorded in the row.
    Returns the written files.
    """  # noqa: E501
    import matplotlib
    matplotlib.use("Agg")
    from pyevolve.planning.steel import campaign_profiles, draw_campaign, draw_comparison, draw_schedule

    print("\n### Coffin shapes of the best runs\n", file=out)
    scenarios = defaultdict(list)
    for row in rows:
        if row.get("sequence"):
            scenarios[(int(row["slabs"]), row["dataset"], row["setup"])].append(row)
    if not scenarios:
        print("No run recorded its slab sequence (CSV files written before the `sequence` column), so there are "
              "no coffin figures.", file=out)
        return []
    os.makedirs(directory, exist_ok=True)
    written = []
    for (_, dataset, setup), runs in sorted(scenarios.items()):
        runs.sort(key=lambda row: (float(row["cost"]), row["mode"], row["crossover"], int(row["seed"])))
        best = runs[0]
        model = make_model(dataset, parse_settings(best["plant_rules"], PLANT_RULE_DEFAULTS, "plant-rules"),
                           parse_settings(best["costs"], COST_DEFAULTS, "costs"))
        name = f"{dataset_label(dataset)}_{_file_part(setup)}"
        label = f"{best['mode']} {best['crossover']}, seed {best['seed']}"
        sequence = [int(slab) for slab in best["sequence"].split()]
        files = {"best_campaign": os.path.join(directory, f"{name}_best_campaign.png"),
                 "best_schedule": os.path.join(directory, f"{name}_best_schedule.png"),
                 "crossovers": os.path.join(directory, f"{name}_crossovers.png")}
        first = campaign_profiles(model, sequence)[0]
        draw_campaign(first, color_by=color_by, y=y, filename=files["best_campaign"],
                      title=f"{dataset_label(dataset)}, {setup}: best run ({label})\ncampaign 1: {len(first.slabs)} "
                            f"slabs, {first.weight:,.0f} t, {first.heats} heats, {first.violations} violations")
        draw_schedule(model, sequence, filename=files["best_schedule"], color_by=color_by, y=y,
                      title=f"{dataset_label(dataset)}, {setup}: best run ({label}), cost {float(best['cost']):,.0f}")
        best_per_combination = {}
        for row in runs:  # sorted by cost: the first row of a combination is its best run
            best_per_combination.setdefault((row["mode"], row["crossover"]), row)
        comparison = [(f"{row['mode']} {row['crossover']} (seed {row['seed']})",
                       [int(slab) for slab in row["sequence"].split()]) for row in best_per_combination.values()]
        draw_comparison(model, comparison, filename=files["crossovers"], campaign="worst", color_by=color_by, y=y,
                        title=f"{dataset_label(dataset)}, {setup}: the best run of every mode + crossover, "
                              "its campaign with the most coffin violations")
        print(f"- {dataset_label(dataset)}, {setup}: `{os.path.basename(files['best_campaign'])}` (first campaign "
              f"of the best run, {label}), `{os.path.basename(files['best_schedule'])}` (all its campaigns), "
              f"`{os.path.basename(files['crossovers'])}` (best run of each of the {len(comparison)} "
              "mode + crossover combinations)", file=out)
        written.extend(files.values())
    print(f"\nLine color: {color_by}; widths are zoomed so the coffin shape shows (the figures give the true "
          "width range).", file=out)
    return written


def print_report(rows, out=sys.stdout, cd_image=None, alpha=0.05):
    """Print the settings, the podium table (best crossovers per scenario), the table of all results and the critical difference comparison (markdown); with ``cd_image`` also draw the CD diagram to that file."""  # noqa: E501
    print_settings(rows, out)
    scenarios = summarize(rows)
    print_podium(scenarios, out)
    print_results_table(scenarios, out)
    result, left_out = cd_comparison(rows, alpha)
    if result is not None and cd_image:
        draw_cd_diagram(result, cd_image)
    else:
        cd_image = None
    print_cd_comparison(result, left_out, cd_image, out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--dataset", default="all",
                        help="dataset names or unique parts of them, separated by spaces or commas (e.g. \"80 200\"), "
                             "or all")
    parser.add_argument("--mode", default="all", help="direct, order or all")
    parser.add_argument("--crossover", default="all",
                        help=f"crossovers of {list(CROSSOVERS)} (or unique parts of the names), separated by spaces "
                             "or commas, or all")
    parser.add_argument("--list-crossovers", action="store_true",
                        help="only print the crossovers selected by --crossover as a JSON list (used by the GitHub "
                             "Actions workflow)")
    parser.add_argument("--setup", default="all", help=f"one of {SETUPS} or all")
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--max-minutes", type=float, default=50, help="time cap per run")
    parser.add_argument("--plant-rules", default="",
                        help=f"key=value pairs, defaults: {format_settings(PLANT_RULE_DEFAULTS)}")
    parser.add_argument("--costs", default="", help=f"key=value pairs, defaults: {format_settings(COST_DEFAULTS)}")
    parser.add_argument("--ga", default="", help=f"key=value pairs, defaults: {format_settings(GA_DEFAULTS)}")
    parser.add_argument("--workers", type=int, help="parallel processes (default: all CPU cores; 1 = sequential)")
    parser.add_argument("--csv", default=DEFAULT_CSV,
                        help=f"results file, one row per run (default {DEFAULT_CSV}); runs already in it are "
                             "skipped, so an interrupted comparison resumes")
    parser.add_argument("--fresh", action="store_true", help="start over: replace --csv (and --db) instead of resuming")
    parser.add_argument("--report", nargs="+", metavar="CSV", help="only print the table of these result files")
    parser.add_argument("--cd-diagram", metavar="FILE",
                        help="also draw the critical difference diagram to this image file, e.g. cd.png or cd.svg "
                             "(needs matplotlib)")
    parser.add_argument("--coffin-dir", metavar="DIR",
                        help="also draw the coffin-shape figures of the best runs into this directory (needs "
                             "matplotlib and CSV rows with the sequence column)")
    parser.add_argument("--coffin-color", default="carbon", choices=COLOR_OPTIONS,
                        help="with --coffin-dir: what the line color shows (default carbon content)")
    parser.add_argument("--coffin-y", default="slab", choices=["slab", "tonnes"],
                        help="with --coffin-dir: one row per slab or row height = slab weight (default slab)")
    parser.add_argument("--db", metavar="FILE",
                        help="record every run with DBAdapters.DBSQLite into this SQLite file (replaced) for the "
                             "pyevolve_graph tool")
    parser.add_argument("--db-frequency", type=int, default=10,
                        help="with --db: write the statistics and population every N generations (default 10)")
    parser.add_argument("--merge-db", nargs="+", metavar="FILE",
                        help="only merge databases: TARGET SOURCE... (appends the runs of the sources to TARGET)")
    parser.add_argument("--alpha", type=float, default=0.05,
                        help="significance level of the critical difference comparison (default 0.05)")
    args = parser.parse_args(argv)
    args.plant_rules = parse_settings(args.plant_rules, PLANT_RULE_DEFAULTS, "plant-rules")
    args.costs = parse_settings(args.costs, COST_DEFAULTS, "costs")
    args.ga = parse_settings(args.ga, GA_DEFAULTS, "ga")

    if not 0 < args.alpha < 1:
        parser.error("--alpha must be between 0 and 1")
    if args.db_frequency < 1:
        parser.error("--db-frequency must be at least 1")

    if args.list_crossovers:
        print(json.dumps(select_crossovers(args.crossover)))
        return

    if args.merge_db:
        if len(args.merge_db) < 2:
            parser.error("--merge-db needs a target and at least one source")
        merge_databases(args.merge_db[0], args.merge_db[1:])
        print(f"merged {len(args.merge_db) - 1} database(s) into {args.merge_db[0]}")
        return

    rows = read_csv_rows(args.report) if args.report else run(args)
    print_report(rows, cd_image=args.cd_diagram, alpha=args.alpha)
    if args.coffin_dir:
        draw_coffins(rows, args.coffin_dir, color_by=args.coffin_color, y=args.coffin_y)


if __name__ == "__main__":
    main()
