"""
Sensor placement: cover a 2D map with 37 sensors of two types, and compare the operators for lists of real genes

Place 37 sensors on a map of 100 x 100 pixels so that they cover as many pixels as possible: 10 sensors with a radius of 14 pixels and 27 with a radius of 8 (`SENSOR_TYPES`).
Their discs have 116% of the area of the map, so it looks as if they could cover everything.
But discs that leave no gap must overlap, and a disc near the border also covers area outside the map, which uses up the 16% quickly.
So the GA has to find a good compromise between gaps, overlaps and area lost outside the map, and good places for the large and the small sensors.

The genome is a flat list of 74 real genes, `x1, y1, x2, y2, ...`, and two neighbouring genes describe one sensor; the first 10 sensors are the large ones.
The genome parameter `block_size=2` tells this to the block operators:

- `G1DListCrossoverUniformBlock` gives a child whole sensors of its parents, never the x of one parent and the y of the other
- `G1DListCrossoverMatchedBlock` first gives the sensors of one parent the numbers of the nearest sensors of the other one, only among sensors of the same type, and then calls another crossover
- `G1DListCrossoverRegion` gives a child the sensors of one parent on one side of a random line and those of the other parent on the other side
- `G1DListMutatorRealGaussianBlock` moves a sensor a little, in x and y at once
- `G1DListMutatorRealRangeBlock` moves a sensor to a random place
- `G1DListMutatorSwapBlock` exchanges a large and a small sensor
- `G1DListMutatorVirtualForceBlock` is a local search: overlapping sensors push each other apart (Yoon and Kim 2013)

`block_groups=[10, 27]` tells these operators which sensors are of the same type.

The score is the share of covered pixels in percent; a pixel is covered when its center is inside the disc of a sensor.

The example compares these operators with the similar ones of Pyevolve3, over `SEEDS` (20) runs each:

- every crossover for lists of real genes, and no crossover ("none", children are copies of their parents), all with the Gaussian block mutator
- three of these crossovers with and without the matching of the sensors (Yoon and Kim 2013)
- the mutators for lists of real genes, all with the uniform block crossover; the range block, swap block and virtual force mutators are added to the Gaussian block mutator
- combinations of the block crossovers and the block mutators

The settings of every mutator (`MUTATORS`) are among the best of a small search on this problem with other seeds, so no mutator loses only because its steps are too large or too many.

It prints a table for each of these comparisons and writes the map of one run of the best combination to `sensor_coverage.png` in the current directory (needs matplotlib).
The column "p" is the Mann-Whitney test against the setup in bold, corrected for the number of tests in the table (Holm).
The runs are spread over the CPU cores (`WORKERS`) and take about four minutes on 12 cores; it needs the `examples` extra.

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
SENSOR_TYPES = [(10, 14), (27, 8)]  # (number of sensors, radius) of every type, in genome order
SENSORS = sum(count for count, _ in SENSOR_TYPES)
RADII = [radius for count, radius in SENSOR_TYPES for _ in range(count)]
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


MATCHED = CrossoverG1DList.G1DListCrossoverMatchedBlock  # calls the crossover in "matched_crossover"
CROSSOVERS = {
    "uniform block": CrossoverG1DList.G1DListCrossoverUniformBlock,
    "uniform": CrossoverG1DList.G1DListCrossoverUniform,
    "single point": CrossoverG1DList.G1DListCrossoverSinglePoint,
    "two point": CrossoverG1DList.G1DListCrossoverTwoPoint,
    "region": CrossoverG1DList.G1DListCrossoverRegion,
    "SBX": CrossoverG1DList.G1DListCrossoverRealSBX,
    "arithmetic": CrossoverG1DList.G1DListCrossoverRealArithmetic,
    "none": no_crossover,
}
# crossovers that also run after a matching of the sensors, as "matched <name>"
WITH_MATCHING = ["uniform block", "SBX", "arithmetic"]

GENES = 2 * SENSORS
GAUSSIAN = MutatorG1DList.G1DListMutatorRealGaussian
GAUSSIAN_BLOCK = MutatorG1DList.G1DListMutatorRealGaussianBlock
RANGE_BLOCK = MutatorG1DList.G1DListMutatorRealRangeBlock
SWAP_BLOCK = MutatorG1DList.G1DListMutatorSwapBlock
VIRTUAL_FORCE = MutatorG1DList.G1DListMutatorVirtualForceBlock

# name: (mutators, mutation rate, genome parameters); what the mutation rate means differs per mutator
MUTATORS = {
    # one sensor per child on average
    "Gaussian block": ([GAUSSIAN_BLOCK], 1 / SENSORS, {"gauss_sigma": 1.5}),
    "Gaussian block, reflect": ([GAUSSIAN_BLOCK], 1 / SENSORS, {"gauss_sigma": 1.5, "range_mode": "reflect"}),
    # the same, and in a few children also a sensor at a random place or two sensors of different types exchanged
    "Gaussian block + range block": ([GAUSSIAN_BLOCK, RANGE_BLOCK], 1 / SENSORS,
                                     {"gauss_sigma": 1.5, "block_range_rate": 0.03}),
    "Gaussian block + swap block": ([GAUSSIAN_BLOCK, SWAP_BLOCK], 1 / SENSORS,
                                    {"gauss_sigma": 1.5, "block_swap_rate": 0.03}),
    "Gaussian block + range block + swap block": ([GAUSSIAN_BLOCK, RANGE_BLOCK, SWAP_BLOCK], 1 / SENSORS,
                                                  {"gauss_sigma": 1.5, "block_range_rate": 0.1,
                                                   "block_swap_rate": 0.1}),
    # the same, and in 30% of the children all overlapping sensors push each other apart
    "Gaussian block + virtual forces": ([GAUSSIAN_BLOCK, VIRTUAL_FORCE], 1 / SENSORS,
                                        {"gauss_sigma": 1.5, "block_force_rate": 0.3}),
    "all four block mutators": ([GAUSSIAN_BLOCK, RANGE_BLOCK, SWAP_BLOCK, VIRTUAL_FORCE], 1 / SENSORS,
                                {"gauss_sigma": 1.5, "block_range_rate": 0.1, "block_swap_rate": 0.1,
                                 "block_force_rate": 0.3}),
    # two genes per child
    "Gaussian": ([GAUSSIAN], 2.01 / GENES, {"gauss_sigma": 1.0}),
    # one gene per child
    "Gaussian gradient": ([MutatorG1DList.G1DListMutatorRealGaussianGradient], 1.01 / GENES, {}),
    # every gene of every child, with a step that follows the spread of the population
    "Gaussian spread": ([MutatorG1DList.G1DListMutatorRealGaussianSpread], 1.0,
                        {"gauss_sigma_factor": 0.01, "gauss_sigma_min": 0.1}),
    # a new random value for one gene in every second child on average
    "range": ([MutatorG1DList.G1DListMutatorRealRange], 0.5 / GENES, {}),
}
BLOCK_CROSSOVER, BLOCK_MUTATOR = "uniform block", "Gaussian block"

# (crossover, mutator); the others are compared with the first one
COMBINATIONS = [
    (BLOCK_CROSSOVER, BLOCK_MUTATOR),
    *((crossover, mutator)
      for mutator in ("Gaussian block + range block + swap block", "Gaussian block + virtual forces")
      for crossover in (BLOCK_CROSSOVER, "matched uniform block", "region")),
]


def sensors_of(genes):
    """The flat gene list as a list of ``(x, y, radius)`` sensors."""
    return list(zip(genes[0::2], genes[1::2], RADII))


# The pixels are bits of one integer, on a map with a border on every side that is as wide as the largest radius:
# a disc then always fits, and MAP_PIXELS removes the border at the end.
BORDER = max(RADII)
ROW_BITS = MAP_SIZE + 2 * BORDER
MAP_PIXELS = sum(((1 << MAP_SIZE) - 1) << (row * ROW_BITS + BORDER) for row in range(BORDER, BORDER + MAP_SIZE))


@functools.lru_cache(maxsize=20000)
def disc(x, y, radius):
    """The pixels that a sensor covers as one integer, border included.

    The center of pixel ``(column, row)`` is ``(column + 0.5, row + 0.5)``.
    Most sensors of a child are often unchanged sensors of its parents, so the cache saves much work.
    """
    x += BORDER - 0.5
    y += BORDER - 0.5
    first_row = math.ceil(y - radius)
    pixels = 0
    for row in range(math.floor(y + radius), first_row - 1, -1):
        half_width = math.sqrt(max(0.0, radius * radius - (row - y) * (row - y)))
        # the bits from ceil(x - half_width) to floor(x + half_width)
        pixels = (pixels << ROW_BITS) | ((1 << (math.floor(x + half_width) + 1)) - (1 << math.ceil(x - half_width)))
    return pixels << (first_row * ROW_BITS)


def covered_pixels(genes):
    """The pixels of the map that at least one sensor covers, as an integer like that of ``disc``."""
    pixels = 0
    for sensor in sensors_of(genes):
        pixels |= disc(*sensor)
    return pixels & MAP_PIXELS


def coverage(genes):
    """Share of the pixels that at least one sensor covers, in percent."""
    return 100.0 * bin(covered_pixels(genes)).count("1") / MAP_SIZE ** 2


def place_sensors(crossover=BLOCK_CROSSOVER, mutator=BLOCK_MUTATOR, seed=SEEDS[0], generations=GENERATIONS):
    """One GA run; returns the genes of the best placement, the coverage of the best random start and the seconds."""
    mutators, mutation_rate, mutator_params = MUTATORS[mutator]
    random.seed(seed)
    genome = G1DList(GENES)
    genome.setParams(rangemin=0, rangemax=MAP_SIZE, block_size=2,
                     block_groups=[count for count, _ in SENSOR_TYPES],
                     block_radii=[radius for _, radius in SENSOR_TYPES], **mutator_params)
    genome.evaluator.set(lambda chromosome: coverage(chromosome.genomeList))
    genome.initializator.set(G1DListInitializatorReal)
    if crossover.startswith("matched "):
        genome.setParams(matched_crossover=CROSSOVERS[crossover.removeprefix("matched ")])
        genome.crossover.set(MATCHED)
    else:
        genome.crossover.set(CROSSOVERS[crossover])
    genome.mutator.clear()
    for mutate in mutators:
        genome.mutator.add(mutate)  # applied one after the other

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


def compare_matching(runs):
    """One row per crossover of ``WITH_MATCHING``: its mean coverage without and with the matching."""
    rows = []
    for name in WITH_MATCHING:
        without, matched = ([coverage(genes) for genes, _, _ in runs[key]] for key in (name, "matched " + name))
        rows.append({"name": name, "without": statistics.mean(without), "matched": statistics.mean(matched),
                     "p": mann_whitney_u(without, matched).pvalue})
    for row, pvalue in zip(rows, holm([row["p"] for row in rows])):
        row["p"] = pvalue
    return rows


def run_all(workers=WORKERS):
    """Every setup over every seed; returns the rows of the four tables and one run of the best combination."""
    crossovers = [*CROSSOVERS, *("matched " + name for name in WITH_MATCHING)]
    setups = [(crossover, BLOCK_MUTATOR) for crossover in crossovers]
    setups += [(BLOCK_CROSSOVER, mutator) for mutator in MUTATORS if mutator != BLOCK_MUTATOR]
    setups += [setup for setup in COMBINATIONS if setup not in setups]
    tasks = [(*setup, seed) for setup in setups for seed in SEEDS]
    runs = {setup: [] for setup in setups}
    for task, result in zip(tasks, run_parallel(place_sensors, tasks, workers=workers)):
        runs[task[:2]].append(result)
    by_crossover = {name: runs[name, BLOCK_MUTATOR] for name in crossovers}
    by_mutator = {name: runs[BLOCK_CROSSOVER, name] for name in MUTATORS}
    by_combination = {"%s, %s" % setup: runs[setup] for setup in COMBINATIONS}
    names = list(by_combination)
    combination_rows = summarize(names, by_combination, names[0])
    return (summarize(crossovers, by_crossover, BLOCK_CROSSOVER), compare_matching(by_crossover),
            summarize(MUTATORS, by_mutator, BLOCK_MUTATOR), combination_rows,
            (combination_rows[0]["name"], *by_combination[combination_rows[0]["name"]][0]))


def print_table(kind, rows):
    """One Markdown table; the block operator, with which the others are compared, has no p-value."""
    print("| %s | mean coverage (%%) | std. dev. | worst run | best run | p | mean time (s) |" % kind)
    print("|---|---:|---:|---:|---:|---:|---:|")
    for row in rows:
        pvalue = "" if row["p"] is None else format_pvalue(row["p"])
        name = "**%s**" % row["name"] if row["p"] is None else row["name"]
        print("| %s | %.2f | %.2f | %.2f | %.2f | %s | %.1f |" % (name, row["mean"], row["stdev"], row["worst"],
                                                                 row["best"], pvalue, row["seconds"]))


def print_matching_table(rows):
    """The Markdown table of ``compare_matching``."""
    print("| crossover | without matching (%) | with matching (%) | difference | p |")
    print("|---|---:|---:|---:|---:|")
    for row in rows:
        print("| %s | %.2f | %.2f | %+.2f | %s |" % (row["name"], row["without"], row["matched"],
                                                     row["matched"] - row["without"], format_pvalue(row["p"])))


def make_figure(genes):
    """The map: covered pixels in blue, uncovered ones in orange, and every sensor with its radius."""
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Circle, Patch

    covered_color, gap_color, line = "#cfe2f9", "#eb6834", "#1c5cab"
    sensors = sensors_of(genes)
    covered = covered_pixels(genes)
    pixels = [[(covered >> (row * ROW_BITS + column)) & 1 for column in range(BORDER, BORDER + MAP_SIZE)]
              for row in range(BORDER, BORDER + MAP_SIZE)]

    figure, axis = plt.subplots(figsize=(7, 7.6))
    axis.imshow(pixels, origin="lower", extent=(0, MAP_SIZE, 0, MAP_SIZE), vmin=0, vmax=1, interpolation="nearest",
                cmap=ListedColormap([gap_color, covered_color]))
    for x, y, radius in sensors:
        axis.add_patch(Circle((x, y), radius, fill=False, edgecolor=line, linewidth=0.8, alpha=0.7))
    dots = []
    for (count, radius), marker in zip(SENSOR_TYPES, "so^D"):
        places = [(x, y) for x, y, sensor_radius in sensors if sensor_radius == radius]
        dots.append(axis.scatter(*zip(*places), s=24, color=line, marker=marker, zorder=3, clip_on=False,
                                 label="%d sensors, radius %d" % (count, radius)))
    axis.set_xlabel("x (pixels)")
    axis.set_ylabel("y (pixels)")
    axis.set_title("%d sensors of %d types cover %.1f%% of the map"
                   % (len(sensors), len(SENSOR_TYPES), coverage(genes)))
    areas = [Patch(color=covered_color, label="covered"), Patch(color=gap_color, label="not covered")]
    axis.legend(handles=[*dots, *areas], loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=2, frameon=False)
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
    crossover_rows, matching_rows, mutator_rows, combination_rows, (name, genes, start, _) = run_all()
    print("Crossovers, all with the %s mutator (%d runs each):\n" % (BLOCK_MUTATOR, len(SEEDS)))
    print_table("crossover", crossover_rows)
    print("\nThe same runs: crossovers without and with the matching of the sensors:\n")
    print_matching_table(matching_rows)
    print("\nMutators, all with the %s crossover (%d runs each):\n" % (BLOCK_CROSSOVER, len(SEEDS)))
    print_table("mutator", mutator_rows)
    print("\nCombinations (%d runs each):\n" % len(SEEDS))
    print_table("crossover, mutator", combination_rows)
    print("\nRun %d with %s: %.2f%% covered by the best random start, %.2f%% after %d generations"
          % (SEEDS[0], name, start, coverage(genes), GENERATIONS))
    draw_figure(genes, FIGURE)


if __name__ == "__main__":
    run_main()
