"""A pilot visits ten Turkish cities and flies back to the first one: in which order is the round trip shortest?

**One gene means:** the next city to visit.
The genome is a `G1DList` with the numbers 0 to 9, each exactly once: a *permutation*.
This is the *travelling salesman problem* (TSP).

**The idea.**
The score is the length of the round trip, and the GA looks for the lowest one.
Here the *order* of the genes carries the meaning.
So the operators must never lose a city or visit it twice: the mutation turns a part of the trip around, and the crossover `G1DListCrossoverOX` is made for permutations.

![Left: the cities in alphabetical order. Right: the best tour](/imgs/ex04_4_tour.png)

**What to look for.**
There are 181,440 different tours, so we can try them all: the best one has 3073 km.
The GA finds it in 28 of 30 runs, after about 2,000 tours; the other two runs end with a tour that is less than 2% longer.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. How many different genomes describe the same round trip?
   Write a function that gives the same answer for all of them.
2. How many tours are there with 15 cities, and with 20?
   How long does it take to try them all, with a million tours per second?
3. Always fly to the nearest city that is still missing.
   How good is this simple rule, and does the first city matter?
4. Cut two random tours at the same place and exchange their ends, like the crossover of OneMax.
   How often is the child still a valid tour?
"""  # noqa: E501
from itertools import permutations
from math import asin, cos, factorial, radians, sin, sqrt

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationPermutations import G1DListTSPInitializatorRandom
from pyevolve.perturbations.permutation import G1DListCrossoverOX, G1DListMutatorSimpleInversion
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament

CITIES = [  # name, latitude, longitude
    ("Adana", 37.00, 35.32),
    ("Ankara", 39.93, 32.86),
    ("Antalya", 36.90, 30.70),
    ("Diyarbakır", 37.91, 40.24),
    ("İstanbul", 41.01, 28.98),
    ("İzmir", 38.42, 27.14),
    ("Kayseri", 38.73, 35.48),
    ("Konya", 37.87, 32.48),
    ("Samsun", 41.29, 36.33),
    ("Trabzon", 41.00, 39.72),
]
SEEDS = range(1, 31)


def distance(city_a, city_b):
    """The distance in km through the air"""
    lat_a, lon_a, lat_b, lon_b = map(radians, city_a[1:] + city_b[1:])
    half = sin((lat_b - lat_a) / 2) ** 2 + cos(lat_a) * cos(lat_b) * sin((lon_b - lon_a) / 2) ** 2
    return 2 * 6371 * asin(sqrt(half))


KM = [[distance(a, b) for b in CITIES] for a in CITIES]


def length(tour):
    """From city to city, and from the last one back to the first (tour[-1] is the last city)"""
    return sum(KM[tour[i - 1]][tour[i]] for i in range(len(tour)))


def describe(tour):
    return "%4.0f km: %s" % (length(tour), " - ".join(CITIES[city][0] for city in tour))


def best_tour():
    """Tries all tours: each one starts in Adana and is measured in one direction only"""
    tours = ((0,) + rest for rest in permutations(range(1, len(CITIES))) if rest[0] < rest[-1])
    return min(tours, key=length)


def run(seed, evaluator=length):
    """Returns the best tour that the GA finds"""
    genome = G1DList(len(CITIES))
    genome.initializator.set(G1DListTSPInitializatorRandom)
    genome.crossover.set(G1DListCrossoverOX)
    genome.mutator.set(G1DListMutatorSimpleInversion)
    genome.evaluator.set(evaluator)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(40)
    ga.setGenerations(50)
    ga.setMutationRate(0.2)  # the chance of the whole tour: this mutator makes one move
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    ga.evolve(freq_stats=0)
    return ga.bestIndividual()


def draw(tours, filename):
    """Draws tours on a map; tours is a list of (title, tour)"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, row = plt.subplots(1, len(tours), figsize=(5.5 * len(tours), 3.4), squeeze=False, layout="constrained")
    for (title, tour), axes in zip(tours, row[0]):
        stops = [CITIES[city] for city in list(tour) + [tour[0]]]
        axes.plot([stop[2] for stop in stops], [stop[1] for stop in stops], "o-", color="#1f77b4")
        for name, latitude, longitude in CITIES:
            axes.annotate(name, (longitude, latitude), xytext=(4, 5), textcoords="offset points", fontsize=9)
        axes.set_title("%s: %.0f km" % (title, length(tour)))
        axes.set_aspect(1.28)  # one degree north is longer than one degree east
        axes.margins(0.13)
        axes.set_axis_off()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    print("%d different tours" % (factorial(len(CITIES) - 1) // 2))
    best = best_tour()
    print("Best of all: %s" % describe(best))
    print("GA, seed 1:  %s" % describe(run(seed=1)))
    lengths = [length(run(seed)) for seed in SEEDS]
    found = sum(km < length(best) + 0.5 for km in lengths)
    print("The GA finds the best tour in %d of %d runs, the worst run has %.0f km" % (found, len(SEEDS), max(lengths)))
    try:
        draw([("Alphabetical order", range(len(CITIES))), ("Best tour", best)], "tour.png")
        print("The picture is in tour.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
