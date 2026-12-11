"""
The eight-queens problem solved with every permutation crossover

Place eight queens on a chessboard so that no two attack each other.
As in the eight-queens example of Eiben and Smith (*Introduction to Evolutionary Computing*), a board is a permutation of the rows 0-7: the queen of column `i` stands in row `board[i]`, so no two queens share a row or a column, and only diagonal attacks are left.
The penalty of a queen is the number of queens it attacks, the penalty of a board the sum over its queens (twice the number of attacking pairs), and the GA minimizes it; a board with penalty 0 is a solution.

The example solves the problem with each of the 31 crossovers of `pyevolve.planning.PERMUTATION_CROSSOVERS`, with CutCrossfill as Eiben and Smith fill it (`cutcrossfill_after_cut=True`, "CutCrossfill (E&S)") and with no crossover at all ("none", children are copies of their parents), over `SEEDS` (50) runs each: population `POPULATION_SIZE` (20), crossover rate 1.0, swap mutation with probability 0.2 per child, linear ranking selection (the `GSimpleGA` default) with elitism, at most `GENERATIONS` (500) generations, stopping as soon as a board has penalty 0.
With a population of 100 (Eiben and Smith's) a random first population often already holds a solution (92 of the 40320 boards are solutions), and every crossover needs only a few generations; the small population makes the crossovers' differences visible.

The distance-aware crossovers (GX, IGX, SCX, CSOX, SRX, CSRX, DPX, UHX, EAX, GPX2) need distances between "cities", here rows: the distance from row `a` to row `b` is 1 when queens in rows `a` and `b` of neighbouring columns attack each other (`|a - b| == 1`) and 0 otherwise, so these crossovers prefer to put rows that do not attack next to each other.

It prints a table with, per crossover, the runs that found a solution, the generations they needed (median, mean and the slowest run) and the mean time of a run, and writes `eight_queens_crossovers.png` to the current directory (needs matplotlib, the `graph` extra): the share of solved runs and the generations each solved run needed, per crossover.
The runs are spread over the CPU cores (`WORKERS`); every run seeds `random` itself, so the results do not depend on the number of workers.

Every crossover finds a solution in every run; what differs is how many generations it needs.
The docs page [Eight queens: every crossover compared](eight_queens.qmd) runs this example when the docs are built and shows its table and figure.
The distance-aware crossovers are usually the fastest, but their "distances" are part of the penalty, so they get knowledge of the problem that the blind crossovers do not have.
"""  # noqa: E501
import random
import statistics
import time

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations.MutatorG1DListPermutations import G1DListMutatorSwap
from pyevolve.planning.parallel import run_parallel
from pyevolve.planning.tsp_helper import PERMUTATION_CROSSOVERS
from pyevolve.representations.G1DList import G1DList

BOARD_SIZE = 8
SEEDS = range(1, 51)
GENERATIONS = 500
POPULATION_SIZE = 20
MUTATION_RATE = 0.2
WORKERS = None  # None: all CPU cores; 1: run in this process
FIGURE = "eight_queens_crossovers.png"

ES_CUTCROSSFILL = "CutCrossfill (E&S)"
NO_CROSSOVER = "none"
ALGORITHMS = [*PERMUTATION_CROSSOVERS, ES_CUTCROSSFILL, NO_CROSSOVER]


def queens_penalty(board):
    """Sum over the queens of the number of queens each attacks (only diagonals: ``board`` is a permutation)."""
    penalty = 0
    for i in range(len(board)):
        for j in range(i + 1, len(board)):
            if abs(board[i] - board[j]) == j - i:
                penalty += 2
    return penalty


def attack_distances(size):
    """Row-to-row "distances" for the distance-aware crossovers: 1 when queens in neighbouring columns attack."""
    return [[1 if abs(a - b) == 1 else 0 for b in range(size)] for a in range(size)]


def no_crossover(genome, **args):
    """Children are copies of the parents (the baseline without recombination)."""
    sister = args["mom"].clone()
    brother = args["dad"].clone() if args["count"] == 2 else None
    return sister, brother


def solve(algorithm, seed):
    """One GA run; returns ``(algorithm, seed, solved, generations, seconds)``."""
    random.seed(seed)
    genome = G1DList(BOARD_SIZE)
    genome.setParams(bestrawscore=0, rounddecimal=0, distance_matrix_list=attack_distances(BOARD_SIZE),
                     cutcrossfill_after_cut=algorithm == ES_CUTCROSSFILL)
    genome.evaluator.set(lambda chromosome: queens_penalty(chromosome.genomeList))
    genome.initializator.set(G1DListTSPInitializatorRandom)
    genome.mutator.set(G1DListMutatorSwap)
    if algorithm == NO_CROSSOVER:
        genome.crossover.set(no_crossover)
    elif algorithm == ES_CUTCROSSFILL:
        genome.crossover.set(PERMUTATION_CROSSOVERS["CutCrossfill"])
    else:
        genome.crossover.set(PERMUTATION_CROSSOVERS[algorithm])

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.terminationCriteria.set(GSimpleGA.RawScoreCriteria)
    ga.setPopulationSize(POPULATION_SIZE)
    ga.setGenerations(GENERATIONS)
    ga.setCrossoverRate(1.0)
    ga.setMutationRate(MUTATION_RATE)

    start = time.perf_counter()
    ga.evolve()
    seconds = time.perf_counter() - start
    best = ga.bestIndividual()
    solved = queens_penalty(best.genomeList) == 0
    return algorithm, seed, solved, ga.getCurrentGeneration(), seconds


def summarize(results):
    """Per algorithm: solved runs, generations of the solved runs, mean seconds; sorted fastest first."""
    rows = []
    for algorithm in ALGORITHMS:
        runs = [run for run in results if run[0] == algorithm]
        generations = [run[3] for run in runs if run[2]]
        rows.append({
            "algorithm": algorithm,
            "solved": len(generations),
            "runs": len(runs),
            "generations": generations,
            "median": statistics.median(generations) if generations else float("inf"),
            "mean": statistics.mean(generations) if generations else float("inf"),
            "max": max(generations) if generations else float("inf"),
            "seconds": statistics.mean(run[4] for run in runs),
        })
    rows.sort(key=lambda row: (-row["solved"], row["median"], row["mean"]))
    return rows


def print_table(rows):
    print("| crossover | solved | median generations | mean generations | slowest solved run | mean time (s) |")
    print("|---|---:|---:|---:|---:|---:|")
    for row in rows:
        print("| %s | %d/%d | %g | %.1f | %g | %.2f |" % (row["algorithm"], row["solved"], row["runs"], row["median"],
                                                         row["mean"], row["max"], row["seconds"]))


def make_figure(rows):
    """Two panels sharing the crossover axis: the share of solved runs, and the generations of every solved run."""
    import matplotlib.pyplot as plt
    import matplotlib.ticker

    series, text, muted, grid = "#257de0", "#191919", "#666666", "#e5e5e5"
    names = [row["algorithm"] for row in rows][::-1]
    positions = range(len(names))
    figure, (left, right) = plt.subplots(1, 2, sharey=True, figsize=(10, 0.32 * len(names) + 1.6),
                                         gridspec_kw={"width_ratios": [1, 3]})

    shares = [100 * row["solved"] / row["runs"] for row in rows][::-1]
    left.barh(positions, shares, height=0.6, color=series)
    left.set_xlim(0, 100)
    left.set_xlabel("solved runs (%)", color=muted)
    left.set_yticks(list(positions), names, color=text)

    generations = [row["generations"] for row in rows][::-1]
    jitter = random.Random(0)
    for position, values in zip(positions, generations):
        right.scatter(values, [position + jitter.uniform(-0.18, 0.18) for _ in values], s=12, color=series, alpha=0.45,
                      linewidths=0)
        if values:
            right.plot([statistics.median(values)] * 2, [position - 0.32, position + 0.32], color=text, linewidth=2)
    right.set_xscale("log")
    right.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda value, _: "%g" % value))
    right.set_xlabel("generations run until a solution was found (each dot a run, bar the median; log scale)",
                     color=muted)

    for axis in (left, right):
        axis.grid(axis="x", color=grid, linewidth=0.8)
        axis.set_axisbelow(True)
        axis.tick_params(colors=muted, length=0)
        for spine in axis.spines.values():
            spine.set_visible(False)
    figure.suptitle("Eight queens: %d runs per crossover" % rows[0]["runs"], color=text, x=0.02, ha="left")
    figure.tight_layout()
    return figure


def draw_figure(rows, path):
    """Writes the figure of ``make_figure`` to ``path``."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed (pip install pyevolve[graph]); no figure written")
        return
    figure = make_figure(rows)
    figure.savefig(path, dpi=150)
    plt.close(figure)
    print("figure written to %s" % path)


def run_all(workers=WORKERS):
    """Every algorithm over every seed; returns the rows of ``summarize``."""
    tasks = [(algorithm, seed) for algorithm in ALGORITHMS for seed in SEEDS]
    return summarize(list(run_parallel(solve, tasks, workers=workers)))


def run_main():
    rows = run_all()
    print_table(rows)
    draw_figure(rows, FIGURE)


if __name__ == "__main__":
    run_main()
