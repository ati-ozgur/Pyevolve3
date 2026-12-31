"""
Sensor placement: cover a 2D map with 37 sensors, and compare the operators for lists of real genes

Place `SENSORS` (37) sensors with a radius of 10 pixels on a map of 100 x 100 pixels so that they cover as many pixels as possible.
The discs of 37 sensors have 116% of the area of the map, so it looks as if they could cover everything.
They cannot: discs that leave no gap must overlap, and even a perfect honeycomb needs at least 39 of them for this area (Kershner 1939), and more at the borders.
So the GA has to find a good compromise between gaps, overlaps and area lost outside the map.

The genome is a flat list of 74 real genes, `x1, y1, x2, y2, ...`, and two neighbouring genes describe one sensor.
The genome parameter `block_size=2` tells this to the block operators: `G1DListCrossoverUniformBlock` gives a child whole sensors of its parents, never the x of one parent and the y of the other, and `G1DListMutatorRealGaussianBlock` moves a sensor in x and y at once.
The score is the share of covered pixels in percent; a pixel is covered when its center is inside the disc of a sensor.

The example compares these two operators with the similar ones of Pyevolve3, over `SEEDS` (20) runs each:

- every crossover for lists of real genes, and no crossover ("none", children are copies of their parents), all with the Gaussian block mutator
- the mutators for lists of real genes, all with the uniform block crossover

The settings of every mutator (`MUTATORS`) are among the best of a small search on this problem with other seeds, so no mutator loses only because its steps are too large or too many.

It prints one table for the crossovers and one for the mutators, and writes the map of one run with both block operators to `sensor_coverage.png` in the current directory (needs matplotlib).
The column "p" is the Mann-Whitney test against the block operators, corrected for the number of tests in the table (Holm).
The runs are spread over the CPU cores (`WORKERS`) and take about two minutes on 12 cores; it needs the `examples` extra.

The docs page [Sensor placement on a 2D map](sensor_coverage.qmd) runs this example when the docs are built and shows its tables and map.
"""  # noqa: E501
import functools
import math
import random
import statistics
import time

from pyevolve import GSimpleGA
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorReal
from pyevolve.perturbations import CrossoverG1DList, MutatorG1DList
from pyevolve.planning.parallel import run_parallel
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import GTournamentSelector
from pyevolve.statistical_tests import format_pvalue, holm, mann_whitney_u

MAP_SIZE = 100
RADIUS = 10
SENSORS = 37
SEEDS = range(1, 21)
POPULATION_SIZE = 50
GENERATIONS = 400
WORKERS = None  # None: all CPU cores; 1: run in this process
FIGURE = "sensor_coverage.png"


def no_crossover(genome, **args):
    """Children are copies of the parents (the baseline without recombination)."""
    sister = args["mom"].clone()
    brother = args["dad"].clone() if args["count"] == 2 else None
    return sister, brother


CROSSOVERS = {
    "uniform block": CrossoverG1DList.G1DListCrossoverUniformBlock,
    "uniform": CrossoverG1DList.G1DListCrossoverUniform,
    "single point": CrossoverG1DList.G1DListCrossoverSinglePoint,
    "two point": CrossoverG1DList.G1DListCrossoverTwoPoint,
    "SBX": CrossoverG1DList.G1DListCrossoverRealSBX,
    "arithmetic": CrossoverG1DList.G1DListCrossoverRealArithmetic,
    "none": no_crossover,
}

# name: (mutator, mutation rate, genome parameters); what the rate means differs per mutator
GENES = 2 * SENSORS
MUTATORS = {
    # two sensors per child on average
    "Gaussian block": (MutatorG1DList.G1DListMutatorRealGaussianBlock, 2 / SENSORS, {"gauss_sigma": 1.5}),
    "Gaussian block, reflect": (MutatorG1DList.G1DListMutatorRealGaussianBlock, 2 / SENSORS,
                                {"gauss_sigma": 1.5, "range_mode": "reflect"}),
    # one gene per child
    "Gaussian": (MutatorG1DList.G1DListMutatorRealGaussian, 1.01 / GENES, {"gauss_sigma": 1.5}),
    "Gaussian gradient": (MutatorG1DList.G1DListMutatorRealGaussianGradient, 1.01 / GENES, {}),
    # every gene of every child, with a step that follows the spread of the population
    "Gaussian spread": (MutatorG1DList.G1DListMutatorRealGaussianSpread, 1.0,
                        {"gauss_sigma_factor": 0.01, "gauss_sigma_min": 0.1}),
    # a new random value for one gene in every second child on average
    "range": (MutatorG1DList.G1DListMutatorRealRange, 0.5 / GENES, {}),
}
BLOCK_CROSSOVER, BLOCK_MUTATOR = "uniform block", "Gaussian block"


def sensors_of(genes):
    """The flat gene list as a list of ``(x, y)`` sensors."""
    return list(zip(genes[0::2], genes[1::2]))


# The pixels are bits of one integer, on a map with a border of RADIUS pixels on every side:
# a disc then always fits, and MAP_PIXELS removes the border at the end.
ROW_BITS = MAP_SIZE + 2 * RADIUS
MAP_PIXELS = sum(((1 << MAP_SIZE) - 1) << (row * ROW_BITS + RADIUS) for row in range(RADIUS, RADIUS + MAP_SIZE))


@functools.lru_cache(maxsize=20000)
def disc(x, y):
    """The pixels that a sensor covers as one integer, border included.

    The center of pixel ``(column, row)`` is ``(column + 0.5, row + 0.5)``.
    Most sensors of a child are often unchanged sensors of its parents, so the cache saves much work.
    """
    x += RADIUS - 0.5
    y += RADIUS - 0.5
    first_row = math.ceil(y - RADIUS)
    pixels = 0
    for row in range(math.floor(y + RADIUS), first_row - 1, -1):
        half_width = math.sqrt(max(0.0, RADIUS * RADIUS - (row - y) * (row - y)))
        # the bits from ceil(x - half_width) to floor(x + half_width)
        pixels = (pixels << ROW_BITS) | ((1 << (math.floor(x + half_width) + 1)) - (1 << math.ceil(x - half_width)))
    return pixels << (first_row * ROW_BITS)


def covered_pixels(genes):
    """The pixels of the map that at least one sensor covers, as an integer like that of ``disc``."""
    pixels = 0
    for x, y in sensors_of(genes):
        pixels |= disc(x, y)
    return pixels & MAP_PIXELS


def coverage(genes):
    """Share of the pixels that at least one sensor covers, in percent."""
    return 100.0 * bin(covered_pixels(genes)).count("1") / MAP_SIZE ** 2


def place_sensors(crossover=BLOCK_CROSSOVER, mutator=BLOCK_MUTATOR, seed=SEEDS[0], generations=GENERATIONS):
    """One GA run; returns the genes of the best placement, the coverage of the best random start and the seconds."""
    mutate, mutation_rate, mutator_params = MUTATORS[mutator]
    random.seed(seed)
    genome = G1DList(GENES)
    genome.setParams(rangemin=0, rangemax=MAP_SIZE, block_size=2, **mutator_params)
    genome.evaluator.set(lambda chromosome: coverage(chromosome.genomeList))
    genome.initializator.set(G1DListInitializatorReal)
    genome.crossover.set(CROSSOVERS[crossover])
    genome.mutator.set(mutate)

    start = []

    def remember_start(ga_engine):
        if not start:
            start.append(ga_engine.bestIndividual().getRawScore())

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.selector.set(GTournamentSelector)
    ga.stepCallback.set(remember_start)
    ga.setPopulationSize(POPULATION_SIZE)
    ga.setGenerations(generations)
    ga.setCrossoverRate(0.9)
    ga.setMutationRate(mutation_rate)
    begin = time.perf_counter()
    ga.evolve()
    seconds = time.perf_counter() - begin
    return list(ga.bestIndividual().genomeList), start[0], seconds


def summarize(names, runs, reference):
    """One row per name, best mean first; ``runs[name]`` are the results of ``place_sensors``."""
    scores = {name: [coverage(genes) for genes, _, _ in runs[name]] for name in names}
    others = [name for name in names if name != reference]
    pvalues = dict(zip(others, holm([mann_whitney_u(scores[name], scores[reference]).pvalue for name in others])))
    rows = [{
        "name": name,
        "mean": statistics.mean(scores[name]),
        "stdev": statistics.stdev(scores[name]),
        "worst": min(scores[name]),
        "best": max(scores[name]),
        "p": pvalues.get(name),  # None for the reference
        "seconds": statistics.mean(seconds for _, _, seconds in runs[name]),
    } for name in names]
    return sorted(rows, key=lambda row: -row["mean"])


def run_all(workers=WORKERS):
    """Every setup over every seed; returns the rows of both tables and one run with the block operators."""
    setups = [(crossover, BLOCK_MUTATOR) for crossover in CROSSOVERS]
    setups += [(BLOCK_CROSSOVER, mutator) for mutator in MUTATORS if mutator != BLOCK_MUTATOR]
    tasks = [(*setup, seed) for setup in setups for seed in SEEDS]
    runs = {setup: [] for setup in setups}
    for task, result in zip(tasks, run_parallel(place_sensors, tasks, workers=workers)):
        runs[task[:2]].append(result)
    crossover_rows = summarize(CROSSOVERS, {name: runs[name, BLOCK_MUTATOR] for name in CROSSOVERS}, BLOCK_CROSSOVER)
    mutator_rows = summarize(MUTATORS, {name: runs[BLOCK_CROSSOVER, name] for name in MUTATORS}, BLOCK_MUTATOR)
    return crossover_rows, mutator_rows, runs[BLOCK_CROSSOVER, BLOCK_MUTATOR][0]


def print_table(kind, rows):
    """One Markdown table; the block operator, with which the others are compared, has no p-value."""
    print("| %s | mean coverage (%%) | std. dev. | worst run | best run | p | mean time (s) |" % kind)
    print("|---|---:|---:|---:|---:|---:|---:|")
    for row in rows:
        pvalue = "" if row["p"] is None else format_pvalue(row["p"])
        name = "**%s**" % row["name"] if row["p"] is None else row["name"]
        print("| %s | %.2f | %.2f | %.2f | %.2f | %s | %.1f |" % (name, row["mean"], row["stdev"], row["worst"],
                                                                 row["best"], pvalue, row["seconds"]))


def make_figure(genes):
    """The map: covered pixels in blue, uncovered ones in orange, and every sensor with its radius."""
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Circle, Patch

    covered_color, gap_color, line = "#cfe2f9", "#eb6834", "#1c5cab"
    sensors = sensors_of(genes)
    covered = covered_pixels(genes)
    pixels = [[(covered >> (row * ROW_BITS + column)) & 1 for column in range(RADIUS, RADIUS + MAP_SIZE)]
              for row in range(RADIUS, RADIUS + MAP_SIZE)]

    figure, axis = plt.subplots(figsize=(7, 7.6))
    axis.imshow(pixels, origin="lower", extent=(0, MAP_SIZE, 0, MAP_SIZE), vmin=0, vmax=1, interpolation="nearest",
                cmap=ListedColormap([gap_color, covered_color]))
    for x, y in sensors:
        axis.add_patch(Circle((x, y), RADIUS, fill=False, edgecolor=line, linewidth=0.8, alpha=0.7))
    dots = axis.scatter(*zip(*sensors), s=18, color=line, zorder=3, clip_on=False, label="sensor")
    axis.set_xlabel("x (pixels)")
    axis.set_ylabel("y (pixels)")
    axis.set_title("%d sensors of radius %d cover %.1f%% of the map" % (len(sensors), RADIUS, coverage(genes)))
    areas = [Patch(color=covered_color, label="covered"), Patch(color=gap_color, label="not covered")]
    axis.legend(handles=[dots, *areas], loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=3, frameon=False)
    figure.tight_layout()
    return figure


def draw_figure(genes, path):
    """Writes the figure of ``make_figure`` to ``path``."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed (pip install pyevolve[graph]); no figure written")
        return
    figure = make_figure(genes)
    figure.savefig(path, dpi=150)
    plt.close(figure)
    print("figure written to %s" % path)


def run_main():
    crossover_rows, mutator_rows, (genes, start, _) = run_all()
    print("Crossovers, all with the %s mutator (%d runs each):\n" % (BLOCK_MUTATOR, len(SEEDS)))
    print_table("crossover", crossover_rows)
    print("\nMutators, all with the %s crossover (%d runs each):\n" % (BLOCK_CROSSOVER, len(SEEDS)))
    print_table("mutator", mutator_rows)
    print("\nRun %d with both block operators: %.2f%% covered by the best random start, %.2f%% after %d generations"
          % (SEEDS[0], start, coverage(genes), GENERATIONS))
    draw_figure(genes, FIGURE)


if __name__ == "__main__":
    run_main()
