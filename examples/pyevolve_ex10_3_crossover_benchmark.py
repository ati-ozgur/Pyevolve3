"""TSP crossover benchmark with a fixed protocol, for results that can go into a paper.

**The idea.**
Lesson 10.1 compares methods on one problem, but a method that is best there can be bad on the next one.
So this program runs every method on many problems, and gives it a rank on each: 1 for the best, 2 for the second one, and so on.
The *Friedman test* asks if the average ranks differ by more than luck, and the *critical difference diagram* shows which methods do.
Methods that are connected by a bar are not significantly different.
One problem counts once, no matter how many runs it has: 10 problems with 10 seeds are not 100 problems.

**The protocol.**
Every crossover runs on every instance with every seed under one GA budget; the tour lengths are TSPLIB lengths, so the gaps compare with the published optima.
The default protocol: all 31 permutation crossovers of the package (the 11 ``run_tsp`` ones plus CX1, CutCrossfill, OX6, HX, SRX, PropMC, TPX, CSOX, CSRX, ICX, CX2, UPMX, PPX, UPPX, PBX, DPX, GSX, UHX, EAX and GPX2) on ten TSPLIB instances of 26-105 cities, seeds 1-10, 1000 generations of 100 tours, with tournament selection and swap mutation (3100 runs, about 5 CPU-hours: roughly 40-45 minutes on 8 cores).

Runs are appended to ``<results-dir>/runs.csv`` as they finish and a rerun skips the finished ones, so an interrupted benchmark resumes where it stopped.
At the end ``report.md``, ``table.tex`` (booktabs) and the critical difference diagram ``cd_diagram.pdf`` / ``.png`` are written (Friedman test and Nemenyi post-hoc test over the instances, Demšar 2006).

Usage::

    python examples/pyevolve_ex10_3_crossover_benchmark.py                    # the full protocol
    python examples/pyevolve_ex10_3_crossover_benchmark.py --quick            # a two-minute smoke run
    python examples/pyevolve_ex10_3_crossover_benchmark.py --crossovers OX ERX IGX --workers 4
    python examples/pyevolve_ex10_3_crossover_benchmark.py --report-only      # rewrite the report
"""  # noqa: E501
import argparse
import sys

from pyevolve.planning.benchmark import (
    BENCHMARK_CROSSOVERS,
    DEFAULT_CROSSOVERS,
    DEFAULT_INSTANCES,
    TSPLIB_OPTIMA,
    Protocol,
    run_benchmark,
    write_report,
)

QUICK = {"instances": ("fri26", "att48", "eil51", "st70"), "seeds": (1, 2, 3), "generations": 100,
         "population_size": 50}


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--results-dir", default=None,
                        help="directory of protocol.json, runs.csv and the report "
                             "(default: benchmark, or benchmark_quick with --quick)")
    parser.add_argument("--instances", nargs="+", default=None, metavar="NAME",
                        help="TSPLIB instances (default: %s; known: %s)"
                             % (" ".join(DEFAULT_INSTANCES), " ".join(TSPLIB_OPTIMA)))
    parser.add_argument("--crossovers", nargs="+", default=None, metavar="NAME",
                        help="crossovers, or 'all' (default: all of %s)" % (" ".join(DEFAULT_CROSSOVERS),))
    parser.add_argument("--seeds", nargs="+", type=int, default=None, help="random seeds (default: 1 to 10)")
    parser.add_argument("--generations", type=int, default=None, help="generations per run (default: 1000)")
    parser.add_argument("--population-size", type=int, default=None, help="population size (default: 100)")
    parser.add_argument("--mutation-rate", type=float, default=None, help="swap mutation rate (default: 0.02)")
    parser.add_argument("--quick", action="store_true",
                        help="a small protocol to try things out: 4 instances, 3 seeds, 100 generations of 50")
    parser.add_argument("--workers", type=int, default=None, help="worker processes (default: all cores)")
    parser.add_argument("--alpha", type=float, default=0.05, help="significance level (default: 0.05)")
    parser.add_argument("--report-only", action="store_true", help="only rewrite the report from runs.csv")
    return parser.parse_args(argv)


def build_protocol(args):
    settings = dict(QUICK) if args.quick else {}
    if args.crossovers == ["all"]:
        args.crossovers = list(BENCHMARK_CROSSOVERS)
    for field, value in (("instances", args.instances), ("crossovers", args.crossovers), ("seeds", args.seeds)):
        if value is not None:
            settings[field] = tuple(value)
    for field, value in (("generations", args.generations), ("population_size", args.population_size),
                         ("mutation_rate", args.mutation_rate)):
        if value is not None:
            settings[field] = value
    return Protocol(**settings)


def main(argv=None):
    args = parse_args(argv)
    results_dir = args.results_dir or ("benchmark_quick" if args.quick else "benchmark")
    if not args.report_only:
        try:
            protocol = build_protocol(args)
        except ValueError as error:
            sys.exit(str(error))
        run_benchmark(protocol, results_dir, workers=args.workers)
    print(write_report(results_dir, alpha=args.alpha))
    print("Report, LaTeX table and CD diagram written to %s/" % (results_dir,))


if __name__ == "__main__":
    main()
