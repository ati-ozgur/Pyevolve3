"""Repeat the experiments of Dalkılıç, Özgür and Erdem (2025), Evolutionary Intelligence 18, 40.

Every run uses the engine, the crossovers and the mutator of 2024, taken from the git history of this repository.
Only the selectors have two versions:

- `code`: the selectors of the code of 2024, which give exactly the published results
- `article`: the selectors as the text of the article describes them (`article_selectors.py`)

Every finished run is one line of the results file, and a run that is already there is not repeated.

    python articleReproduce/eebs_2025/run.py --problem gr21 berlin52 --crossover PMX
    python articleReproduce/eebs_2025/report.py eebs_2025_results.csv
"""
import argparse
import collections
import collections.abc
import csv
import functools
import importlib.util
import io
import math
import multiprocessing
import os
import random
import subprocess
import sys
import tarfile
import time
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
REPOSITORY = FOLDER.parent.parent
ENGINE_COMMIT = "8ee9c8c"  # 2024-10-17, "Experiment results added": the code and the results of the article
ENGINE = FOLDER / ".engine_2024"
PUBLISHED = FOLDER / "published_results.csv"

SYMMETRIC = ("gr21", "fri26", "bayg29", "dantzig42", "eil51", "berlin52", "pr76", "lin105", "pr226", "a280", "att532")
ASYMMETRIC = ("br17", "ftv33", "ftv35", "ftv38", "p43", "ftv44", "ftv47", "ry48p", "ft53", "ftv55", "ftv64", "ft70",
              "ftv70", "kro124p", "ftv170", "rbg323", "rbg358", "rbg403", "rbg443")
PROBLEMS = SYMMETRIC + ASYMMETRIC
CROSSOVERS = ("PMX", "OX", "CX")
SELECTORS = ("ERS", "LRS", "FPS", "TS", "SRS", "NTS", "EEBS")
VERSIONS = ("code", "article")
FIRST_SEED = 1001
FIELDS = ("crossover", "problem", "selector", "version", "seed", "best", "seconds")

POPULATION = 80
GENERATIONS = 1000
MUTATION_RATE = 0.02
SELECTIONS_PER_RUN = 81081  # of the runs of 2024; the weights of EEBS went on from one seed to the next


def extract_engine():
    """Copy the package of 2024 out of the git history, once"""
    if (ENGINE / "pyevolve" / "__init__.py").exists():
        return
    command = ["git", "-C", str(REPOSITORY), "archive", ENGINE_COMMIT, "pyevolve"]
    result = subprocess.run(command, capture_output=True, check=False)
    if result.returncode:
        sys.exit(f"The commit {ENGINE_COMMIT} is not in this clone; get the whole history with: git fetch --unshallow")
    with tarfile.open(fileobj=io.BytesIO(result.stdout)) as archive:
        # the safe filter exists in the newer versions of every Python
        archive.extractall(ENGINE, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))


@functools.lru_cache(maxsize=None)
def engine():
    """The modules of 2024; only worker processes call this, because the name `pyevolve` is then the old package"""
    collections.Callable = collections.abc.Callable  # Python 3.10 removed the old name
    sys.path.insert(0, str(ENGINE))
    import pyevolve
    from pyevolve import Consts, GSimpleGA
    from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
    from pyevolve.perturbations import CrossoverG1DListPermutations, MutatorG1DListPermutations
    from pyevolve.representations import G1DList
    from pyevolve.selections import SelectionRank, Selectors
    if Path(pyevolve.__file__).resolve().parent.parent != ENGINE:
        raise RuntimeError(f"imported {pyevolve.__file__} and not the engine of 2024")
    return argparse.Namespace(
        Consts=Consts, GSimpleGA=GSimpleGA.GSimpleGA, G1DList=G1DList.G1DList, SelectionRank=SelectionRank,
        initializator=G1DListTSPInitializatorRandom, mutator=MutatorG1DListPermutations.G1DListMutatorDisplacement,
        crossovers={"PMX": CrossoverG1DListPermutations.G1DListCrossoverPMX,
                    "OX": CrossoverG1DListPermutations.G1DListCrossoverOX,
                    "CX": CrossoverG1DListPermutations.G1DListCrossoverCycle},
        selectors={"ERS": SelectionRank.SelectorExponentialRanking, "LRS": SelectionRank.SelectorLinearRanking,
                   "FPS": SelectionRank.SelectorFitnessProportional, "TS": Selectors.GTournamentSelector,
                   "SRS": SelectionRank.SelectorSplitRanking, "NTS": SelectionRank.SelectorNewTournament,
                   "EEBS": SelectionRank.SelectorProposed})


@functools.lru_cache(maxsize=None)
def distances(problem):
    """The distances of the article: exact Euclidean distances if the instance has coordinates, else its own matrix"""
    package = REPOSITORY / "pyevolve" / "planning"
    spec = importlib.util.spec_from_file_location("tsplib_reader", package / "tsplib.py")
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    instance = reader.parse_tsplib((package / "data" / "tsp" / f"{problem}.tsp").read_text())
    nodes = list(instance.get_nodes())
    if instance.node_coords:
        points = [instance.node_coords[node] for node in nodes]
        return [[math.dist(a, b) for b in points] for a in points]
    return [[instance.get_weight(a, b) for b in nodes] for a in nodes]


@functools.lru_cache(maxsize=None)
def published_eebs_weights(seed):
    """The exploitation and exploration weight (names of the code of 2024) that the runs before this seed left"""
    low, high = 0.2, 0.8
    for _ in range(SELECTIONS_PER_RUN * max(0, seed - FIRST_SEED)):
        if low < high:
            low, high = min(1.0, low * 1.1), max(0.1, high * 0.9)
        elif low > high:
            low, high = max(0.1, low * 0.9), min(1.0, high * 1.1)
    return low, high


def make_selector(name, version, seed):
    if version == "article":
        sys.path.insert(0, str(FOLDER))
        from article_selectors import article_selector
        return article_selector(name)
    old = engine()
    if name == "EEBS":
        old.SelectionRank.exploitation_weight, old.SelectionRank.exploration_weight = published_eebs_weights(seed)
    return old.selectors[name]


def run(task):
    """One GA run; the result is one line of the results file"""
    crossover, problem, selector, version, seed = task
    old = engine()
    matrix = distances(problem)
    size = len(matrix)

    def tour_length(chromosome):
        tour = chromosome.getInternalList()
        total = 0
        for index in range(size):  # in the order of the old program, so that the sum has the same rounding
            total += matrix[tour[index]][tour[(index + 1) % size]]
        return total

    random.seed(seed)
    genome = old.G1DList(size)
    genome.evaluator.set(tour_length)
    genome.initializator.set(old.initializator)
    genome.crossover.set(old.crossovers[crossover])
    genome.mutator.set(old.mutator)
    ga = old.GSimpleGA(genome)
    ga.setGenerations(GENERATIONS)
    ga.setMinimax(old.Consts.minimaxType["minimize"])
    ga.setCrossoverRate(1.0)
    ga.setMutationRate(MUTATION_RATE)
    ga.setPopulationSize(POPULATION)
    ga.selector.set(make_selector(selector, version, seed))
    last = []
    # the published value is the best tour of the last call, one generation before the end
    ga.stepCallback.set(lambda engine_now: last.__setitem__(slice(None), [engine_now.bestIndividual().getRawScore()]))
    start = time.perf_counter()
    ga.evolve(freq_stats=0)
    return (*task, round(last[0], 6), round(time.perf_counter() - start, 2))


def expected_seconds():
    """The mean time of a run of 2024 for every crossover and problem, to share the work fairly"""
    times = collections.defaultdict(list)
    with open(PUBLISHED, newline="") as csv_file:
        for row in csv.DictReader(csv_file):
            times[row["crossover"], row["problem"]].append(float(row["seconds"]))
    return {key: sum(values) / len(values) for key, values in times.items()}


def make_tasks(args):
    """All chosen runs, the slow ones first; a shard is every N-th of them, so all shards need about the same time"""
    seconds = expected_seconds()
    tasks = [(crossover, problem, selector, version, seed) for crossover in args.crossover for problem in args.problem
             for selector in args.selector for version in args.version for seed in args.seeds]
    tasks.sort(key=lambda task: -seconds[task[0], task[1]])
    number, count = args.shard
    return tasks[number - 1::count]


def parse_shard(text):
    number, count = (int(part) for part in text.split("/"))
    if not 1 <= number <= count:
        raise argparse.ArgumentTypeError(f"{text}: use K/N with K from 1 to N")
    return number, count


def parse_seeds(text):
    first, _, last = text.partition("-")
    return range(int(first), int(last or first) + 1)


def parse_args(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name, choices in (("crossover", CROSSOVERS), ("problem", PROBLEMS), ("selector", SELECTORS),
                          ("version", VERSIONS)):
        parser.add_argument(f"--{name}", nargs="+", choices=choices, default=choices, metavar=name.upper(),
                            help=f"default: all ({' '.join(choices)})")
    parser.add_argument("--seeds", type=parse_seeds, default=range(1001, 1031), help="default: 1001-1030")
    parser.add_argument("--shard", type=parse_shard, default=(1, 1), help="K/N: only the K-th of N parts of the runs")
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    parser.add_argument("--csv", type=Path, default=Path("eebs_2025_results.csv"))
    return parser.parse_args(arguments)


def finished_tasks(path):
    if not path.exists():
        return set()
    with open(path, newline="") as csv_file:
        return {(row["crossover"], row["problem"], row["selector"], row["version"], int(row["seed"]))
                for row in csv.DictReader(csv_file)}


def main():
    args = parse_args()
    extract_engine()
    done = finished_tasks(args.csv)
    tasks = [task for task in make_tasks(args) if task not in done]
    print(f"{len(tasks)} runs with {args.workers} workers, {len(done)} runs are already in {args.csv}", flush=True)
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    with open(args.csv, "a", newline="") as csv_file, multiprocessing.Pool(args.workers) as pool:
        writer = csv.writer(csv_file, lineterminator="\n")
        if not csv_file.tell():
            writer.writerow(FIELDS)
        for number, row in enumerate(pool.imap_unordered(run, tasks), 1):
            writer.writerow(row)
            csv_file.flush()
            if number % 100 == 0 or number == len(tasks):
                print(f"{number} of {len(tasks)} runs", flush=True)


if __name__ == "__main__":
    main()
