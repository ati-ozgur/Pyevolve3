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
Each combination runs for every seed and every GA setup: `sorted start` (a share of sorted individuals) and `random start`.
``--ga`` sets the GA as ``key=value`` pairs: ``generations`` (1000), ``population_size`` (80), ``mutation_rate`` (0.5), ``selection`` (``tournament``, with ``tournament_pool`` 3; or ``ranking``, the GA's default linear ranking), ``crossover_rate`` (0.9), ``sorted_crossover_rate`` (``none``: the sorted start too uses ``crossover_rate``) and ``carbon_aware_distances`` (1, see above).
So the GA setups differ only in their initial population.
The v4 runs and the article-2026-12-14 runs of example 15 split them as example 13 does: the sorted start with linear ranking and crossover rate 0.5, the random start with the tournament and 0.9, which is ``--ga "selection=split sorted_crossover_rate=0.5"``; their results files are read with the ``ga`` column in these keys, and the removed key ``random_crossover_rate`` is refused.
Every run also records ``initial_cost``, the lowest cost in its initial population (for a sorted start, of its sorted sequences): the start without the GA.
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

Every row also records the time spent in the crossover (``crossover_seconds``, ``crossover_calls``), the run's CPU time (``cpu_seconds``), the CPU model and the code version (``code_version``: version, ``git describe`` and commit); ``--timing`` reports the crossover times and ``--control heat none`` compares every crossover with these controls (Friedman test, then Holm and Bonferroni-Dunn, Demšar 2006).
The runs, the results file and the report are in `pyevolve.planning.steel.comparison`, `comparison_report` and `comparison_cli`, shared with example 15 (`pyevolve_ex_tsp_15_steel_literature_crossover_comparison.py`, all data sources in one comparison).
"""  # noqa: E501


from pyevolve.planning.steel.comparison_cli import build_parser, prepare_args, run_or_report


def main(argv=None):
    parser = build_parser(__doc__.strip().splitlines()[0])
    args = prepare_args(parser, parser.parse_args(argv))
    run_or_report(args)


if __name__ == "__main__":
    main()
