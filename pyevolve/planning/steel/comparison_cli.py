"""
The command line of the steel crossover comparisons (examples 14 and 15): :func:`build_parser`, :func:`prepare_args` and :func:`run_or_report`.
"""  # noqa: E501

import argparse
import json
import sys

from pyevolve.planning.steel import COLOR_OPTIONS
from pyevolve.planning.steel.comparison import (
    COST_DEFAULTS,
    CROSSOVERS,
    DEFAULT_CSV,
    EXTERNAL_GROUPS,
    GA_DEFAULTS,
    HARDNESS_OPTIONS,
    PLANT_RULE_DEFAULTS,
    SETUPS,
    SORTED_SHARES,
    SPLIT_GA,
    ARTICLE_CROSSOVERS,
    default_csv,
    format_settings,
    merge_databases,
    parse_minutes,
    parse_seeds,
    parse_settings,
    parse_shard,
    parse_sorted_shares,
    read_csv_rows,
    run,
    select_crossovers,
    selected_datasets,
)
from pyevolve.planning.steel.comparison_report import CD_AGGREGATES, draw_coffins, print_report


def build_parser(description, dataset_default="article", dataset_help=None, crossover_default="article",  # noqa: PLR0913
                 plant_rules=True):
    """The command line examples 14 and 15 share; ``dataset_default`` / ``dataset_help`` set ``--dataset``, ``crossover_default`` ``--crossover``; ``plant_rules=False`` leaves out ``--plant-rules`` (example 15 sets them by heat size)."""  # noqa: E501
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--dataset", default=dataset_default,
                        help=dataset_help or "dataset names or unique parts of them, separated by spaces or commas "
                                             "(e.g. \"80 200\"), all or article (the default)")
    parser.add_argument("--mode", default="all", help="direct, order or all")
    parser.add_argument("--crossover", default=crossover_default,
                        help=f"crossovers of {list(CROSSOVERS)} (or unique parts of the names), separated by spaces "
                             f"or commas, all, article or article-2026-12-14 (both: {' '.join(ARTICLE_CROSSOVERS)}; "
                             f"default {crossover_default})")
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
    if plant_rules:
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
    parser.add_argument("--control", metavar="CROSSOVER",
                        help="also compare every crossover with each of these control crossovers (names separated by "
                             "spaces or commas, e.g. \"heat none\") per GA setup and mode, over the datasets: Friedman "
                             "test, then Holm and Bonferroni-Dunn (Demsar 2006), on the cost and with --timing also on "
                             "the time in the crossover")
    parser.add_argument("--control-csv", metavar="FILE", help="with --control: write every test to this CSV file")
    parser.add_argument("--timing", action="store_true",
                        help="also report the time spent in the crossovers (table, CD comparisons and, with "
                             "--control, comparisons with the controls on that time)")
    return parser


def prepare_args(parser, args):
    """Turn the text options of ``args`` into values (settings, seeds, shares) and check them; ``parser.error`` on bad ones."""  # noqa: E501
    args.plant_rules = parse_settings(args.plant_rules, PLANT_RULE_DEFAULTS, "plant-rules")
    args.costs = parse_settings(args.costs, COST_DEFAULTS, "costs")
    if "sorted_share" in args.ga:
        parser.error("--ga: sorted_share is now --sorted-share (several shares, one GA setup each)")
    if "random_crossover_rate" in args.ga:
        parser.error("--ga: random_crossover_rate is now crossover_rate, the rate of every GA setup; the setting of "
                     f"the v4 and article-2026-12-14 runs is {SPLIT_GA!r}")
    args.ga = parse_settings(args.ga, GA_DEFAULTS, "ga")
    args.seeds = parse_seeds(args.seeds)
    args.sorted_share = parse_sorted_shares(args.sorted_share)
    if not 0 < args.alpha < 1:
        parser.error("--alpha must be between 0 and 1")
    if args.db_frequency < 1:
        parser.error("--db-frequency must be at least 1")
    if args.merge_db and len(args.merge_db) < 2:
        parser.error("--merge-db needs a target and at least one source")
    return args


def run_or_report(args, mixed=False):
    """Do what ``args`` asks: list the crossovers, merge databases, or run the comparison (resuming ``--csv``) or read ``--report`` files, then print the report and draw the figures.

    ``mixed``: the datasets may come from different sources (example 15); the report then lists the sources.
    """  # noqa: E501
    if args.list_crossovers:
        print(json.dumps(select_crossovers(args.crossover)))
        return
    if args.merge_db:
        merge_databases(args.merge_db[0], args.merge_db[1:])
        print(f"merged {len(args.merge_db) - 1} database(s) into {args.merge_db[0]}")
        return
    args.mixed_sources = mixed
    if args.csv is None and not args.report:
        args.csv = default_csv(selected_datasets(args))
    pairwise = select_crossovers(args.pairwise) if args.pairwise else None
    controls = select_crossovers(args.control) if args.control else None
    rows = read_csv_rows(args.report) if args.report else run(args)
    out = sys.stdout  # looked up now, so a redirected stdout gets the report
    print_report(rows, out, cd_image=args.cd_diagram, alpha=args.alpha, aggregate=args.cd_aggregate,
                 pairwise=pairwise, pairwise_csv=args.pairwise_csv, mixed=mixed, controls=controls,
                 control_csv=args.control_csv, timing=args.timing)
    if args.coffin_dir:
        draw_coffins(rows, args.coffin_dir, color_by=args.coffin_color, y=args.coffin_y, out=out)
