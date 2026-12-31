"""
Sensor placement: cover a 2D map with 37 sensors, using the uniform block crossover

Place `SENSORS` (37) sensors with a radius of 10 pixels on a map of 100 x 100 pixels so that they cover as many pixels as possible.
The discs of 37 sensors have 116% of the area of the map, so it looks as if they could cover everything.
They cannot: discs that leave no gap must overlap, and even a perfect honeycomb needs at least 39 of them for this area (Kershner 1939), and more at the borders.
So the GA has to find a good compromise between gaps, overlaps and area lost outside the map.

The genome is a flat list of 74 real genes, `x1, y1, x2, y2, ...`, and two neighbouring genes describe one sensor.
The genome parameter `block_size=2` tells this to `G1DListCrossoverUniformBlock`, which gives a child whole sensors of its parents, never the x of one parent and the y of the other.
The Gaussian mutator moves one gene per child.
The score is the share of covered pixels in percent; a pixel is covered when its center is inside the disc of a sensor.

It prints the coverage of the best random start and of the best placement found, and writes the map to `sensor_coverage.png` in the current directory (needs matplotlib, the `graph` extra).
A run takes a few seconds.

The docs page [Sensor placement on a 2D map](sensor_coverage.qmd) runs this example when the docs are built and shows its map.
"""  # noqa: E501
import math
import random

from pyevolve import GSimpleGA
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorReal
from pyevolve.perturbations.CrossoverG1DList import G1DListCrossoverUniformBlock
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealGaussian
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import GTournamentSelector

MAP_SIZE = 100
RADIUS = 10
SENSORS = 37
SEED = 1
POPULATION_SIZE = 50
GENERATIONS = 400
FIGURE = "sensor_coverage.png"


def sensors_of(genes):
    """The flat gene list as a list of ``(x, y)`` sensors."""
    return list(zip(genes[0::2], genes[1::2]))


def covered_rows(sensors):
    """The covered pixels, one integer per row of the map: bit ``x`` is set when pixel ``x`` of the row is covered.

    The center of pixel ``(x, y)`` is ``(x + 0.5, y + 0.5)``.
    Setting a whole span of a row at once is much faster than testing every pixel against every sensor.
    """
    rows = [0] * MAP_SIZE
    for x, y in sensors:
        first_row = max(0, math.ceil(y - RADIUS - 0.5))
        last_row = min(MAP_SIZE - 1, math.floor(y + RADIUS - 0.5))
        for row in range(first_row, last_row + 1):
            half_width = math.sqrt(max(0.0, RADIUS ** 2 - (row + 0.5 - y) ** 2))
            first = max(0, math.ceil(x - half_width - 0.5))
            last = min(MAP_SIZE - 1, math.floor(x + half_width - 0.5))
            if first <= last:
                rows[row] |= ((1 << (last - first + 1)) - 1) << first
    return rows


def coverage(genes):
    """Share of the pixels that at least one sensor covers, in percent."""
    covered = sum(bin(row).count("1") for row in covered_rows(sensors_of(genes)))
    return 100.0 * covered / MAP_SIZE ** 2


def place_sensors(seed=SEED, generations=GENERATIONS):
    """One GA run; returns the genes of the best placement and the coverage of the best random start."""
    random.seed(seed)
    genome = G1DList(2 * SENSORS)
    genome.setParams(rangemin=0, rangemax=MAP_SIZE, block_size=2, gauss_mu=0, gauss_sigma=3)
    genome.evaluator.set(lambda chromosome: coverage(chromosome.genomeList))
    genome.initializator.set(G1DListInitializatorReal)
    genome.crossover.set(G1DListCrossoverUniformBlock)
    genome.mutator.set(G1DListMutatorRealGaussian)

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
    ga.setMutationRate(0.02)  # 0.02 * 74 genes: one gene per child
    ga.evolve()
    return list(ga.bestIndividual().genomeList), start[0]


def make_figure(genes):
    """The map: covered pixels in blue, uncovered ones in orange, and every sensor with its radius."""
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Circle, Patch

    covered_color, gap_color, line = "#cfe2f9", "#eb6834", "#1c5cab"
    sensors = sensors_of(genes)
    pixels = [[(row >> x) & 1 for x in range(MAP_SIZE)] for row in covered_rows(sensors)]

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
    genes, start = place_sensors()
    print("best random start: %.2f%% covered" % start)
    print("after %d generations: %.2f%% covered" % (GENERATIONS, coverage(genes)))
    draw_figure(genes, FIGURE)


if __name__ == "__main__":
    run_main()
