"""
Steel crossover comparisons: the runs behind examples 14 and 15.

A comparison runs a GA (:class:`~pyevolve.planning.steel.sequencing.SlabCampaignModel`, slab permutations, ISM on the runs of one order) for every selected dataset, GA setup, mode, crossover and seed, one run per parallel task, and appends every finished run at once to a resumable results CSV (one row per run, :data:`CSV_FIELDS`).

- settings: ``--plant-rules``, ``--costs`` and ``--ga`` as ``key=value`` text (:func:`parse_settings`), the GA setups (:data:`SETUPS`, one sorted start per share, :func:`setup_label`)
- crossovers: :data:`CROSSOVERS` (``none``, every permutation crossover, the heat crossovers), applied directly or wrapped by ``make_order_crossover`` (:data:`MODES`)
- datasets: the bundled ones, the article grid (:func:`article_datasets`) and the external instances (:func:`select_datasets`; one source per file unless ``mixed``)
- runs: :func:`make_tasks`, :func:`run_task` (also the time spent in the crossover, the CPU time, the CPU model and the code version), :func:`run` (resumable, parallel)
- results files: :func:`read_finished_rows`, :func:`read_csv_rows`, :func:`upgrade_row` (older files in the current form), :func:`check_settings`, :func:`write_csv`
- the command line both examples share: :func:`build_parser`, :func:`prepare_args`, :func:`run_or_report`

The report (tables, CD diagrams, comparisons with a control, timings, pairwise tests, coffin figures) is :mod:`~pyevolve.planning.steel.comparison_report`; it needs only the results CSV.
"""  # noqa: E501

import argparse
import csv
import functools
import io
import os
import random
import re
import platform
import sqlite3
import subprocess
import tempfile
import time
from typing import NamedTuple

from pyevolve import Consts, DBAdapters, GSimpleGA, __version__ as pyevolve_version
from pyevolve.planning.parallel import run_parallel_as_completed
from pyevolve.planning.steel import (
    ARTICLE_DATASETS,
    COFFIN_VIOLATION_PENALTY,
    HEAT_WASTE_PENALTY,
    ROLL_CHANGE_COST,
    THICKNESS_DOWN_FACTOR,
    THICKNESS_UP_PENALTY_TABLE,
    EXTERNAL_DATASETS,
    EXTERNAL_INSTANCES,
    CampaignRules,
    ExternalDataError,
    SlabCampaignModel,
    carbon_content_of,
    download_external_dataset,
    wroks_hardness_cost,
    grade_of,
    is_external_instance,
    list_external_instances,
    list_steel_datasets,
    load_external_orders,
    load_steel_orders,
    make_combined_penalty_cost,
    make_heat_crossover,
    make_run_mutator,
    make_order_crossover,
    make_order_heat_crossover,
    make_sorted_initializator,
    make_thickness_penalty_cost,
    make_width_penalty_cost,
    scale_penalty_table,
)
from pyevolve.planning.tsp_helper import PERMUTATION_CROSSOVERS as LIBRARY_CROSSOVERS, DISTANCE_AWARE_CROSSOVERS
from pyevolve.representations import G1DList
from pyevolve.selections.Selectors import GTournamentSelectorAlternative

#: ``--plant-rules`` keys and defaults (the problem: campaigns, heats, warm-up)
PLANT_RULE_DEFAULTS = {"max_weight": 2000, "heat_size": 200, "warmup_length": 5}
#: ``--costs`` keys and defaults (the weights of the cost, see pyevolve/planning/steel/costs.py)
COST_DEFAULTS = {"coffin_violation_penalty": COFFIN_VIOLATION_PENALTY, "roll_change_cost": ROLL_CHANGE_COST,
                 "heat_waste_penalty": HEAT_WASTE_PENALTY, "carbon_change_penalty": None,
                 "thickness_down_factor": THICKNESS_DOWN_FACTOR}
#: settings that may be ``none``
OPTIONAL_SETTINGS = {"warmup_length", "carbon_change_penalty", "sorted_crossover_rate"}
#: settings whose value is a word, with their choices
WORD_SETTINGS = {"selection": ["tournament", "ranking", "split"]}
#: ``--ga`` keys and defaults (the search: run length, population, selection, operator rates).
#: Every GA setup gets the same selection and crossover rate unless ``selection=split``
#: or ``sorted_crossover_rate`` says otherwise;
#: ``split`` is the setting of the v4 and article-2026-12-14 runs (:data:`SPLIT_GA`).
GA_DEFAULTS = {"generations": 1000, "population_size": 80, "mutation_rate": 0.5, "selection": "tournament",
               "tournament_pool": 3, "crossover_rate": 0.9, "sorted_crossover_rate": None,
               "carbon_aware_distances": 1}
#: ``--ga`` settings of the v4 and article-2026-12-14 runs:
#: the sorted start with linear ranking and crossover rate 0.5, the random start with tournament selection
#: and crossover rate 0.9
SPLIT_GA = "selection=split sorted_crossover_rate=0.5"
#: settings that must be whole numbers
INTEGER_SETTINGS = {"generations", "population_size", "tournament_pool", "warmup_length", "carbon_aware_distances"}
SETUPS = ["sorted start", "random start"]
#: ``--sorted-share`` default: the shares of sorted individuals of the sorted start, one GA setup each (v4: 0.2 only)
SORTED_SHARES = [0.2, 0.5, 1.0]
#: the share of the v4 runs, whose rows have no ``sorted_share`` column (it was the ``--ga`` key ``sorted_share``)
V4_SORTED_SHARE = 0.2


def setup_label(setup, sorted_share):
    """The GA setup as written in the ``setup`` column: ``"sorted start 20%"`` (one setup per share), ``"random start"``."""  # noqa: E501
    return f"{setup} {sorted_share * 100:g}%" if setup == "sorted start" else setup


def parse_sorted_shares(items):
    """``["0.2", "0.5,1"]`` -> ``[0.2, 0.5, 1.0]``: the ``--sorted-share`` values, each above 0 and at most 1."""
    shares = []
    for item in " ".join(items).replace(",", " ").split():
        try:
            share = float(item)
        except ValueError:
            raise SystemExit(f"--sorted-share: {item!r} is not a number") from None
        if not 0 < share <= 1:
            raise SystemExit(f"--sorted-share: {item!r} must be above 0 and at most 1")
        if share not in shares:
            shares.append(share)
    if not shares:
        raise SystemExit("--sorted-share: no share given")
    return shares


def make_setup(name, ga, sorted_share=V4_SORTED_SHARE):
    """Return the GA setup ``name`` (initial population, selection, crossover rate) for the ``--ga`` settings.

    ``name`` is ``"random start"`` or a sorted start (``"sorted start"``, ``"sorted start 50%"``), whose share of sorted individuals is ``sorted_share``.
    ``selection=tournament`` (the default) gives every setup tournament selection (``GTournamentSelectorAlternative``, ``tournament_pool``, raw scores), ``ranking`` the GA's default linear ranking; ``split`` gives the sorted start linear ranking and the random start the tournament, as in the v4 and article-2026-12-14 runs.
    The crossover rate is ``crossover_rate``, for a sorted start ``sorted_crossover_rate`` unless that is None.
    """  # noqa: E501
    sorted_start = name.startswith("sorted start")
    selection = ga["selection"]
    if selection == "split":
        selection = "ranking" if sorted_start else "tournament"
    rate = ga["crossover_rate"]
    if sorted_start and ga["sorted_crossover_rate"] is not None:
        rate = ga["sorted_crossover_rate"]
    tournament = selection == "tournament"
    # selector None: the GA default (linear ranking)
    return {"sorted_share": sorted_share if sorted_start else 0.0,
            "selector": GTournamentSelectorAlternative if tournament else None,
            "tournament_pool": ga["tournament_pool"] if tournament else None, "crossover_rate": rate}


MODES = ["direct", "order"]
CSV_FIELDS = ["dataset", "slabs", "setup", "mode", "crossover", "seed", "cost", "violations", "splits", "campaigns",
              "heats", "heat_waste", "carbon_changes", "generations", "target_generations", "seconds", "max_minutes",
              "stop_reason", "plant_rules", "costs", "ga", "identify", "sequence", "data_source", "sorted_share",
              "crossover_seconds", "crossover_calls", "cpu_seconds", "cpu_model", "code_version", "initial_cost"]
#: columns added after the v4 runs, in order; a file may lack a tail of them (:func:`upgrade_row`)
LATER_FIELDS = ["data_source", "sorted_share", "crossover_seconds", "crossover_calls", "cpu_seconds", "cpu_model",
                "code_version", "initial_cost"]
#: columns that must be equal in every row of a results file (a resumed run must use the same settings)
SETTING_FIELDS = ["plant_rules", "costs", "ga", "max_minutes", "data_source"]
DEFAULT_CSV = "steel_crossover_comparison.csv"
#: ``data_source`` of the bundled datasets, also of rows written before the column existed (up to the v4 runs)
BUNDLED_SOURCE = "bundled; heat key carbon_content"
#: ``--dataset`` names of groups of external instances
EXTERNAL_GROUPS = {"wroks": list_external_instances("wroks2026"), "wroks2026": list_external_instances("wroks2026"),
                   "torres2024": [f"torres2024_{letter}" for letter in "ABCD"],
                   "torres2024_small": [f"torres2024_small{number}" for number in range(1, 10)]}
HEAT = "heat"  # built per dataset: make_heat_crossover (direct) or make_order_heat_crossover (order)
HEAT_IGX = "heatIGX"  # built per dataset: the heat crossover of the mode with the distance matrix of the mode
HEAT_CHAIN = "heatChain"  # heatIGX's IGX chain of the rest, but heat's insertion by carbon match
HEAT_INSERT = "heatInsert"  # heat's rest in its sequence in the parent, but heatIGX's insertion by least added distance
#: crossovers that have no direct mode (none since heatIGX got its direct version; kept for the workflows)
ORDER_ONLY_CROSSOVERS = set()


def _number(text, key):
    if key in WORD_SETTINGS:
        if text not in WORD_SETTINGS[key]:
            raise SystemExit(f"{key}={text!r} is not one of {WORD_SETTINGS[key]}")
        return text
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


#: ``--hardness`` choices: the hardness penalty of data with a hardness class (WRoKS-SMC)
HARDNESS_OPTIONS = ["wroks", "none"]


def data_source(dataset, hardness="wroks"):
    """The ``data_source`` CSV value of a dataset: where it comes from, the heat key and for WRoKS-SMC the ``--hardness`` option and the weight used (rows of different sources are never mixed)."""  # noqa: E501
    if not is_external_instance(dataset):
        return BUNDLED_SOURCE
    source = EXTERNAL_DATASETS[EXTERNAL_INSTANCES[dataset].dataset]
    head = f"{source.name} ({source.repository} at {source.commit}); heat key grade"
    if source.name == "wroks2026":
        return f"{head}; hardness {hardness}; weight slab"
    return f"{head}; no hardness penalty"


def hardness_option(row):
    """The ``--hardness`` option of a results row, read back from its ``data_source``."""
    return "none" if "; hardness none" in (row.get("data_source") or "") else "wroks"


def load_orders(dataset):
    """The orders of a bundled or an external dataset (external ones from the cache, downloaded if needed)."""
    return load_external_orders(dataset) if is_external_instance(dataset) else load_steel_orders(dataset)


def make_model(dataset, plant_rules, costs, hardness="wroks"):
    """Build the campaign model of a dataset for the given ``--plant-rules`` and ``--costs`` settings.

    Data without a carbon content (the external datasets) gets the ``grade`` label as heat key (``grade_of``); the hardness penalty, estimated from carbon for the bundled data, is then left out, except for data with a hardness class (WRoKS-SMC) with ``hardness="wroks"``: the plant's own hardness points on the class jump (``wroks_hardness_cost``).
    """  # noqa: E501
    rules = CampaignRules(max_weight=plant_rules["max_weight"], heat_size=plant_rules["heat_size"],
                          warmup_length=plant_rules["warmup_length"],
                          coffin_violation_penalty=costs["coffin_violation_penalty"],
                          roll_change_cost=costs["roll_change_cost"], heat_waste_penalty=costs["heat_waste_penalty"],
                          carbon_change_penalty=costs["carbon_change_penalty"])
    thickness_down_table = scale_penalty_table(THICKNESS_UP_PENALTY_TABLE, costs["thickness_down_factor"])
    slab_orders = load_orders(dataset)
    has_carbon = all("carbon_content" in slab for slab in slab_orders.slabs)
    parts = {"width": make_width_penalty_cost(outward_factor=1),
             "thickness": make_thickness_penalty_cost(down_table=thickness_down_table)}
    weights = None
    if not has_carbon:
        if hardness == "wroks" and all("hardness_class" in slab for slab in slab_orders.slabs):
            parts["hardness"] = wroks_hardness_cost()
        else:
            weights = {"hardness": 0}
    transition_cost = make_combined_penalty_cost(**parts, weights=weights)
    return SlabCampaignModel(slab_orders, rules, transition_cost=transition_cost,
                             grade=carbon_content_of if has_carbon else grade_of)


def no_recombination(genome, **args):
    """Baseline "crossover": the children are copies of the parents."""
    sister = args["mom"].clone()
    brother = args["dad"].clone() if args["count"] == 2 else None
    return sister, brother


class HeatVariant(NamedTuple):
    """A heat crossover of example 14: the ``rest_sequence`` and ``insertion`` of make_heat_crossover / make_order_heat_crossover."""  # noqa: E501

    rest_sequence: str
    insertion: str


#: the heat crossovers, built per dataset and mode (the ablation of heatIGX: heatChain and heatInsert change one step)
HEAT_VARIANTS = {HEAT: HeatVariant("parent", "carbon"), HEAT_IGX: HeatVariant("igx", "distance"),
                 HEAT_CHAIN: HeatVariant("igx", "carbon"), HEAT_INSERT: HeatVariant("parent", "distance")}
CROSSOVERS = {"none": no_recombination, **LIBRARY_CROSSOVERS, **HEAT_VARIANTS}
#: crossovers that get the distance matrix of their mode (direct: slab-to-slab, order: order-to-order)
DISTANCE_CROSSOVERS = set(DISTANCE_AWARE_CROSSOVERS) | {HEAT_IGX, HEAT_CHAIN, HEAT_INSERT}
#: the crossovers of the article comparison (``--crossover article``, the default):
#: the no-crossover baseline, the heat crossover and the 9 crossovers of GA studies of hot rolling mills
ARTICLE_CROSSOVERS = ["none", HEAT, "PMX", "OX", "CutCrossfill", "TPX", "POS", "CX", "OX2", "MPX", "EPMX"]
#: the name of the comparison of 2026-12-14 (example 15):
#: its datasets (``--dataset``, :func:`literature_datasets`)
#: and its crossovers (``--crossover``, the same as ``article``)
ARTICLE_2026_12_14 = "article-2026-12-14"
#: ``--crossover`` names of groups of crossovers
CROSSOVER_GROUPS = {"article": ARTICLE_CROSSOVERS, ARTICLE_2026_12_14: ARTICLE_CROSSOVERS}


def slab_distance_matrix(model, order_matrix):
    """Slab-to-slab distances for the direct distance-aware crossovers from the order-to-order ``order_matrix`` (rows shared per order)."""  # noqa: E501
    order_of = model.slab_orders.order_of_slab
    order_rows = [[row[order_of[slab]] for slab in range(len(order_of))] for row in order_matrix]
    return [order_rows[order] for order in order_of]


def set_crossover(genome, model, crossover, mode, budget):
    """Set the crossover of ``genome`` for ``mode``: heat crossovers (a :class:`HeatVariant`) are built for the dataset (make_order_heat_crossover with the order distances in order mode, make_heat_crossover with the slab distances in direct mode; heat gets no distances), the others wrapped by make_order_crossover (order) or used as they are (direct, with the slab distances when distance-aware)."""  # noqa: E501
    slab_orders = model.slab_orders
    if isinstance(crossover, HeatVariant):
        variant = crossover._asdict()
        if mode == "order":
            matrix = None if crossover == HEAT_VARIANTS[HEAT] else budget["order_matrix"]
            genome.crossover.set(make_order_heat_crossover(slab_orders, grade=model.grade, distance_matrix=matrix,
                                                           **variant))
        else:
            genome.crossover.set(make_heat_crossover(slab_orders, heat_size=model.rules.heat_size, grade=model.grade,
                                                     max_weight=model.rules.max_weight,
                                                     distance_matrix=budget["slab_matrix"], **variant))
    elif mode == "order":
        genome.crossover.set(make_order_crossover(slab_orders, crossover, distance_matrix=budget["order_matrix"]))
    else:
        genome.crossover.set(crossover)
        if budget["slab_matrix"] is not None:
            genome.setParams(distance_matrix_list=budget["slab_matrix"])


def timed_crossover(function, timer):
    """Wrap the crossover ``function``: every call adds its duration to ``timer["seconds"]`` and 1 to ``timer["calls"]`` (``time.perf_counter``, no random numbers, so the runs stay identical)."""  # noqa: E501
    def crossover(genome, **args):
        start = time.perf_counter()
        children = function(genome, **args)
        timer["seconds"] += time.perf_counter() - start
        timer["calls"] += 1
        return children
    return crossover


@functools.lru_cache(maxsize=None)
def cpu_model():
    """The CPU of this machine (``model name`` of ``/proc/cpuinfo``, else ``platform.processor()``), for the ``cpu_model`` column."""  # noqa: E501
    try:
        with open("/proc/cpuinfo") as cpuinfo:
            for line in cpuinfo:
                if line.startswith("model name"):
                    return line.partition(":")[2].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine() or "unknown"


@functools.lru_cache(maxsize=None)
def code_version():
    """The code that made a run, for the ``code_version`` column: ``"pyevolve <version>, <git describe> <commit>"`` (e.g. ``pyevolve 0.8, steel-article-v5 01af849...``; ``-dirty`` marks uncommitted changes), or the commit of ``GITHUB_SHA`` without git."""  # noqa: E501
    folder = os.path.dirname(os.path.abspath(__file__))
    try:
        def git(*arguments):
            return subprocess.run(["git", *arguments], cwd=folder, capture_output=True, text=True, check=True,
                                  timeout=30).stdout.strip()
        described = git("describe", "--tags", "--always", "--dirty")
        commit = git("rev-parse", "HEAD")
        return f"pyevolve {pyevolve_version}, {described} {commit}"
    except (OSError, subprocess.SubprocessError):
        return f"pyevolve {pyevolve_version}, {os.environ.get('GITHUB_SHA', 'commit unknown')}"


def evolve(model, crossover, mode, setup, budget):
    """Run one GA; return ``(CampaignResult, best slab sequence, generations reached, seconds, timing)``, ``timing`` = ``{"seconds": time in the crossover, "calls": crossover calls, "cpu_seconds": CPU time of the run, "initial_cost": the lowest cost in the initial population}``.

    ``budget`` holds ``seed``, ``generations``, ``population_size``, ``mutation_rate``, ``max_seconds``, ``order_matrix`` (order-to-order distances for the order-mode distance-aware crossovers), ``slab_matrix`` (direct GX/IGX/SCX/CSOX, else None) and ``db_adapter`` (a ``DBAdapters`` instance or None).
    """  # noqa: E501
    slab_orders = model.slab_orders
    random.seed(budget["seed"])
    genome = G1DList.G1DList(len(slab_orders.slabs))
    genome.evaluator.set(model.evaluator)
    genome.initializator.set(make_sorted_initializator(slab_orders, sorted_share=setup["sorted_share"], unit="slab",
                                                       group=model.grade))
    set_crossover(genome, model, crossover, mode, budget)
    timing = {"seconds": 0.0, "calls": 0}
    genome.crossover.set(timed_crossover(genome.crossover[0], timing))
    genome.mutator.set(make_run_mutator(slab_orders))  # ISM on the runs of one order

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

    def record_initial_cost(engine):
        # called before every generation, first with the evaluated initial population (draws no random numbers)
        if "initial_cost" not in timing:
            timing["initial_cost"] = min(individual.score for individual in engine.getPopulation())
        return False

    ga.stepCallback.set(record_initial_cost)
    start, cpu_start = time.time(), time.process_time()
    ga.evolve(freq_stats=0)
    timing["cpu_seconds"] = time.process_time() - cpu_start
    sequence = list(ga.bestIndividual().getInternalList())
    return model.details(sequence), sequence, ga.getCurrentGeneration(), time.time() - start, timing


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


def article_datasets():
    """The datasets of the article comparison (``--dataset article``): the generator's ``ARTICLE_DATASETS`` grid and the two ``slab_data_csp_final_*`` datasets."""  # noqa: E501
    return list(ARTICLE_DATASETS) + sorted(name for name in list_steel_datasets() if name.startswith("slab_data_csp_"))


def literature_datasets():
    """The 27 datasets of the literature comparison (example 15, ``--dataset article-2026-12-14``), balanced over the sources.

    - 12 generated datasets: one per design cell of the generator, 1 and 2 days x 5, 10 or continuous carbon levels x 50-400 t or 250-350 t orders, generator seed 1 of each (the 7-day datasets left out)
    - the 2 csp datasets
    - the 4 instances A-D of Torres et al. (2024), downloaded (the small instances left out)
    - the 9 WRoKS-SMC instances of Wu et al. (2026), downloaded
    """  # noqa: E501
    generated = [name for name in ARTICLE_DATASETS if name.endswith("_seed1") and "_7day_" not in name]
    csp = sorted(name for name in list_steel_datasets() if name.startswith("slab_data_csp_"))
    return generated + csp + EXTERNAL_GROUPS["torres2024"] + EXTERNAL_GROUPS["wroks2026"]


#: plant rules of the literature comparison per heat size (``--heat-size``): 150 t heats in 1950 t campaigns (13 whole
#: heats, as 2000 t would always end a full campaign with a partial heat), 200 t and 250 t heats in 2000 t campaigns
LITERATURE_PLANT_RULES = {150: {"max_weight": 1950, "heat_size": 150, "warmup_length": 5},
                          200: {"max_weight": 2000, "heat_size": 200, "warmup_length": 5},
                          250: {"max_weight": 2000, "heat_size": 250, "warmup_length": 5}}


def _datasets_of(choice, names):
    """The datasets of one ``--dataset`` choice: a group (``article``, ``torres2024``, ``torres2024_small``), an external instance (a name or unique part of one starting with ``torres``) or a bundled dataset."""  # noqa: E501
    if choice == "article":
        return article_datasets()
    if choice == ARTICLE_2026_12_14:
        return literature_datasets()
    if choice in EXTERNAL_GROUPS:
        return EXTERNAL_GROUPS[choice]
    if choice.startswith(("torres", "wroks")):
        return select(list_external_instances(), choice, "dataset")
    return select(names, choice, "dataset")


def select_datasets(text, mixed=False):
    """Return the datasets of ``text``: ``"all"`` (every bundled dataset), ``"article"`` (:func:`article_datasets`), ``"article-2026-12-14"`` (:func:`literature_datasets`, mixed sources), ``"torres2024"`` (the external instances A-D of Torres et al. 2024), ``"torres2024_small"`` (their small1-9) or names / unique parts of names, separated by spaces or commas.

    External and bundled datasets cannot be selected together (their results go to separate files), unless ``mixed`` (example 15: every row keeps its source, and the comparisons rank the crossovers within each dataset).
    """  # noqa: E501
    names = sorted(list_steel_datasets(), key=len)
    selected = []
    for choice in text.replace(",", " ").split() or ["all"]:
        for dataset in _datasets_of(choice, names):
            if dataset not in selected:
                selected.append(dataset)
    sources = {data_source(dataset) for dataset in selected}
    if len(sources) > 1 and not mixed:
        raise SystemExit(f"--dataset {text!r} mixes datasets of different sources ({'; '.join(sorted(sources))}); "
                         "their costs are not comparable, so run them into separate results files")
    return selected


def default_csv(datasets):
    """The default ``--csv``: :data:`DEFAULT_CSV`, or ``steel_crossover_comparison_<source>.csv`` for external datasets (never merged with the bundled results)."""  # noqa: E501
    external = sorted({EXTERNAL_INSTANCES[dataset][0] for dataset in datasets if is_external_instance(dataset)})
    if external:
        return f"steel_crossover_comparison_{'_'.join(external)}.csv"
    return DEFAULT_CSV


def download_datasets(datasets):
    """Download (or check in the cache) the external datasets among ``datasets`` once, before the parallel runs."""
    for name in sorted({EXTERNAL_INSTANCES[dataset][0] for dataset in datasets if is_external_instance(dataset)}):
        try:
            folder = download_external_dataset(name)
        except ExternalDataError as error:
            raise SystemExit(str(error)) from None
        print(f"external dataset {name}: files checked in {folder}", flush=True)


def select_crossovers(text):
    """Return the crossovers of ``text``: ``"all"``, a group of :data:`CROSSOVER_GROUPS` (``"article"`` or ``"article-2026-12-14"``: :data:`ARTICLE_CROSSOVERS`) or names / unique parts of names, separated by spaces or commas."""  # noqa: E501
    selected = []
    for choice in text.replace(",", " ").split() or ["article"]:
        for name in CROSSOVER_GROUPS.get(choice) or select(list(CROSSOVERS), choice, "crossover"):
            if name not in selected:
                selected.append(name)
    return selected


def selected_setups(args):
    """The selected GA setups as ``[(setup label, sorted share), ...]``: a sorted start per ``--sorted-share`` value, the random start with share 0."""  # noqa: E501
    shares = getattr(args, "sorted_share", None) or SORTED_SHARES
    setups = []
    for setup in select(SETUPS, args.setup, "setup"):
        if setup == "sorted start":
            setups.extend((setup_label(setup, share), share) for share in shares)
        else:
            setups.append((setup, 0.0))
    return setups


def selected_datasets(args):
    """The datasets of ``args``: ``args.datasets`` if set (example 15), else ``--dataset`` (:func:`select_datasets`)."""
    return getattr(args, "datasets", None) or select_datasets(args.dataset, getattr(args, "mixed_sources", False))


def combinations(args):
    """Yield the selected ``(dataset, setup label, sorted share, mode, crossover)`` combinations."""
    datasets = selected_datasets(args)
    modes = select(MODES, args.mode, "mode")
    crossovers = select_crossovers(args.crossover)
    setups = selected_setups(args)
    for dataset in datasets:
        for setup_name, share in setups:
            for mode in modes:
                for name in crossovers:
                    if mode == "direct" and name in ORDER_ONLY_CROSSOVERS:
                        continue
                    yield dataset, setup_name, share, mode, name


#: (dataset, plant rules, costs, carbon-aware distances) -> [campaign model, order matrix, slab matrix or None], per
#: worker process
_MODELS = {}


def run_task(task):
    """One run (a parallel task, a dict of plain values); returns its CSV row."""
    plant_rules, costs = format_settings(task["plant_rules"]), format_settings(task["costs"])
    ga = task["ga"]
    hardness = task.get("hardness", "wroks")
    key = (task["dataset"], plant_rules, costs, ga["carbon_aware_distances"], hardness)
    if key not in _MODELS:
        _MODELS.clear()  # keep one dataset in memory per process
        model = make_model(task["dataset"], task["plant_rules"], task["costs"], hardness)
        _MODELS[key] = [model, model.distance_matrix(carbon_aware=bool(ga["carbon_aware_distances"])), None]
    model, order_matrix, slab_matrix = _MODELS[key]
    if task["mode"] == "direct" and task["crossover"] in DISTANCE_CROSSOVERS and slab_matrix is None:
        slab_matrix = _MODELS[key][2] = slab_distance_matrix(model, order_matrix)
    identify = run_identify(task["mode"], task["crossover"], task["dataset"], task["setup"], task["seed"])
    if task["mode"] == "direct" and task["crossover"] not in DISTANCE_CROSSOVERS:
        slab_matrix = None
    db_adapter = None
    if task["db_part"]:
        db_adapter = DBAdapters.DBSQLite(dbname=task["db_part"], identify=identify, resetDB=True,
                                         frequency=task["db_frequency"])
    budget = {"seed": task["seed"], "generations": ga["generations"], "population_size": ga["population_size"],
              "mutation_rate": ga["mutation_rate"], "max_seconds": task["max_seconds"],
              "order_matrix": order_matrix, "slab_matrix": slab_matrix, "db_adapter": db_adapter}
    result, sequence, reached, seconds, timing = evolve(model, CROSSOVERS[task["crossover"]], task["mode"],
                                                make_setup(task["setup"], ga, task["sorted_share"]), budget)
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
        "data_source": data_source(task["dataset"], hardness),
        "sorted_share": f"{task['sorted_share']:g}",
        "crossover_seconds": round(timing["seconds"], 3), "crossover_calls": timing["calls"],
        "cpu_seconds": round(timing["cpu_seconds"], 3), "cpu_model": cpu_model(), "code_version": code_version(),
        # the start without the GA: the best of the initial population (for a sorted start, of its sorted sequences)
        "initial_cost": timing["initial_cost"],
    }


def dataset_label(dataset):
    """Short name of a dataset for the report and the DB identify: without the ``slab_data_`` prefix, and ``csp_final_number_of_orders_80_piece_count_per_order_10`` shortened to ``csp_80orders``.

    Datasets are told apart by name, not by slab count: several datasets have the same number of slabs (e.g. the two seeds of each synthetic horizon).
    """  # noqa: E501
    label = dataset[len("slab_data_"):] if dataset.startswith("slab_data_") else dataset
    match = re.fullmatch(r"csp_final_number_of_orders_(\d+)_piece_count_per_order_\d+", label)
    return f"csp_{match.group(1)}orders" if match else label


def run_identify(mode, crossover, dataset, setup, seed):
    """The DB identify of a run, ``"<setup>_<mode>_<crossover>@<dataset>#<seed>"`` (:func:`dataset_label`, ``%`` as ``pct``), e.g. ``sorted_start_20pct_direct_heat@csp_80orders#1``.

    It is the ``algorithm@problem#run`` form that ``pyevolve_graph --cd`` reads: one problem per dataset (the seeds are runs, averaged per dataset) and one algorithm per GA setup, mode and crossover, like the report's overall CD comparison.
    """  # noqa: E501
    return f"{setup.replace(' ', '_').replace('%', 'pct')}_{mode}_{crossover}@{dataset_label(dataset)}#{seed}"


def run_key(row):
    """What identifies a run in a results file: ``(dataset, setup, mode, crossover, seed)`` (a row or a task)."""
    return (row["dataset"], row["setup"], row["mode"], row["crossover"], str(row["seed"]))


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
    datasets = selected_datasets(args)
    # None: the sources are mixed (example 15) and data_source describes each row instead of being a setting
    args.data_source = None if getattr(args, "mixed_sources", False) else data_source(datasets[0],
                                                                                    getattr(args, "hardness", "wroks"))
    finished = [] if args.fresh else read_finished_rows(args.csv)
    check_settings(finished, args)
    download_datasets(datasets)
    write_csv(args.csv, finished)  # also drops a line cut off by an interruption
    parts = None
    if args.db:
        if not finished and os.path.exists(args.db):
            os.remove(args.db)
        parts = tempfile.TemporaryDirectory(prefix=".steel-db-", dir=os.path.dirname(os.path.abspath(args.db)))
    try:
        _run_tasks(args, {run_key(row) for row in finished}, parts.name if parts else None)
    finally:
        if parts:
            parts.cleanup()
    return read_csv_rows([args.csv])


def make_tasks(args, parts_directory=None):
    """Return the tasks of every selected combination and seed (a tuple holding one dict of plain values each).

    With ``args.shard = (k, n)`` only every ``n``-th task from the ``k``-th on (1-based): the ``n`` shards split the runs into parts of nearly equal size and mixed datasets and crossovers, for parallel jobs.
    """  # noqa: E501
    tasks = []
    for dataset, setup_name, share, mode, name in combinations(args):
        for seed in args.seeds:
            tasks.append({"dataset": dataset, "setup": setup_name, "sorted_share": share, "mode": mode,
                          "crossover": name, "seed": seed,
                          "max_seconds": None if args.max_minutes is None else args.max_minutes * 60,
                          "max_minutes": format_minutes(args.max_minutes), "plant_rules": args.plant_rules,
                          "costs": args.costs, "ga": args.ga, "db_part": None, "db_frequency": args.db_frequency,
                          "hardness": getattr(args, "hardness", "wroks")})
    shard, shards = getattr(args, "shard", None) or (1, 1)
    tasks = tasks[shard - 1::shards]
    if parts_directory:
        for number, task in enumerate(tasks):
            task["db_part"] = os.path.join(parts_directory, f"run{number}.db")
    return [(task,) for task in tasks]


def _run_tasks(args, finished, parts_directory):
    tasks = make_tasks(args, parts_directory)
    todo = [task for task in tasks if run_key(task[0]) not in finished]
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
    """``50.0`` -> ``"50"``, ``None`` -> ``"none"``: the ``--max-minutes`` value as stored in the CSV."""
    return "none" if minutes is None else f"{minutes:g}"


def parse_minutes(text):
    """``--max-minutes``: a positive number, or ``none`` / ``0`` for no time limit (``None``)."""
    if text.lower() == "none":
        return None
    try:
        minutes = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a number or none") from None
    if minutes < 0:
        raise argparse.ArgumentTypeError("must not be negative")
    return minutes or None


def parse_seeds(items):
    """``["1-3", "7"]`` -> ``[1, 2, 3, 7]``: seeds and ranges of seeds (``--seeds``), separated by spaces or commas."""
    seeds = []
    for item in " ".join(items).replace(",", " ").split():
        first, separator, last = item.partition("-")
        try:
            values = range(int(first), int(last) + 1) if separator else [int(first)]
        except ValueError:
            raise SystemExit(f"--seeds: {item!r} is not a seed or a range like 1-10") from None
        if not values:
            raise SystemExit(f"--seeds: the range {item!r} is empty")
        seeds.extend(seed for seed in values if seed not in seeds)
    if not seeds:
        raise SystemExit("--seeds: no seed given")
    return seeds


def parse_shard(text):
    """``"3/200"`` -> ``(3, 200)`` (``--shard``)."""
    shard, separator, shards = text.partition("/")
    try:
        shard, shards = int(shard), int(shards)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not K/N") from None
    if not separator or not 1 <= shard <= shards:
        raise argparse.ArgumentTypeError(f"{text!r}: need K/N with 1 <= K <= N")
    return shard, shards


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
    A file without some of the last columns :data:`LATER_FIELDS` (written before they existed, e.g. the v4 runs) is read in the current form (:func:`upgrade_row`).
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
    if reader.fieldnames not in [CSV_FIELDS[:len(CSV_FIELDS) - missing] for missing in range(len(LATER_FIELDS) + 1)]:
        raise SystemExit(f"{path} has other columns than this version of the example writes, so the runs "
                         "cannot be resumed; use --fresh to start over or another --csv file")
    rows, seen = [], set()
    for row in reader:
        if None in row or None in row.values():
            continue  # malformed
        row = upgrade_row(row)
        if run_key(row) in seen:
            continue  # a duplicate
        seen.add(run_key(row))
        rows.append(row)
    return rows


def upgrade_row(row):
    """A row of an older results file in the current form (rows of the current form are returned unchanged).

    - no ``data_source`` (written before it existed, e.g. the v4 runs): the bundled datasets, :data:`BUNDLED_SOURCE`
    - no ``sorted_share`` (up to v4, the share was the ``--ga`` key ``sorted_share``): the key leaves the ``ga`` column for the ``sorted_share`` column, the random start gets 0 and the sorted start's ``setup`` its share (``"sorted start 20%"``), so the v4 runs resume and compare as the 20% setup
    - no timing columns, ``code_version`` or ``initial_cost``: empty (not recorded)
    - ``ga`` with ``random_crossover_rate`` (up to article-2026-12-14): the same settings in the current keys, ``selection=split`` (:func:`upgrade_ga`)
    """  # noqa: E501
    if all(field in row for field in LATER_FIELDS) and row["sorted_share"] not in (None, ""):
        return row
    row = dict(row)
    for field in LATER_FIELDS[2:]:
        row.setdefault(field, "")
    row["ga"] = upgrade_ga(row.get("ga") or "")
    if row.get("sorted_share") not in (None, ""):
        return row
    row["data_source"] = row.get("data_source") or BUNDLED_SOURCE
    items = (row.get("ga") or "").split()
    share = next((float(item.partition("=")[2]) for item in items if item.startswith("sorted_share=")),
                 V4_SORTED_SHARE)
    row["ga"] = " ".join(item for item in items if not item.startswith("sorted_share="))
    if row["setup"] == "sorted start":
        row["setup"] = setup_label("sorted start", share)
    else:
        share = 0.0
    row["sorted_share"] = f"{share:g}"
    return row


def upgrade_ga(text):
    """The ``ga`` column of a run up to article-2026-12-14 in the current keys (other text is returned unchanged).

    Those runs had ``sorted_crossover_rate`` (sorted start, linear ranking) and ``random_crossover_rate`` (random start, tournament): ``selection=split``, ``crossover_rate`` = the random start's rate, ``sorted_crossover_rate`` kept.
    """  # noqa: E501
    settings = dict(item.partition("=")[::2] for item in text.split())
    if "random_crossover_rate" not in settings:
        return text
    settings["crossover_rate"] = settings.pop("random_crossover_rate")
    settings["selection"] = "split"
    order = list(GA_DEFAULTS) + [key for key in settings if key not in GA_DEFAULTS]
    return " ".join(f"{key}={settings[key]}" for key in order if key in settings)


def check_settings(rows, args):
    """Stop if the rows of the results file were run with other settings than ``args`` (they are not comparable).

    With mixed sources (``args.data_source`` None, example 15) the source is checked per dataset instead.
    """
    current = {"plant_rules": format_settings(args.plant_rules), "costs": format_settings(args.costs),
               "ga": format_settings(args.ga), "max_minutes": format_minutes(args.max_minutes),
               "data_source": getattr(args, "data_source", BUNDLED_SOURCE)}
    fields = [field for field in SETTING_FIELDS if field != "data_source" or current[field] is not None]
    differences = [f"{field}: {value!r} in the file, {current[field]!r} now"
                   for field in fields for value in sorted({row.get(field) or BUNDLED_SOURCE for row in rows})
                   if value != current[field]]
    if current["data_source"] is None:  # mixed sources: every dataset keeps its own source
        hardness = getattr(args, "hardness", "wroks")
        expected = {dataset: data_source(dataset, hardness) for dataset in {row["dataset"] for row in rows}}
        differences += sorted({f"data_source of {dataset_label(row['dataset'])}: {row.get('data_source')!r} in the "
                               f"file, {expected[row['dataset']]!r} now" for row in rows
                               if (row.get("data_source") or BUNDLED_SOURCE) != expected[row["dataset"]]})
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
    """The rows of the results files ``paths``, older ones in the current form (:func:`upgrade_row`)."""
    rows = []
    for path in paths:
        with open(path, newline="") as csv_file:
            rows.extend(upgrade_row(row) for row in csv.DictReader(csv_file))
    return rows


