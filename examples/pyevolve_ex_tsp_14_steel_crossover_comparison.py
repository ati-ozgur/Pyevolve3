"""
Steel slab sequencing: compare all permutation crossovers, applied directly and wrapped by make_order_crossover

Same problem as `pyevolve_ex_tsp_13_steel_slab_campaigns.py` (a permutation of slabs scored by `SlabCampaignModel`: rolling campaigns, coffin shape, 5-slab warm-up), plus heats (200 t heats of one carbon content cut off the slab sequence by `split_into_heats`; unused tonnes are penalized and every carbon change inside a campaign costs one full heat of waste, so every crossover is scored on the same objective including heats), on **both** steel datasets.

Two text options set the problem, as space-separated ``key=value`` pairs (keys left out keep their default):

- ``--plant-rules``: ``max_weight`` (campaign tonnes, 2000), ``heat_size`` (tonnes per heat, 200), ``warmup_length`` (slabs that may widen at a campaign's start, 5; ``none`` = unlimited)
- ``--costs``: ``coffin_violation_penalty``, ``roll_change_cost``, ``heat_waste_penalty`` (defaults: the constants of `pyevolve/planning/steel/costs.py`), ``carbon_change_penalty`` (per carbon change between heats; ``none``, the default, = one full heat of waste: ``heat_size x heat_waste_penalty``) and ``thickness_down_factor`` (thinner-next penalty relative to thicker-next, ``THICKNESS_DOWN_FACTOR``)

Every CSV row records both settings, and the report shows them.
Every crossover of `pyevolve.planning.PERMUTATION_CROSSOVERS` (PMX, OX, OX2, CX, CX1, POS, MPX, ERX, EPMX, GX, IGX, SCX, CutCrossfill, OX6, HX, SRX, PropMC, TPX, CSOX, CSRX, ICX, CX2, UPMX, PPX, UPPX, PBX, DPX, GSX, UHX, EAX, GPX2) and the `none` baseline (children are copies of the parents) is run in two modes:

- **direct**: the standard TSP crossover on the slab permutation; it may split orders anywhere
- **order**: the same crossover wrapped by `make_order_crossover`, recombining the parents' order sequences; the children keep every order as one block

The heat-aware crossover `heat` runs in both modes too:

- **direct heat** (`make_heat_crossover` with the campaign tonnage): copies a run of complete heats (cut at roll changes like the evaluator) from one parent and inserts it where the carbon content matches; it splits orders
- **order heat** (`make_order_heat_crossover`): copies a run of whole carbon runs (consecutive orders of one carbon content) of one parent's order sequence and inserts it where the carbon content matches, preferring places where the width does not widen; orders stay whole

`heatIGX` is the heat crossover of the mode with the distance matrix below: in order mode `make_order_heat_crossover(..., distance_matrix=...)` copies a run of carbon runs the same way, but chains the other orders like IGX (nearest neighbour in either parent) and inserts the run where it adds the least distance, instead of keeping their sequence in the other parent; in direct mode `make_heat_crossover(..., distance_matrix=...)` does the same with slabs: it copies a run of complete heats, chains the other slabs like IGX and inserts the heats at the heat boundary where they add the least distance.

heatIGX differs from heat in two steps, the sequence of the rest (the orders or slabs not copied) and where the copied run is inserted; two more heat crossovers change one step each (the `rest_sequence` and `insertion` options of both heat crossovers), to tell which step matters:

- `heatChain`: the rest chained like IGX, as heatIGX, but the run inserted where the carbon content matches, as heat (the distances are not looked at for the insertion)
- `heatInsert`: the rest in its sequence in the other parent (`"parent"`), as heat, but the run inserted where it adds the least distance, as heatIGX

All four heat crossovers draw the same random numbers, so for the same seed they copy the same run; heatIGX, heatChain and heatInsert get the distance matrix of their mode.

The distance-aware crossovers (`DISTANCE_AWARE_CROSSOVERS`: GX, IGX, SCX, CSOX, SRX, CSRX, DPX, UHX, EAX, GPX2) get the campaign model's `distance_matrix`: its transition penalties plus the expected cost of a carbon change (`carbon_change_pair_cost`: the carbon change penalty plus half a heat of waste, 1500 with the defaults) between orders of different carbon content (``--ga carbon_aware_distances=0`` leaves the carbon penalty out, as up to version 0.8), order-to-order in order mode, slab-to-slab (looked up through each slab's order) in direct mode.
Each combination runs for every seed and the GA setups of example 13 (`sorted start`: a share of sorted individuals, the GA's default linear ranking selection; `random start`: tournament selection); ``--ga`` sets the GA as ``key=value`` pairs: ``generations`` (1000), ``population_size`` (80), ``mutation_rate`` (0.5), ``carbon_aware_distances`` (1, see above), ``sorted_crossover_rate`` (0.5), ``random_crossover_rate`` (0.9) and ``tournament_pool`` (3).
The sorted start runs once per share of sorted individuals in the initial population (``--sorted-share``, default ``0.2 0.5 1``), and every share is a GA setup of its own, ``sorted start 20%``, ``sorted start 50%`` and ``sorted start 100%`` (column ``setup``; the share alone in the column ``sorted_share``, 0 for the random start).
With a share of 1 every individual starts sorted: they differ only in the order of the heat-key groups (carbon content or grade) and of ties inside a group, so the start has little diversity on purpose.
``--setup sorted`` or ``--setup random`` runs one setup only.
Up to v4 the share was the ``--ga`` key ``sorted_share`` (0.2); results files of that version are read as the setup ``sorted start 20%``, so they resume and compare with the new runs.
The mutator of every run is ISM, the standard insertion mutation `G1DListMutatorInsertion`, applied to the runs of one order by `make_run_mutator`: it moves one order (or one piece of a split order) between two others and never splits an order.
Up to version 0.8 the ``--ga`` keys ``block_move_mutator``, ``heat_mutator`` and ``insertion_mutator`` chose other mutators (`make_block_move_mutator`, `make_heat_mutator`, single-slab `G1DListMutatorInsertion`); they are gone, so results files that hold them cannot be resumed.

Some library crossovers are very slow on 800-2000 slabs (one direct IGX or SCX call on 800 slabs takes over a second), so ``--max-minutes`` can stop every run after that many minutes, if it has not reached its generations before; the default ``none`` has no time limit, so every run stops only after its generations (as in the final comparison of the article).
The table reports the generations each run reached, and the report warns about every run that did not reach its generations, so their costs are not mistaken for comparable ones.

`--crossover` (like `--dataset`) takes names or unique parts of names separated by spaces or commas, e.g. `--crossover "none PMX CSOX"`, `all` or `article` (the default): `ARTICLE_CROSSOVERS`, the no-crossover baseline, the heat crossover and the 9 crossovers of GA studies of hot rolling mills (``none heat PMX OX CutCrossfill TPX POS CX OX2 MPX EPMX``).
`--seeds` takes seeds and ranges, e.g. ``--seeds 1-10`` or ``--seeds 1 2 3`` (the default ``1-30``).
`--shard K/N` runs only the K-th of N nearly equal parts of the selected runs (every N-th run from the K-th on, so every part mixes datasets and crossovers), for parallel jobs whose results files are merged afterwards.

The full comparison takes many hours.
It is meant to run in the cloud: the GitHub Actions workflow `.github/workflows/steel-crossover-comparison.yml` splits the selected runs into one job per `--shard` (by default the article datasets, the article crossovers in both modes, seeds 1-30, no time limit, 256 jobs), and a final job merges the results files and prints the report (`--report`): a podium table with the three best crossovers and the no-crossover baselines per scenario (dataset and GA setup), one table of all results ranked within each scenario, the critical difference (CD) comparisons and, with its `pairwise` input (default `heat`), the pairwise tests; it is headed by the commit and the URL of the workflow run.

**Critical difference comparisons** (`pyevolve.cd_diagram`, Demšar 2006).
Every dataset (instance) is one problem: the GA seeds are repeated runs on the same instance, not independent problems, so the costs of the seeds of an algorithm on a dataset are first combined (``--cd-aggregate``: ``mean``, the default, or ``median``), then the algorithms are ranked by that cost within each dataset and the average ranks tested (Friedman test, Nemenyi critical difference).
The number of problems N is the number of datasets, whatever the number of seeds.
The GA setup and the mode belong to the algorithm, not to the problem: there is one comparison per GA setup and mode, whose algorithms are the crossovers (``heat``, ``PMX``, ...), and one overall comparison, whose algorithms are setup + mode + crossover (``sorted start 20%, order heat``, ...).
Each table gives N and k (the number of algorithms) and lists the average ranks with letters for the groups that are not significantly different; ``--cd-diagram FILE`` also draws every diagram (needs matplotlib; the file extension sets the format, ``cd.png`` gives ``cd_sorted_start_20pct_order.png``, ..., ``cd_overall.png``) and ``--alpha`` sets the significance level (0.05).
An algorithm missing from some dataset (e.g. a failed job) is left out of the comparison, and the report says so.

**Pairwise tests per dataset** (for a confirmation run with many seeds; `pyevolve.statistical_tests`).
``--pairwise "heat heatIGX"`` compares these crossovers (in every mode) with every other algorithm on every dataset and GA setup: the two-sided Mann-Whitney U test of their seeds' costs (exact p-values without ties up to 60 runs; with 3 seeds the smallest possible p-value is 0.1, so use many), Holm-corrected over the tests of a dataset and setup, with the Vargha-Delaney effect size A12.
The report counts per pair on how many datasets the reference is significantly better, not different or worse; ``--pairwise-csv FILE`` writes every test.

``--dataset`` takes one or more dataset names or unique parts of them (``"80 200"``), ``all`` or ``article``: the 38 generated datasets of `pyevolve.planning.steel.ARTICLE_DATASETS` (1 and 2 days x 5, 10 or continuous carbon levels x 50-400 t or 250-350 t orders x 3 seeds, and two 7-day datasets) and the two csp datasets.
Run it locally with a selection, e.g.::

    python examples/pyevolve_ex_tsp_14_steel_crossover_comparison.py --dataset 80 --mode order --crossover OX \\
        --ga "generations=100" --seeds 1

Without arguments it runs the whole article comparison (105,600 runs: 40 datasets x 4 GA setups x 2 modes x 11 crossovers x 30 seeds) and prints the table at the end.

**External datasets (a side experiment).**
``--dataset torres2024`` selects the four Nucor instances A-D of Torres et al. (2024), ``torres2024_small`` their nine small instances, and ``torres2024_A`` etc. single ones (`pyevolve.planning.steel.external`).
They are not shipped: the first run downloads them from the authors' repository at the pinned commit into the cache (``$PYEVOLVE_DATA_DIR`` or ``~/.cache/pyevolve/external``) and checks every SHA-256, or ``python -m pyevolve.planning.steel download torres2024`` does it beforehand.
The coils become slabs (inches to mm, pounds to tonnes) with a ``grade`` label and no carbon content, so the campaign model uses the grade as heat key (`grade_of`; heats hold one grade, a grade change costs like a carbon change) and leaves out the hardness penalty, which is estimated from carbon; the heat crossovers and the sorted start group by the same key.
The objective is ours (one caster, Kosiba penalties, coffin, heats), not the one of Torres et al., so the costs cannot be compared with theirs.
Their results go to ``steel_crossover_comparison_torres2024.csv`` by default, every row records the source, commit and heat key in the column ``data_source``, and neither a resume nor the report mixes them with runs on the bundled datasets.
``--dataset wroks`` selects the nine WRoKS-SMC instances of Wu et al. (2026) (``wroks_roll``, ``wroks_day``, ``wroks_week_d1`` to ``wroks_week_d7``; real 2022 coils of a hot strip mill, used as an order book; reading them needs the ``external`` extra).
They have a grade and a hardness class: ``--hardness wroks`` (the default) scores the hardness class jump with the plant's own points from its downloaded ``penalty_func.xls``, ``--hardness none`` leaves the hardness out; the option is part of ``data_source``.
Their results go to ``steel_crossover_comparison_wroks2026.csv``, and the report adds the plant's own rolling sequence of every instance, scored with the same objective, as a reference.

**Results file, resuming and progress.**
Every finished run is appended at once to ``--csv`` (default ``steel_crossover_comparison.csv`` in the current directory).
Started again with the same file, the example skips the runs already in it (a run is its dataset, setup, mode, crossover and seed), so an interrupted comparison (Ctrl+C, a crash, a reboot) resumes where it stopped; the report at the end covers every run in the file.
A resume must use the same ``--plant-rules``, ``--costs``, ``--ga`` and ``--max-minutes`` as the runs in the file (otherwise the example stops), and ``--fresh`` starts over.
The report (``--report``) also stops if its files hold runs with different settings, since their costs are not comparable.
Each finished run prints a line like ``[137/1968] ... 1h12m elapsed, ~9h40m left``: the runs done out of all selected ones, and an estimate of the time left from the average time per run so far.
The ``stop_reason`` column says whether a run reached its generations (``generations``) or was stopped by ``--max-minutes`` (``time limit``); ``max_minutes`` is ``none`` without a time limit.
The report can be printed again from the file at any time, even while the runs go on, with ``--report steel_crossover_comparison.csv``.

**Coffin-shape figures.**
Every CSV row also stores the best slab order of its run (column ``sequence``).
``--coffin-dir DIR`` draws, for every dataset and GA setup, the first campaign of the best run like the classic coffin figure (slab widths in rolling order between two roll changes, the warm-up and the body bracketed as the campaign model sees them), all campaigns of that run, and one campaign (the one with the most coffin violations) of the best run of every mode + crossover (`pyevolve.planning.steel.plot`).
``--coffin-color`` sets the line color (``carbon``, the default, ``hardness``, ``thickness``, ``weight``, ``heat``, ``order``, ``phase`` or ``none``) and ``--coffin-y tonnes`` makes the row height the slab weight; heat changes, carbon changes and violations are always marked.
It works with ``--report`` too::

    python examples/pyevolve_ex_tsp_14_steel_crossover_comparison.py --report results/*.csv --coffin-dir coffins

**GA graphs with pyevolve_graph.**
``--db FILE`` records every run with ``DBAdapters.DBSQLite`` (statistics and population every ``--db-frequency`` generations, default 10) into one SQLite file, which the ``pyevolve_graph`` tool plots.
A run's identify is ``<setup>_<mode>_<crossover>@<dataset>#<seed>``, with the dataset's short name (``csp_80orders``, ``synthetic_1day_seed1``, ...), e.g. ``sorted_start_20pct_direct_heat@csp_80orders#1`` (also stored in the CSV column ``identify``); ``pyevolve_graph --cd`` so treats every dataset as one problem and averages the seeds, like the overall comparison of the report.
For example::

    python examples/pyevolve_ex_tsp_14_steel_crossover_comparison.py --dataset 80 --mode direct --crossover heat \
        --ga "generations=200" --seeds 1 --db steel.db
    pyevolve_graph -f steel.db -m -i sorted_start_20pct_direct_heat@csp_80orders#1 --stats-raw  # best/average/worst cost
    pyevolve_graph -f steel.db -m -i sorted_start_20pct_direct_heat@csp_80orders#1 --hm-raw     # population heat map
    pyevolve_graph -f steel.db -m --compare-raw \
        -i sorted_start_20pct_direct_heat@csp_80orders#1,sorted_start_20pct_order_ERX@csp_80orders#1  # compare (up to 6)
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
from collections import defaultdict, namedtuple
from statistics import mean, median
from typing import NamedTuple

from pyevolve import Consts, DBAdapters, GSimpleGA, cd_diagram, statistical_tests
from pyevolve.planning.parallel import run_parallel_as_completed
from pyevolve.planning.steel import (
    ARTICLE_DATASETS,
    COFFIN_VIOLATION_PENALTY,
    HEAT_WASTE_PENALTY,
    ROLL_CHANGE_COST,
    THICKNESS_DOWN_FACTOR,
    THICKNESS_UP_PENALTY_TABLE,
    COLOR_OPTIONS,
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
OPTIONAL_SETTINGS = {"warmup_length", "carbon_change_penalty"}
#: ``--ga`` keys and defaults (the search: run length, population, operator rates, the two setups)
GA_DEFAULTS = {"generations": 1000, "population_size": 80, "mutation_rate": 0.5,
               "sorted_crossover_rate": 0.5, "random_crossover_rate": 0.9, "tournament_pool": 3,
               "carbon_aware_distances": 1}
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
    """  # noqa: E501
    if name.startswith("sorted start"):
        # selector None: the GA default (linear ranking)
        return {"sorted_share": sorted_share, "selector": None, "tournament_pool": None,
                "crossover_rate": ga["sorted_crossover_rate"]}
    return {"sorted_share": 0.0, "selector": GTournamentSelectorAlternative, "tournament_pool": ga["tournament_pool"],
            "crossover_rate": ga["random_crossover_rate"]}


MODES = ["direct", "order"]
CSV_FIELDS = ["dataset", "slabs", "setup", "mode", "crossover", "seed", "cost", "violations", "splits", "campaigns",
              "heats", "heat_waste", "carbon_changes", "generations", "target_generations", "seconds", "max_minutes",
              "stop_reason", "plant_rules", "costs", "ga", "identify", "sequence", "data_source", "sorted_share"]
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


def evolve(model, crossover, mode, setup, budget):
    """Run one GA; return ``(CampaignResult, best slab sequence, generations reached, seconds)``.

    ``budget`` holds ``seed``, ``generations``, ``population_size``, ``mutation_rate``, ``max_seconds``, ``order_matrix`` (order-to-order distances for the order-mode distance-aware crossovers), ``slab_matrix`` (direct GX/IGX/SCX/CSOX, else None) and ``db_adapter`` (a ``DBAdapters`` instance or None).
    """  # noqa: E501
    slab_orders = model.slab_orders
    random.seed(budget["seed"])
    genome = G1DList.G1DList(len(slab_orders.slabs))
    genome.evaluator.set(model.evaluator)
    genome.initializator.set(make_sorted_initializator(slab_orders, sorted_share=setup["sorted_share"], unit="slab",
                                                       group=model.grade))
    set_crossover(genome, model, crossover, mode, budget)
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


def article_datasets():
    """The datasets of the article comparison (``--dataset article``): the generator's ``ARTICLE_DATASETS`` grid and the two ``slab_data_csp_final_*`` datasets."""  # noqa: E501
    return list(ARTICLE_DATASETS) + sorted(name for name in list_steel_datasets() if name.startswith("slab_data_csp_"))


def _datasets_of(choice, names):
    """The datasets of one ``--dataset`` choice: a group (``article``, ``torres2024``, ``torres2024_small``), an external instance (a name or unique part of one starting with ``torres``) or a bundled dataset."""  # noqa: E501
    if choice == "article":
        return article_datasets()
    if choice in EXTERNAL_GROUPS:
        return EXTERNAL_GROUPS[choice]
    if choice.startswith(("torres", "wroks")):
        return select(list_external_instances(), choice, "dataset")
    return select(names, choice, "dataset")


def select_datasets(text):
    """Return the datasets of ``text``: ``"all"`` (every bundled dataset), ``"article"`` (:func:`article_datasets`), ``"torres2024"`` (the external instances A-D of Torres et al. 2024), ``"torres2024_small"`` (their small1-9) or names / unique parts of names, separated by spaces or commas.

    External and bundled datasets cannot be selected together: their results go to separate files.
    """  # noqa: E501
    names = sorted(list_steel_datasets(), key=len)
    selected = []
    for choice in text.replace(",", " ").split() or ["all"]:
        for dataset in _datasets_of(choice, names):
            if dataset not in selected:
                selected.append(dataset)
    sources = {data_source(dataset) for dataset in selected}
    if len(sources) > 1:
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
    """Return the crossovers of ``text``: ``"all"``, ``"article"`` (:data:`ARTICLE_CROSSOVERS`) or names / unique parts of names, separated by spaces or commas."""  # noqa: E501
    selected = []
    for choice in text.replace(",", " ").split() or ["article"]:
        for name in ARTICLE_CROSSOVERS if choice == "article" else select(list(CROSSOVERS), choice, "crossover"):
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


def combinations(args):
    """Yield the selected ``(dataset, setup label, sorted share, mode, crossover)`` combinations."""
    datasets = select_datasets(args.dataset)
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
    result, sequence, reached, seconds = evolve(model, CROSSOVERS[task["crossover"]], task["mode"],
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
    datasets = select_datasets(args.dataset)
    args.data_source = data_source(datasets[0], getattr(args, "hardness", "wroks"))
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
    A file without the last columns ``data_source`` and ``sorted_share`` (written before they existed, e.g. the v4 runs) is read in the current form (:func:`upgrade_row`).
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
    if reader.fieldnames not in (CSV_FIELDS, CSV_FIELDS[:-1], CSV_FIELDS[:-2]):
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
    """  # noqa: E501
    if row.get("sorted_share") not in (None, ""):
        return row
    row = dict(row)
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


def check_settings(rows, args):
    """Stop if the rows of the results file were run with other settings than ``args`` (they are not comparable)."""
    current = {"plant_rules": format_settings(args.plant_rules), "costs": format_settings(args.costs),
               "ga": format_settings(args.ga), "max_minutes": format_minutes(args.max_minutes),
               "data_source": getattr(args, "data_source", BUNDLED_SOURCE)}
    differences = [f"{field}: {value!r} in the file, {current[field]!r} now"
                   for field in SETTING_FIELDS for value in sorted({row.get(field) or BUNDLED_SOURCE for row in rows})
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
    """The rows of the results files ``paths``, older ones in the current form (:func:`upgrade_row`)."""
    rows = []
    for path in paths:
        with open(path, newline="") as csv_file:
            rows.extend(upgrade_row(row) for row in csv.DictReader(csv_file))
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
    """``(slabs, dataset label, setup)`` -> ``"synthetic_1day_seed1 (500 slabs), sorted start 20%"``."""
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
    """Print the plant rules, costs and GA settings of the rows (and the data source, unless bundled); stop if they differ (the costs are not comparable)."""  # noqa: E501
    settings = sorted({tuple(row.get(key) or "not recorded" for key in ("plant_rules", "costs", "ga"))
                       + (row.get("data_source") or BUNDLED_SOURCE,) for row in rows})
    if len(settings) > 1:
        listed = "; ".join(f"plant rules {plant_rules!r}, costs {costs!r}, ga {ga!r}, data {source!r}"
                           for plant_rules, costs, ga, source in settings)
        raise SystemExit(f"the results were run with {len(settings)} different settings ({listed}); their costs are "
                         "not comparable, so report each setting from its own files")
    for plant_rules, costs, ga, source in settings:
        print(f"\n**Plant rules:** `{plant_rules}`  \n**Costs:** `{costs}`  \n**GA:** `{ga}`", file=out)
        if source != BUNDLED_SOURCE:
            print(f"**Data:** `{source}`", file=out)


#: How the GA seeds of one dataset and algorithm are combined into its score for the CD comparisons (``--cd-aggregate``)
CD_AGGREGATES = ["mean", "median"]

CDComparison = namedtuple("CDComparison", ["title", "name", "result", "left_out", "seeds"])
CDComparison.__doc__ = """One critical difference comparison of :func:`cd_comparisons`.

- `title`: e.g. ``"sorted start 20%, order mode"`` or ``"overall"``
- `name`: the same for file names, e.g. ``"sorted_start_20pct_order"``
- `result`: the ``cd_diagram.CDResult`` (``None`` when fewer than two algorithms or datasets remain)
- `left_out`: the algorithms without a score on every dataset
- `seeds`: ``(fewest, most)`` seeds behind one score
"""


def _cd_comparison(title, name, records, alpha, aggregate):
    """One comparison from ``(dataset, algorithm, cost)`` records: the seeds of a dataset and algorithm are aggregated first."""  # noqa: E501
    counts = defaultdict(int)
    for problem, algorithm, _ in records:
        counts[(problem, algorithm)] += 1
    table = cd_diagram.build_score_table(records, aggregate=aggregate)
    algorithms = {algorithm for scores in table.values() for algorithm in scores}
    complete = sorted(algorithm for algorithm in algorithms if all(algorithm in scores for scores in table.values()))
    table = {problem: {algorithm: scores[algorithm] for algorithm in complete} for problem, scores in table.items()}
    seeds = (min(counts.values()), max(counts.values())) if counts else (0, 0)
    try:
        result = cd_diagram.compute_cd(table, minimize=True, alpha=alpha)
    except ValueError:
        result = None
    return CDComparison(title, name, result, sorted(algorithms - set(complete)), seeds)


def cd_comparisons(rows, alpha=0.05, aggregate="mean"):
    """Critical difference comparisons of the crossovers (Demšar 2006), with every dataset (instance) as one problem.

    The GA seeds are repeated runs on the same instance, not independent problems, so the costs of the seeds of a dataset and algorithm are first combined (``aggregate``: ``"mean"`` or ``"median"``), then ranked; the number of problems N is the number of datasets, whatever the number of seeds.
    The GA setup (sorted / random start) and the mode belong to the algorithm, not to the problem:

    - one comparison per GA setup and mode, the algorithms being the crossovers (``"heat"``, ``"PMX"``, ...)
    - one overall comparison, the algorithms being setup + mode + crossover (``"sorted start 20%, order heat"``, ...)

    Algorithms without a cost on every dataset are left out.
    Returns a list of :class:`CDComparison`.
    """  # noqa: E501
    groups = defaultdict(list)
    overall = []
    for row in rows:
        dataset, cost = dataset_label(row["dataset"]), float(row["cost"])
        groups[(row["setup"], row["mode"])].append((dataset, row["crossover"], cost))
        overall.append((dataset, f"{row['setup']}, {row['mode']} {row['crossover']}", cost))
    comparisons = [_cd_comparison(f"{setup}, {mode} mode", _file_part(f"{setup}_{mode}"), records, alpha, aggregate)
                   for (setup, mode), records in sorted(groups.items())]
    if len(groups) > 1:
        comparisons.append(_cd_comparison("overall (GA setup + mode + crossover)", "overall", overall, alpha,
                                          aggregate))
    return comparisons


def cd_image_name(filename, comparison):
    """``cd.png`` + the comparison ``sorted_start_order`` -> ``cd_sorted_start_20pct_order.png``."""
    stem, extension = os.path.splitext(filename)
    return f"{stem}_{comparison.name}{extension}"


def _group_letters(index):
    """0 -> a, 25 -> z, 26 -> aa, ..."""
    letters = ""
    index += 1
    while index:
        index, remainder = divmod(index - 1, 26)
        letters = chr(ord("a") + remainder) + letters
    return letters


def print_cd_comparison(comparison, aggregate="mean", image=None, out=sys.stdout):
    """Print one CD comparison: N and k, test results, CD and the average ranks with their groups (markdown)."""
    result, left_out = comparison.result, comparison.left_out
    print(f"\n### Critical difference comparison: {comparison.title}\n", file=out)
    if left_out:
        print(f"Left out (no cost on every dataset): {', '.join(left_out)}.\n", file=out)
    if result is None:
        print("Not enough results: the comparison needs at least two algorithms and two datasets with a cost for "
              "each.", file=out)
        return
    fewest, most = comparison.seeds
    seeds = f"{fewest}" if fewest == most else f"{fewest}-{most}"
    print(f"**N = {len(result.problems)} datasets, k = {len(result.average_ranks)} algorithms.** "
          f"Every algorithm's cost on a dataset is the {aggregate} over its {seeds} GA seeds; the algorithms are "
          "ranked by that cost within each dataset (rank 1 is the lowest cost).  ", file=out)
    friedman = result.friedman
    print(f"Friedman test: chi2 = {friedman.chi2:.2f}, p = {friedman.chi2_pvalue:.3g}; Iman-Davenport "
          f"F = {friedman.f_statistic:.2f}, p = {friedman.f_pvalue:.3g}.  ", file=out)
    print(f"Nemenyi critical difference (alpha = {result.alpha:g}): **CD = {result.cd:.2f}**: two algorithms "
          f"whose average ranks differ by less than the CD are not significantly different.", file=out)
    if friedman.f_pvalue > result.alpha:
        print(f"\n**The Friedman test finds no significant difference (p > {result.alpha:g}),** so the groups below "
              "are not meaningful.", file=out)
    print("\nAlgorithms sharing a letter are not significantly different; `-`: significantly different from "
          "every other algorithm.\n", file=out)
    groups_of = defaultdict(list)
    for index, group in enumerate(result.cliques):
        for algorithm in group:
            groups_of[algorithm].append(_group_letters(index))
    print("| rank | algorithm | average rank | groups |", file=out)
    print("|---:|---|---:|---|", file=out)
    ranked = sorted(result.average_ranks, key=lambda algorithm: (result.average_ranks[algorithm], algorithm))
    for position, algorithm in enumerate(ranked, start=1):
        print(f"| {position} | {algorithm} | {result.average_ranks[algorithm]:.2f} "
              f"| {' '.join(groups_of[algorithm]) or '-'} |", file=out)
    if image:
        print(f"\nThe diagram is in `{image}`.", file=out)


def draw_cd_diagram(comparison, filename):
    """Draw the CD diagram of a :class:`CDComparison` to ``filename`` (needs matplotlib)."""
    import matplotlib
    matplotlib.use("Agg")
    from pyevolve.graph import graph_cd_diagram

    result = comparison.result
    note = f"{comparison.title}: N = {len(result.problems)} datasets, k = {len(result.average_ranks)}"
    if result.friedman.f_pvalue > result.alpha:
        note += f"; Friedman test: no significant difference (p = {result.friedman.f_pvalue:.3g} > {result.alpha:g})"
    with contextlib.redirect_stdout(sys.stderr):  # the report goes to stdout, the "saved" message does not
        graph_cd_diagram(result.average_ranks, result.cd, result.cliques, note, filename)


PAIRWISE_FIELDS = ["dataset", "setup", "reference", "other", "runs_reference", "runs_other", "median_reference",
                   "median_other", "u", "p", "exact", "p_holm", "a12", "magnitude", "result"]


def pairwise_tests(rows, references, alpha=0.05):
    """Per-dataset pairwise tests of the reference crossovers against every other algorithm (the confirmation run).

    Within every dataset and GA setup the algorithms are the mode + crossover combinations (``"order heat"``); every algorithm whose crossover is in ``references`` is compared with every other one (each pair once) by the two-sided Mann-Whitney U test on the costs of their seeds, the p-values of a dataset and setup Holm-corrected together, with the Vargha-Delaney effect size A12 (below 0.5: the reference tends to cost less).
    ``result`` is ``better`` / ``worse`` (Holm-corrected p <= ``alpha``, by the side of A12) or ``no difference``.
    Returns one dict per test (:data:`PAIRWISE_FIELDS`).
    """  # noqa: E501
    scenarios = defaultdict(lambda: defaultdict(list))
    for row in rows:
        scenarios[(dataset_label(row["dataset"]), row["setup"])][f"{row['mode']} {row['crossover']}"].append(
            float(row["cost"]))
    tests = []
    for (dataset, setup), costs in sorted(scenarios.items()):
        algorithms = sorted(costs)
        pairs = []
        for reference in algorithms:
            if reference.split(" ", 1)[1] not in references:
                continue
            for other in algorithms:
                if other != reference and (other, reference) not in pairs:
                    pairs.append((reference, other))
        scenario_tests = []
        for reference, other in pairs:
            test = statistical_tests.mann_whitney_u(costs[reference], costs[other])
            a12 = statistical_tests.vargha_delaney_a12(costs[reference], costs[other])
            scenario_tests.append({
                "dataset": dataset, "setup": setup, "reference": reference, "other": other,
                "runs_reference": len(costs[reference]), "runs_other": len(costs[other]),
                "median_reference": median(costs[reference]), "median_other": median(costs[other]), "u": test.u,
                "p": test.pvalue, "exact": test.exact, "a12": a12, "magnitude": statistical_tests.a12_magnitude(a12)})
        for test, adjusted in zip(scenario_tests, statistical_tests.holm([test["p"] for test in scenario_tests])):
            test["p_holm"] = adjusted
            test["result"] = ("no difference" if adjusted > alpha else "better" if test["a12"] < 0.5 else "worse")
        tests.extend(scenario_tests)
    return tests


def print_pairwise_summary(tests, alpha=0.05, out=sys.stdout):
    """Print how often every reference is significantly better / not different / worse than every other algorithm."""
    print("\n### Pairwise tests per dataset (confirmation)\n", file=out)
    if not tests:
        print("No tests: no algorithm of the reference crossovers (`--pairwise`) in the results.", file=out)
        return
    runs = sorted({test["runs_reference"] for test in tests} | {test["runs_other"] for test in tests})
    runs = f"{runs[0]}" if len(runs) == 1 else f"{runs[0]}-{runs[-1]}"
    print(f"Two-sided Mann-Whitney U test of the costs of the GA seeds ({runs}"
          f" runs per algorithm) of every reference against every other algorithm, on every dataset and GA setup; "
          f"the p-values of a dataset and setup are Holm-corrected together (alpha = {alpha:g}). "
          "better / worse: significant, by the side of the Vargha-Delaney A12 (the probability that the reference "
          "costs more; below 0.5 it tends to cost less); the last column counts the datasets with a large effect "
          "(|A12 - 0.5| >= 0.21) in the reference's favour.\n", file=out)
    counts = defaultdict(lambda: defaultdict(int))
    for test in tests:
        key = (test["setup"], test["reference"], test["other"])
        counts[key][test["result"]] += 1
        counts[key]["large"] += test["magnitude"] == "large" and test["a12"] < 0.5
    print("| setup | reference | other | better | no difference | worse | large effect for reference |", file=out)
    print("|---|---|---|---:|---:|---:|---:|", file=out)
    for (setup, reference, other), count in sorted(counts.items()):
        print(f"| {setup} | {reference} | {other} | {count['better']} | {count['no difference']} | {count['worse']} "
              f"| {count['large']} |", file=out)


def write_pairwise_csv(tests, path):
    """Write every pairwise test (:data:`PAIRWISE_FIELDS`) to ``path``."""
    with open(path, "w", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=PAIRWISE_FIELDS)
        writer.writeheader()
        writer.writerows(tests)


def print_stop_reasons(rows, out=sys.stdout):
    """Warn about runs that did not reach their generations (``stop_reason`` other than ``generations``)."""
    stopped = defaultdict(int)
    for row in rows:
        if row.get("stop_reason", "generations") != "generations":
            stopped[(row["mode"], row["crossover"], row.get("stop_reason") or "not recorded")] += 1
    if not stopped:
        print(f"\nAll {len(rows)} runs reached their generations (`stop_reason` = generations).", file=out)
        return
    print(f"\n**Warning: {sum(stopped.values())} of {len(rows)} runs did not reach their generations**, so their "
          "costs are not comparable with the others':\n", file=out)
    print("| mode | crossover | stop reason | runs |", file=out)
    print("|---|---|---|---:|", file=out)
    for (mode, crossover, reason), count in sorted(stopped.items()):
        print(f"| {mode} | {crossover} | {reason} | {count} |", file=out)


def _file_part(text):
    """``"sorted start 20%"`` -> ``"sorted_start_20pct"`` (safe in file names)."""
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", text.replace("%", "pct"))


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
                           parse_settings(best["costs"], COST_DEFAULTS, "costs"), hardness_option(best))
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


def plant_references(rows):
    """Evaluate the plant's own rolling sequence of every dataset of ``rows`` that has one (WRoKS-SMC: slabs with ``plant_position``) under the rows' settings; return ``{dataset: CampaignResult}``.

    The slabs are stored in the plant's rolling order, so the plant sequence is ``range(len(slabs))``; it may split orders, so it is evaluated as a slab permutation (direct mode).
    It is not a GA run and has no seeds; it depends on the plant rules and costs, so it is evaluated for the settings of the report.
    """  # noqa: E501
    references = {}
    for row in rows:
        dataset = row["dataset"]
        if dataset in references or not is_external_instance(dataset):
            continue
        model = make_model(dataset, parse_settings(row["plant_rules"], PLANT_RULE_DEFAULTS, "plant-rules"),
                           parse_settings(row["costs"], COST_DEFAULTS, "costs"), hardness_option(row))
        slabs = model.slab_orders.slabs
        if all("plant_position" in slab for slab in slabs):
            references[dataset] = model.details(list(range(len(slabs))))
    return references


def print_plant_references(rows, scenarios, out=sys.stdout):
    """Print the plant's own sequence of every dataset that has one, next to the best GA mean cost of each GA setup."""
    try:
        references = plant_references(rows)
    except (ExternalDataError, ImportError) as error:
        print(f"\n### Plant sequence (reference)\n\nNot evaluated: {error}", file=out)
        return
    if not references:
        return
    best = defaultdict(list)
    for (_, label, setup), stats in scenarios.items():
        best[label].append(f"{setup}: {stats[0]['mode']} {stats[0]['crossover']} {stats[0]['mean']:,.0f}")
    print("\n### Plant sequence (reference)\n", file=out)
    print("The plant's own rolling order of every dataset, scored with the same objective and settings as the GA runs "
          "(a slab sequence, as in direct mode; not a GA run, no seeds). The plant scheduled for its own rules, not "
          "for this objective.\n", file=out)
    print("| dataset | plant cost | violations | splits | campaigns | heats | waste t | carbon changes "
          "| best GA mean cost |", file=out)
    print("|---|---:|---:|---:|---:|---:|---:|---:|---|", file=out)
    for dataset, result in sorted(references.items(), key=lambda item: dataset_label(item[0])):
        label = dataset_label(dataset)
        print(f"| {label} | {result.total:.0f} | {result.violations} | {result.splits} | {len(result.campaigns)} "
              f"| {result.heats} | {result.heat_waste:.0f} | {result.carbon_changes} | {'; '.join(best[label])} |",
              file=out)


def print_report(rows, out=sys.stdout, cd_image=None, alpha=0.05, aggregate="mean", pairwise=None,  # noqa: PLR0913
                 pairwise_csv=None):
    """Print the settings, the runs that stopped early, the podium table (best crossovers per scenario), the table of all results, the critical difference comparisons (one per GA setup and mode, and overall) and with ``pairwise`` (reference crossover names) the per-dataset pairwise tests (markdown).

    With ``cd_image`` also draw every CD diagram (:func:`cd_image_name`); with ``pairwise_csv`` also write every pairwise test to that file.
    """  # noqa: E501
    print_settings(rows, out)
    print_stop_reasons(rows, out)
    scenarios = summarize(rows)
    print_podium(scenarios, out)
    print_results_table(scenarios, out)
    print_plant_references(rows, scenarios, out)
    for comparison in cd_comparisons(rows, alpha, aggregate):
        image = None
        if comparison.result is not None and cd_image:
            image = cd_image_name(cd_image, comparison)
            draw_cd_diagram(comparison, image)
        print_cd_comparison(comparison, aggregate, image, out)
    if pairwise:
        tests = pairwise_tests(rows, pairwise, alpha)
        print_pairwise_summary(tests, alpha, out)
        if pairwise_csv:
            write_pairwise_csv(tests, pairwise_csv)
            print(f"\nEvery test is in `{pairwise_csv}`.", file=out)


def build_parser():
    """The command line of the example."""
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--dataset", default="article",
                        help="dataset names or unique parts of them, separated by spaces or commas (e.g. \"80 200\"), "
                             "all or article (the default)")
    parser.add_argument("--mode", default="all", help="direct, order or all")
    parser.add_argument("--crossover", default="article",
                        help=f"crossovers of {list(CROSSOVERS)} (or unique parts of the names), separated by spaces "
                             f"or commas, all or article (the default: {' '.join(ARTICLE_CROSSOVERS)})")
    parser.add_argument("--list-crossovers", action="store_true",
                        help="only print the crossovers selected by --crossover as a JSON list (used by the GitHub "
                             "Actions workflow)")
    parser.add_argument("--setup", default="all", help=f"one of {SETUPS} or all")
    parser.add_argument("--sorted-share", nargs="+", default=[" ".join(f"{share:g}" for share in SORTED_SHARES)],
                        help="shares of sorted individuals in the initial population of the sorted start, one GA "
                             "setup each (\"sorted start 20%%\", ...; above 0, at most 1; default "
                             f"{' '.join(f'{share:g}' for share in SORTED_SHARES)})")
    parser.add_argument("--seeds", nargs="+", default=["1-30"],
                        help="GA seeds and ranges of seeds, e.g. 1-10 or 1 2 3 (default 1-30)")
    parser.add_argument("--max-minutes", type=parse_minutes, default=None,
                        help="time cap per run in minutes; none or 0 (the default): no time limit, every run stops "
                             "after its generations")
    parser.add_argument("--shard", type=parse_shard, metavar="K/N",
                        help="run only the K-th of N nearly equal parts of the selected runs (every N-th run from "
                             "the K-th on), e.g. one part per GitHub Actions job")
    parser.add_argument("--plant-rules", default="",
                        help=f"key=value pairs, defaults: {format_settings(PLANT_RULE_DEFAULTS)}")
    parser.add_argument("--costs", default="", help=f"key=value pairs, defaults: {format_settings(COST_DEFAULTS)}")
    parser.add_argument("--ga", default="", help=f"key=value pairs, defaults: {format_settings(GA_DEFAULTS)}")
    parser.add_argument("--workers", type=int, help="parallel processes (default: all CPU cores; 1 = sequential)")
    parser.add_argument("--csv",
                        help=f"results file, one row per run (default {DEFAULT_CSV}, for external datasets "
                             f"{default_csv(EXTERNAL_GROUPS['torres2024'])}); runs already in it are "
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
    parser.add_argument("--hardness", default="wroks", choices=HARDNESS_OPTIONS,
                        help="hardness penalty of data with a hardness class (WRoKS-SMC): wroks (the plant's points on "
                             "the class jump, the default) or none; other data ignore it")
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
                        help="significance level of the critical difference comparisons and the pairwise tests "
                             "(default 0.05)")
    parser.add_argument("--cd-aggregate", default="mean", choices=CD_AGGREGATES,
                        help="how the GA seeds of a dataset and algorithm are combined before ranking (default mean)")
    parser.add_argument("--pairwise", metavar="CROSSOVER",
                        help="also test these crossovers (names or unique parts, separated by spaces or commas; every "
                             "mode) against every other algorithm on every dataset and GA setup: Mann-Whitney U, "
                             "Holm, Vargha-Delaney A12")
    parser.add_argument("--pairwise-csv", metavar="FILE", help="with --pairwise: write every test to this CSV file")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    args.plant_rules = parse_settings(args.plant_rules, PLANT_RULE_DEFAULTS, "plant-rules")
    args.costs = parse_settings(args.costs, COST_DEFAULTS, "costs")
    if "sorted_share" in args.ga:
        parser.error("--ga: sorted_share is now --sorted-share (several shares, one GA setup each)")
    args.ga = parse_settings(args.ga, GA_DEFAULTS, "ga")
    args.seeds = parse_seeds(args.seeds)
    args.sorted_share = parse_sorted_shares(args.sorted_share)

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

    if args.csv is None and not args.report:
        args.csv = default_csv(select_datasets(args.dataset))
    pairwise = select_crossovers(args.pairwise) if args.pairwise else None
    rows = read_csv_rows(args.report) if args.report else run(args)
    print_report(rows, cd_image=args.cd_diagram, alpha=args.alpha, aggregate=args.cd_aggregate, pairwise=pairwise,
                 pairwise_csv=args.pairwise_csv)
    if args.coffin_dir:
        draw_coffins(rows, args.coffin_dir, color_by=args.coffin_color, y=args.coffin_y)


if __name__ == "__main__":
    main()
