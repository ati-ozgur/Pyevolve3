"""
Steel slab sequencing: the literature crossovers on generated, csp and real plant data in one comparison

The same runs as `pyevolve_ex_tsp_14_steel_crossover_comparison.py` (a permutation of slabs scored by `SlabCampaignModel`: rolling campaigns, coffin shape, warm-up, heats of one carbon content or grade; ISM on the runs of one order), on a balanced set of 27 datasets from four sources, so that one critical difference comparison covers all of them:

- 12 generated datasets: one per design cell of the generator (1 and 2 days x 5, 10 or continuous carbon levels x 50-400 t or 250-350 t orders), generator seed 1 of each
- the 2 csp datasets (80 and 200 orders)
- the 4 instances A-D of Torres et al. (2024) and the 9 WRoKS-SMC instances of Wu et al. (2026), downloaded on the first run (`pyevolve.planning.steel.external`; see the page on the external steel datasets)

The crossovers are those of the article (``--crossover article-2026-12-14``, the same as ``article``): the no-crossover baseline ``none``, the heat-aware crossover ``heat`` and the 9 crossovers of GA studies of hot rolling mills (PMX, OX, CutCrossfill, TPX, POS, CX, OX2, MPX, EPMX), each applied directly and wrapped by `make_order_crossover`.
The GA setups are the random start and the sorted start with 20%, 50% and 100% sorted individuals (``--sorted-share``, one setup each), every combination with the GA seeds 1-30: 27 x 4 x 2 x 11 x 30 = 71,280 runs per heat size.
Every setup uses the same GA, tournament selection (pool 3) and crossover rate 0.9, so the setups differ only in the share of sorted individuals; ``initial_cost`` keeps each run's best start, the cost without the GA.
The runs on tag article-2026-12-14 split them instead (sorted start: linear ranking and crossover rate 0.5), ``--ga "selection=split sorted_crossover_rate=0.5"`` (see example 14).

**One heat size per run.**
``--heat-size`` sets the plant rules (`LITERATURE_PLANT_RULES`): 150 t heats in 1950 t campaigns (13 whole heats; 2000 t would end every full campaign with a partial heat), 200 t and 250 t heats in 2000 t campaigns, a 5-slab warm-up.
Every heat size has its own results file, ``steel_literature_comparison_<heat size>t.csv`` (``--csv``), and its own report: the costs of different heat sizes are not comparable.

**Mixed sources.**
The costs of datasets from different sources are on different scales, but the comparisons never compare costs across datasets: the crossovers are ranked within every dataset, so every dataset is one problem (N = 27) and the average ranks can be compared (Demšar 2006).
Every row keeps its source in the column ``data_source`` (bundled; Torres, or WRoKS with its hardness option, each with the repository commit), and the report lists the sources with their datasets.

**Results file.**
One row per run (resumable: an interrupted run continues where it stopped), with everything the statistics and figures need: the cost and its parts, the best slab order (``sequence``, for the coffin figures), the settings, ``setup`` and ``sorted_share``, and for the timing comparison ``crossover_seconds`` (time spent in the crossover calls, measured around the crossover function), ``crossover_calls``, ``cpu_seconds`` (CPU time of the run), ``cpu_model`` and ``code_version`` (package version, ``git describe`` and commit, e.g. the tag ``steel-article-v5``).
The time in the crossover is measured while other runs share the machine (``--workers``), so compare it within one machine: the report lists the CPU models and code versions of the runs.

**Report** (also ``--report FILE.csv``, from the results file alone):

- the settings, the data sources, the code versions and CPU models, runs that stopped early, the best crossovers and all results per scenario (dataset and GA setup)
- critical difference comparisons per GA setup and mode and overall (Friedman test, Nemenyi; ``--cd-diagram cd.png`` draws them)
- comparisons with a control, by default ``heat`` and ``none`` (``--control``): per GA setup and mode, every crossover against the control by ``z = (R_i - R_control) / sqrt(k (k + 1) / (6 N))``, Holm's step-down procedure over the k - 1 comparisons of each control and the Bonferroni-Dunn critical difference (Demšar 2006, Section 3.2.2); ``--control-csv FILE`` writes every test, ``--cd-diagram`` also draws them
- the time in the crossovers (by default, ``--timing``): a table of the median times, then the same CD comparisons and comparisons with the controls on ``crossover_seconds``
- ``--coffin-dir DIR``: the coffin-shape figures of the best runs

Run it locally with a selection, e.g.::

    python examples/pyevolve_ex_tsp_15_steel_literature_crossover_comparison.py --heat-size 200 --dataset "80 torres2024_A" \\
        --crossover "none heat PMX" --ga "generations=50" --seeds 1-3

The full comparison runs with the GitHub Actions workflow `.github/workflows/steel-literature-comparison.yml`, one heat size per workflow run: on GitHub-hosted runners split into shards (`--shard K/N`) whose results files the report job merges, or on a self-hosted runner in one job, its results file kept on the runner so that a stopped run resumes.
Every other option is that of example 14 (``--help``).
"""  # noqa: E501

from pyevolve.planning.steel.comparison import ARTICLE_2026_12_14, LITERATURE_PLANT_RULES, format_settings
from pyevolve.planning.steel.comparison_cli import build_parser, prepare_args, run_or_report

DEFAULT_HEAT_SIZE = 200
DEFAULT_CONTROLS = "heat none"


def default_csv(heat_size):
    """The default results file of a heat size: ``steel_literature_comparison_<heat size>t.csv``."""
    return f"steel_literature_comparison_{heat_size}t.csv"


def make_parser():
    """The command line of example 14 with this example's defaults and ``--heat-size`` in place of ``--plant-rules``."""
    parser = build_parser(__doc__.strip().splitlines()[0], dataset_default=ARTICLE_2026_12_14,
                          dataset_help=f"{ARTICLE_2026_12_14} (the default: the 27 datasets of this comparison) or "
                                       "dataset names or unique parts of them of any source, separated by spaces or "
                                       "commas",
                          crossover_default=ARTICLE_2026_12_14, plant_rules=False)
    parser.add_argument("--heat-size", type=int, choices=sorted(LITERATURE_PLANT_RULES), default=DEFAULT_HEAT_SIZE,
                        help="heat size in tonnes, which sets the plant rules: 150 (1950 t campaigns), 200 or 250 "
                             f"(2000 t campaigns); default {DEFAULT_HEAT_SIZE}")
    parser.set_defaults(control=DEFAULT_CONTROLS, timing=True)
    return parser


def main(argv=None):
    parser = make_parser()
    args = parser.parse_args(argv)
    args.plant_rules = format_settings(LITERATURE_PLANT_RULES[args.heat_size])
    if args.csv is None and not args.report:
        args.csv = default_csv(args.heat_size)
    run_or_report(prepare_args(parser, args), mixed=True)


if __name__ == "__main__":
    main()
