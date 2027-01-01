"""Why does a GA work?
Count patterns of bits, and compare them with the schema theorem.

**The idea.**
A *schema* is a pattern with free places: `11**********` fits to every individual that starts with two ones.
One individual fits to many schemata, so a GA tests many patterns at the same time.
John Holland's *schema theorem* (1975) says how a schema grows from one generation to the next:

- Selection gives it more copies if its individuals are better than the average.
- Crossover can cut it, and a long schema is cut more often than a short one.
- Mutation can change one of its fixed places.

We count three schemata in a GA with 200 individuals, roulette wheel selection and one-point crossover.
Every individual has 1 point, and 1 more for each of the two good schemata.

![How many individuals fit to every schema](/imgs/ex09_6_why_a_ga_works.png)

**What to look for.**
The numbers are averages of 100 runs, in percent of the individuals.

| Schema | First generation | Next one, at least (theorem) | Next one, counted | At the end |
|---|---|---|---|---|
| short, good: `11**********` | 25.3 | 34.0 | 38.0 | 97.0 |
| long, good: `**1********1` | 25.3 | 6.8 | 35.0 | 96.8 |
| bad: `00**********` | 24.6 | 18.3 | 19.9 | 0.0 |

- Both good schemata give the same points, but the short one grows faster, because crossover cuts it less often.
- Short and good patterns are called *building blocks*: crossover puts them together to better individuals.
  Lesson 7.2 shows the same with neighbours and scattered bits.

**What the theorem does not say.**

- It is only a lower limit, and for the long schema a very careful one: a cut does no harm if the other parent fits too.
- It looks only one generation ahead, because the averages change all the time.
- It does not prove that a GA finds the optimum: on a deceptive problem, the good short patterns lead to the wrong place.

**No free lunch.**
Wolpert and Macready (1997) proved that all search methods are equally good on average over *all* possible problems.
So no GA is the best for everything: it is good when its genome and its operators fit to the problem (exercise 2).

**Exercises** ([solutions](/examples/09_population/ex09_solutions.md)):

1. Switch crossover off.
   Does the long schema still grow more slowly?
2. Take all landscapes with 5 places and the heights 0 to 3: there are 4 x 4 x 4 x 4 x 4 = 1024.
   Compare two searches with 3 evaluations each: one visits the places from left to right, and one goes always next to the best place so far.
   Which one is better on average, and which one on the smooth landscapes?
"""  # noqa: E501
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverBinary import G1DBinaryStringXSinglePoint
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import GRouletteWheel

BITS = 12
MUTATION = 0.005
SEEDS = range(1, 101)
SCHEMATA = {"short": "11**********", "long": "**1********1", "bad": "00**********"}


def fits(bits, schema):
    return all(wanted in ("*", str(bit)) for bit, wanted in zip(bits, schema))


def score(bits):
    """1 point, and 1 more for each of the two good schemata"""
    return 1 + fits(bits, SCHEMATA["short"]) + fits(bits, SCHEMATA["long"])


def predict(schema, population):
    """The schema theorem: at least so many individuals, in percent, should fit to the schema in the next generation"""
    fitting = [bits for bits in population if fits(bits, schema)]
    if not fitting:
        return 0
    growth = mean(map(score, fitting)) / mean(map(score, population))
    places = [place for place, wanted in enumerate(schema) if wanted != "*"]
    not_cut = 1 - (places[-1] - places[0]) / (BITS - 1)
    not_mutated = (1 - MUTATION) ** len(places)
    return 100 * len(fitting) / len(population) * growth * not_cut * not_mutated


def run(seed, crossover=True, generations=20):
    """Returns for every generation the share of every schema, in percent, and the prediction for the next one"""
    genome = G1DBinaryString(BITS)
    genome.evaluator.set(score)
    if crossover:
        genome.crossover.set(G1DBinaryStringXSinglePoint)
    else:
        genome.crossover.clear()

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(200)
    ga.setGenerations(generations)
    ga.setCrossoverRate(1.0)
    ga.setGeneMutationRate(MUTATION)
    ga.setElitism(False)
    ga.selector.set(GRouletteWheel)
    ga.setSortType(Consts.sortType["raw"])
    history = []

    def count(engine):
        population = [list(individual) for individual in engine.getPopulation()]
        history.append({name: (100 * mean(fits(bits, schema) for bits in population), predict(schema, population))
                        for name, schema in SCHEMATA.items()})

    ga.stepCallback.set(count)
    ga.evolve(freq_stats=0)
    return history


def average_run(**settings):
    """Returns the average shares and predictions of every schema"""
    runs = [run(seed, **settings) for seed in SEEDS]
    return {name: [[mean(values) for values in zip(*([step[name][which] for step in history] for history in runs))]
                   for which in (0, 1)] for name in SCHEMATA}


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    for name, (shares, _) in results.items():
        axes.plot(shares, label="%s: %s" % (name, SCHEMATA[name]))
    axes.set_ylim(0, 100)
    axes.set_xlabel("generation")
    axes.set_ylabel("individuals that fit (%)")
    axes.legend(prop={"family": "monospace"})
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = average_run()
    for name, (shares, predicted) in comparison.items():
        print("%-5s %s first %4.1f%%, next: at least %4.1f%% predicted, %4.1f%% counted; at the end %4.1f%%" % (
            name, SCHEMATA[name], shares[0], predicted[0], shares[1], shares[-1]))
    try:
        draw(comparison, "why_a_ga_works.png")
        print("The picture is in why_a_ga_works.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
