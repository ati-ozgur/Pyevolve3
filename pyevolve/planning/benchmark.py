"""Reproducible TSP crossover benchmark: a fixed protocol, a resumable run log and paper-ready tables.

The protocol fixes the instances, crossovers, seeds and GA budget. Every run is one ``(instance, crossover, seed)``
triple and is scored with the TSPLIB distances (EUC_2D rounded to the nearest integer, ATT, GEO, explicit matrices),
so the tour lengths compare directly with the published optima in ``TSPLIB_OPTIMA``. Each run seeds ``random``
itself, so a run gives the same tour whether it runs alone, in parallel or after a resume.

Files in the results directory:

- ``protocol.json``: the budget and operators and the software versions. A results directory
  holds runs of one budget only; adding instances, crossovers or seeds later is fine.
- ``runs.csv``: one row per finished run (``problem, algorithm, seed, score, optimum, gap, seconds``). A rerun
  skips the runs already in it. It is also the long format of ``pyevolve_graph --cd -m -f runs.csv``.
- ``report.md``, ``table.tex``, ``cd_diagram.pdf`` / ``.png``: written by ``write_report``.

Typical use::

    from pyevolve.planning.benchmark import Protocol, run_benchmark, write_report
    run_benchmark(Protocol(), "benchmark")
    write_report("benchmark")
"""
import csv
import dataclasses
import io
import json
import math
import platform
import random
import statistics
import time
from functools import lru_cache
from pathlib import Path

from pyevolve import Consts, GSimpleGA, __version__ as pyevolve_version, cd_diagram
from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations import CrossoverG1DListTspPermutations as tsp
from pyevolve.perturbations import CrossoverG1DListTspPermutations2 as tsp2
from pyevolve.perturbations.MutatorG1DListPermutations import G1DListMutatorSwap
from pyevolve.planning.datasets import load_tsp_problem
from pyevolve.planning.parallel import run_parallel
from pyevolve.planning.tsp_helper import dict_crossoever_operators
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import GTournamentSelectorAlternative

# Optimal tour lengths published with TSPLIB (Reinelt 1991,
# http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/STSP.html); pcb442 and gr666 are also checked
# against the bundled .opt.tour files by the tests.
TSPLIB_OPTIMA = {
    "gr17": 2085,
    "gr21": 2707,
    "gr24": 1272,
    "fri26": 937,
    "bayg29": 1610,
    "dantzig42": 699,
    "att48": 10628,
    "eil51": 426,
    "berlin52": 7542,
    "st70": 675,
    "eil76": 538,
    "pr76": 108159,
    "eil101": 629,
    "lin105": 14379,
    "pr226": 80369,
    "a280": 2579,
    "pcb442": 50778,
    "att532": 27686,
    "gr666": 294358,
}

# Ten symmetric instances of 26-105 cities with every distance type of the bundled set:
# explicit matrices (fri26, bayg29), ATT (att48) and EUC_2D (the rest).
DEFAULT_INSTANCES = ("fri26", "bayg29", "att48", "eil51", "berlin52", "st70", "eil76", "pr76", "eil101", "lin105")

# The run_tsp crossovers plus the other permutation crossovers of the package
# TODO: once the 8 extra crossovers move into tsp_helper.dict_crossoever_operators (see the TODO there),
#  replace this copy by that dict.
BENCHMARK_CROSSOVERS = dict(dict_crossoever_operators)
BENCHMARK_CROSSOVERS.update({
    "CutCrossfill": tsp.G1DListCrossoverCutCrossfill,
    "OX6": tsp2.G1DListCrossoverOX6,
    "HX": tsp2.G1DListCrossoverHX,
    "SRX": tsp2.G1DListCrossoverSRX,
    "PropMC": tsp2.G1DListCrossoverPropMC,
    "TPX": tsp2.G1DListCrossoverTPX,
    "UX": tsp2.G1DListCrossoverUX,
    "CSOX": tsp2.G1DListCrossoverCSOX,
})

DEFAULT_CROSSOVERS = tuple(BENCHMARK_CROSSOVERS)

PROTOCOL_FILE = "protocol.json"
RUNS_FILE = "runs.csv"
RUN_COLUMNS = ("problem", "algorithm", "seed", "score", "optimum", "gap", "seconds")
# The settings every run of one results directory must share
BUDGET_FIELDS = ("generations", "population_size", "crossover_rate", "mutation_rate", "tournament_pool", "elitism")


@dataclasses.dataclass(frozen=True)
class Protocol:
    """What a benchmark runs: every crossover on every instance with every seed, with one GA budget.

    The GA is ``GSimpleGA`` minimizing the TSPLIB tour length: random initial tours, tournament selection
    (``GTournamentSelectorAlternative``: the shortest of ``tournament_pool`` tours drawn uniformly), the crossover
    under test, swap mutation (``pmut`` per individual) and one elite.

    Not ``GRankBestSelector`` (the ``GSimpleGA`` default up to 0.7, then named ``GRankSelector``): it always
    returns the best tour, so both parents are the same tour and a permutation crossover mostly returns it unchanged.
    """
    instances: tuple = DEFAULT_INSTANCES
    crossovers: tuple = DEFAULT_CROSSOVERS
    seeds: tuple = tuple(range(1, 11))
    generations: int = 1000
    population_size: int = 100
    crossover_rate: float = 1.0
    mutation_rate: float = 0.02
    tournament_pool: int = 3
    elitism: bool = True

    def __post_init__(self):
        unknown = [name for name in self.instances if name not in TSPLIB_OPTIMA]
        if unknown:
            raise ValueError("No known optimum for: %s (known: %s)" % (", ".join(unknown), ", ".join(TSPLIB_OPTIMA)))
        unknown = [name for name in self.crossovers if name not in BENCHMARK_CROSSOVERS]
        if unknown:
            raise ValueError("Unknown crossovers: %s (known: %s)"
                             % (", ".join(unknown), ", ".join(BENCHMARK_CROSSOVERS)))

    def tasks(self):
        """Every run as ``(instance, crossover, seed, generations, population_size, crossover_rate, ...)``."""
        budget = tuple(getattr(self, field) for field in BUDGET_FIELDS)
        return [(instance, crossover, seed) + budget
                for instance in self.instances for crossover in self.crossovers for seed in self.seeds]

    def budget(self):
        return {field: getattr(self, field) for field in BUDGET_FIELDS}


@lru_cache(maxsize=None)
def tsplib_distances(instance):
    """The TSPLIB distance matrix of a bundled instance, indexed by position ``0..n-1``."""
    problem = load_tsp_problem(instance)
    nodes = list(problem.get_nodes())
    return tuple(tuple(problem.get_weight(a, b) for b in nodes) for a in nodes)


def tour_cost(tour, distances):
    """Length of the closed tour, from the last city back to the first."""
    return sum(distances[tour[i - 1]][tour[i]] for i in range(len(tour)))


def run_one(instance, crossover, seed, generations, population_size,  # noqa: PLR0913
            crossover_rate, mutation_rate, tournament_pool, elitism):
    """One benchmark run; returns its ``runs.csv`` row. Module level so worker processes can run it."""
    distances = tsplib_distances(instance)
    distance_lists = [list(row) for row in distances]
    size = len(distances)

    random.seed(seed)
    genome = G1DList(size)
    genome.setParams(distance_matrix_list=distance_lists,
                     distance_matrix_dict={(i, j): distances[i][j] for i in range(size) for j in range(size)})
    genome.evaluator.set(lambda chromosome: tour_cost(chromosome.genomeList, distances))
    genome.initializator.set(G1DListTSPInitializatorRandom)
    genome.mutator.set(G1DListMutatorSwap)
    genome.crossover.set(BENCHMARK_CROSSOVERS[crossover])

    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setGenerations(generations)
    ga.setPopulationSize(population_size)
    ga.setCrossoverRate(crossover_rate)
    ga.setMutationRate(mutation_rate)
    ga.setElitism(elitism)
    ga.selector.set(GTournamentSelectorAlternative)
    ga.setSortType(Consts.sortType["raw"])  # the tournament compares raw tour lengths
    ga.getPopulation().setParams(tournamentPool=tournament_pool)

    start = time.perf_counter()
    ga.evolve()
    seconds = time.perf_counter() - start

    tour = ga.bestIndividual().genomeList
    if sorted(tour) != list(range(size)):
        raise AssertionError("%s returned an invalid tour on %s (seed %s)" % (crossover, instance, seed))
    score = tour_cost(tour, distances)
    optimum = TSPLIB_OPTIMA[instance]
    return {"problem": instance, "algorithm": crossover, "seed": seed, "score": score, "optimum": optimum,
            "gap": round(100.0 * (score - optimum) / optimum, 4), "seconds": round(seconds, 3)}


def _write_protocol(results_directory, protocol):
    """Write ``protocol.json``, or check that the directory's runs used the same budget."""
    path = results_directory / PROTOCOL_FILE
    if path.exists():
        recorded = json.loads(path.read_text())
        if recorded["budget"] != protocol.budget():
            raise ValueError("%s holds runs with the budget %s, not %s; use another results directory"
                             % (results_directory, recorded["budget"], protocol.budget()))
        return
    record = {
        "budget": protocol.budget(),
        "ga": "GSimpleGA: random initial tours, GTournamentSelectorAlternative on raw tour length, "
              "swap mutation, elitism replacement %d" % (Consts.CDefGAElitismReplacement,),
        "scoring": "TSPLIB tour length; gap = 100 * (score - optimum) / optimum",
        "pyevolve": pyevolve_version,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    path.write_text(json.dumps(record, indent=2) + "\n")


def read_runs(results_directory):
    """The rows of ``runs.csv`` with numeric fields converted; ``[]`` when there is none."""
    path = Path(results_directory) / RUNS_FILE
    if not path.exists():
        return []
    with open(path, newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        row["seed"] = int(row["seed"])
        for column in ("score", "optimum", "gap", "seconds"):
            row[column] = float(row[column])
    return rows


def _append_run(path, row):
    """Append one row, writing the header first when the file is new."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    if not path.exists():
        writer.writerow(RUN_COLUMNS)
    writer.writerow([row[column] for column in RUN_COLUMNS])
    with open(path, "a", newline="") as file:
        file.write(buffer.getvalue())


def run_benchmark(protocol, results_directory, workers=None, progress=print):
    """Run every task of *protocol* that is not in ``runs.csv`` yet; return all rows of ``runs.csv``.

    ### Parameters

    - `protocol`: a ``Protocol``
    - `results_directory`: where ``protocol.json`` and ``runs.csv`` live; created if missing
    - `workers`: worker processes, see ``pyevolve.planning.run_parallel``
    - `progress`: called with one line of text per finished run (``None`` for silence)
    """
    results_directory = Path(results_directory)
    results_directory.mkdir(parents=True, exist_ok=True)
    _write_protocol(results_directory, protocol)

    done = {(row["problem"], row["algorithm"], row["seed"]) for row in read_runs(results_directory)}
    tasks = [task for task in protocol.tasks() if task[:3] not in done]
    if progress:
        progress("%d runs in the protocol, %d already done, %d to run"
                 % (len(protocol.tasks()), len(protocol.tasks()) - len(tasks), len(tasks)))
    for number, row in enumerate(run_parallel(run_one, tasks, workers), start=1):
        _append_run(results_directory / RUNS_FILE, row)
        if progress:
            progress("[%d/%d] %s %s seed %d: %g (gap %.2f%%, %.1f s)"
                     % (number, len(tasks), row["problem"], row["algorithm"], row["seed"], row["score"],
                        row["gap"], row["seconds"]))
    return read_runs(results_directory)


def summarize(rows):
    """``{problem: {algorithm: (mean gap, standard deviation, runs)}}`` over the seeds."""
    gaps = {}
    for row in rows:
        gaps.setdefault(row["problem"], {}).setdefault(row["algorithm"], []).append(row["gap"])
    return {problem: {algorithm: (statistics.fmean(values), statistics.stdev(values) if len(values) > 1 else 0.0,
                                  len(values))
                      for algorithm, values in by_algorithm.items()}
            for problem, by_algorithm in gaps.items()}


def _ordered(rows, protocol_order, key):
    """The names in *rows*, in protocol order first (instances by size), then any others alphabetically."""
    names = {row[key] for row in rows}
    ordered = [name for name in protocol_order if name in names]
    return ordered + sorted(names - set(ordered))


def _instances_and_algorithms(rows):
    sizes = {name: len(tsplib_distances(name)) for name in {row["problem"] for row in rows}}
    instances = sorted(sizes, key=lambda name: (sizes[name], name))
    return instances, _ordered(rows, BENCHMARK_CROSSOVERS, "algorithm"), sizes


def compare(rows, alpha=0.05):
    """Friedman / Nemenyi comparison of the algorithms over the instances (mean gap per instance)."""
    table = cd_diagram.build_score_table((row["problem"], row["algorithm"], row["gap"]) for row in rows)
    return cd_diagram.compute_cd(table, minimize=True, alpha=alpha)


def markdown_report(rows, alpha=0.05):
    """The results as Markdown: mean gap (std) per instance and crossover, best in bold, then the ranks."""
    summary = summarize(rows)
    instances, algorithms, sizes = _instances_and_algorithms(rows)
    seeds = sorted({row["seed"] for row in rows})
    lines = ["Mean gap to the optimum in %% (standard deviation) over %d seeds (%s); best per instance in bold."
             % (len(seeds), ", ".join(str(seed) for seed in seeds)), ""]
    lines.append("| Instance | n | Optimum | " + " | ".join(algorithms) + " |")
    lines.append("|---|---:|---:|" + "---:|" * len(algorithms))
    for instance in instances:
        cells = summary[instance]
        best = min(mean for mean, _, _ in cells.values())
        row = []
        for algorithm in algorithms:
            if algorithm not in cells:
                row.append("–")
                continue
            mean, std, _ = cells[algorithm]
            text = "%.2f (%.2f)" % (mean, std)
            row.append("**%s**" % text if math.isclose(mean, best) else text)
        lines.append("| %s | %d | %d | %s |" % (instance, sizes[instance], TSPLIB_OPTIMA[instance], " | ".join(row)))

    result = compare(rows, alpha)
    if len(result.average_ranks) >= 2 and len(result.problems) >= 2:
        ranks = result.average_ranks
        lines.append("| **Average rank** | | | " + " | ".join(
            "%.2f" % ranks[algorithm] if algorithm in ranks else "–" for algorithm in algorithms) + " |")
        lines.extend(["", "```", cd_diagram.format_cd_report(result), "```"])
    return "\n".join(lines) + "\n"


def latex_table(rows, alpha=0.05):
    """A booktabs ``table`` with the same content as ``markdown_report`` (needs ``\\usepackage{booktabs}``)."""
    summary = summarize(rows)
    instances, algorithms, sizes = _instances_and_algorithms(rows)
    seeds = sorted({row["seed"] for row in rows})
    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        r"\caption{Mean gap to the optimum in \%% (standard deviation) over %d seeds; best per instance in bold.}"
        % len(seeds),
        r"\label{tab:tsp-crossover-benchmark}",
        r"\resizebox{\textwidth}{!}{%",
        r"\begin{tabular}{lrr" + "r" * len(algorithms) + "}",
        r"\toprule",
        "Instance & $n$ & Optimum & " + " & ".join(algorithms) + r" \\",
        r"\midrule",
    ]
    for instance in instances:
        cells = summary[instance]
        best = min(mean for mean, _, _ in cells.values())
        row = []
        for algorithm in algorithms:
            if algorithm not in cells:
                row.append("--")
                continue
            mean, std, _ = cells[algorithm]
            text = "%.2f (%.2f)" % (mean, std)
            row.append(r"\textbf{%s}" % text if math.isclose(mean, best) else text)
        lines.append("%s & %d & %d & %s \\\\" % (instance, sizes[instance], TSPLIB_OPTIMA[instance], " & ".join(row)))
    result = compare(rows, alpha)
    if len(result.average_ranks) >= 2 and len(result.problems) >= 2:
        lines.append(r"\midrule")
        lines.append(r"Average rank & & & " + " & ".join(
            "%.2f" % result.average_ranks[algorithm] if algorithm in result.average_ranks else "--"
            for algorithm in algorithms) + r" \\")
    lines.extend([r"\bottomrule", r"\end{tabular}}", r"\end{table}"])
    return "\n".join(lines) + "\n"


def write_report(results_directory, alpha=0.05):
    """Write ``report.md``, ``table.tex`` and (with matplotlib) ``cd_diagram.pdf`` / ``.png``; return the report.

    Needs at least two instances that every crossover ran on for the rank statistics and the CD diagram.
    """
    results_directory = Path(results_directory)
    rows = read_runs(results_directory)
    if not rows:
        raise ValueError("No runs in %s" % (results_directory / RUNS_FILE,))
    protocol_path = results_directory / PROTOCOL_FILE
    header = ["# TSP crossover benchmark", ""]
    if protocol_path.exists():
        header.extend(["```json", protocol_path.read_text().strip(), "```", ""])
    report = "\n".join(header) + markdown_report(rows, alpha)
    (results_directory / "report.md").write_text(report)
    (results_directory / "table.tex").write_text(latex_table(rows, alpha))

    result = compare(rows, alpha)
    if len(result.average_ranks) >= 2 and len(result.problems) >= 2:
        try:
            from pyevolve.graph import graph_cd_diagram
        except ImportError:
            return report
        note = None
        if result.friedman.f_pvalue > alpha:
            note = "Friedman test: no significant difference (p = %.3g > %g)" % (result.friedman.f_pvalue, alpha)
        for extension in ("pdf", "png"):
            graph_cd_diagram(result.average_ranks, result.cd, result.cliques, note,
                             str(results_directory / ("cd_diagram." + extension)))
    return report
