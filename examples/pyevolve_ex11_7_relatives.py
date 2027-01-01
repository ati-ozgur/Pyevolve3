"""The relatives of the GA: evolution strategy, differential evolution and particle swarm.

**One gene means:** one variable of a function, a real number.

**The idea.**
All of them have a population, and they differ in the way they make a new solution:

- **Genetic algorithm:** crossover of two parents, and a small mutation with a fixed step.
- **Evolution strategy (ES):** every individual also has its own step size, and the children inherit it with a small change.
  Good step sizes make good children, so the step size evolves too: this is *self-adaptation* (lesson 10.4).
- **Differential evolution (DE):** the step is the difference of two other individuals.
  If the population is wide, the steps are large, and if it has come together, they are small.
  A child replaces its parent only if it is not worse.
- **Particle swarm (PSO):** nobody dies.
  Every particle flies through the landscape, and it is pulled to its own best place and to the best place of all.

A fourth relative, *ant colony optimization* (ACO), is for tours: ants prefer the steps that were part of good tours before.

![The four functions with two variables, yellow is good, and the cross is the minimum](/imgs/ex11_7_relatives.png)

**What to look for.**
Every method makes 20,000 evaluations with 10 genes.
The minimum of every function is 0, and the table shows the median of 30 runs:

| Method | Sphere | Rosenbrock | Rastrigin | Ackley |
|---|---|---|---|---|
| Genetic algorithm | 0.0000062 | 6.5 | 5 | 0.021 |
| Evolution strategy | 2.5e-32 | 6.2 | 4 | 3.1e-15 |
| Differential evolution | 3.2e-20 | 3.8 | 27 | 1.6e-09 |
| Particle swarm | 1.1e-25 | 2.7 | 7.5 | 2.8e-12 |

- On the sphere and the Ackley function, the three relatives are better by far.
  Their steps get smaller by themselves, and the step of our GA does not.
- On the Rastrigin function with its many pits, the GA is as good as the others.
- So for real numbers, try a relative of the GA too.
  The strength of the GA is that the genome can be anything: a bag, a roster or a tour.

**Exercises** ([solutions](/examples/11_functions/ex11_solutions.md)):

1. In differential evolution, `rate` says how many genes of the child come from the step.
   Try 0.1 and 0.5 on all four functions.
   Why does a small rate help so much on one of them, and not on the Rosenbrock function?
2. In the particle swarm, `inertia` says how much of its speed a particle keeps.
   Try 0.4 and 1.0.
   Which one explores?
3. Could you use the three relatives for the bag of lesson 4.1, or for the tour of lesson 13.3?
"""  # noqa: E501
import random
from math import exp, sqrt
from statistics import median

from pyevolve_ex11_1_sphere import sphere
from pyevolve_ex11_2_rosenbrock import rosenbrock
from pyevolve_ex11_3_rastrigin import rastrigin
from pyevolve_ex11_4_ackley import ackley

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorReal
from pyevolve.perturbations.CrossoverG1DList import G1DListCrossoverRealSBX
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealGaussian
from pyevolve.planning import run_parallel
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament

GENES = 10
EVALUATIONS = 20000
SEEDS = range(1, 31)
FUNCTIONS = {"sphere": (sphere, 5.12), "Rosenbrock": (rosenbrock, 2.048),  # the genes are between -limit and limit
             "Rastrigin": (rastrigin, 5.12), "Ackley": (ackley, 32.768)}


def random_point(limit):
    return [random.uniform(-limit, limit) for _ in range(GENES)]


def inside(point, limit):
    return [min(limit, max(-limit, gene)) for gene in point]


def genetic_algorithm(function, limit):
    """100 individuals, tournament, SBX crossover, and one Gaussian step per child"""
    genome = G1DList(GENES)
    genome.setParams(rangemin=-limit, rangemax=limit, gauss_mu=0, gauss_sigma=limit / 50)
    genome.initializator.set(G1DListInitializatorReal)
    genome.evaluator.set(function)
    genome.crossover.set(G1DListCrossoverRealSBX)
    genome.mutator.set(G1DListMutatorRealGaussian)

    ga = GSimpleGA.GSimpleGA(genome)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(100)
    ga.setGenerations(EVALUATIONS // 100 - 1)
    ga.setGeneMutationRate(1 / GENES)
    ga.selector.set(SelectorTournament)
    ga.getPopulation().setParams(tournamentPool=3)
    ga.setSortType(Consts.sortType["raw"])
    ga.evolve(freq_stats=0)
    return ga.bestIndividual().score


def evolution_strategy(function, limit, parents=15, children=100):
    """Every individual has its own step size, which is inherited and mutated too"""
    def evaluated(point, step):
        return function(point), point, step

    population = [evaluated(random_point(limit), limit / 5) for _ in range(children)]
    best = min(population)[0]
    for _ in range(EVALUATIONS // children - 1):
        chosen = sorted(population)[:parents]
        population = []
        for _ in range(children):
            mom, dad = random.sample(chosen, 2)
            step = sqrt(mom[2] * dad[2]) * exp(random.gauss(0, 1 / sqrt(GENES)))
            middle = [random.choice(genes) for genes in zip(mom[1], dad[1])]
            point = inside([gene + random.gauss(0, step) for gene in middle], limit)
            population.append(evaluated(point, step))
        best = min(best, min(population)[0])
    return best


def differential_evolution(function, limit, size=50, factor=0.5, rate=0.9):
    """The step is the difference of two individuals; a child replaces its parent if it is not worse"""
    points = [random_point(limit) for _ in range(size)]
    scores = [function(point) for point in points]
    for _ in range(EVALUATIONS // size - 1):
        for index in range(size):
            base, first, second = random.sample([point for place, point in enumerate(points) if place != index], 3)
            always = random.randrange(GENES)
            child = [base[gene] + factor * (first[gene] - second[gene])
                     if gene == always or random.random() < rate else points[index][gene] for gene in range(GENES)]
            child = inside(child, limit)
            score = function(child)
            if score <= scores[index]:
                points[index], scores[index] = child, score
    return min(scores)


def particle_swarm(function, limit, size=40, inertia=0.73, pull=1.5):
    """Every particle flies on, and is pulled to its own best place and to the best place of all"""
    points = [random_point(limit) for _ in range(size)]
    speeds = [[0.0] * GENES for _ in range(size)]
    own = [(function(point), point) for point in points]
    best = min(own)
    for _ in range(EVALUATIONS // size - 1):
        for index in range(size):
            speeds[index] = [
                inertia * speed + pull * random.random() * (mine - here) + pull * random.random() * (top - here)
                for speed, here, mine, top in zip(speeds[index], points[index], own[index][1], best[1])]
            points[index] = inside([here + speed for here, speed in zip(points[index], speeds[index])], limit)
            own[index] = min(own[index], (function(points[index]), points[index]))
            best = min(best, own[index])
    return best[0]


METHODS = {"genetic algorithm": genetic_algorithm, "evolution strategy": evolution_strategy,
           "differential evolution": differential_evolution, "particle swarm": particle_swarm}


def run(method, name, seed):
    random.seed(seed)
    return METHODS[method](*FUNCTIONS[name])


def compare(workers=None):
    """Returns the 30 results of every method and function"""
    keys = [(method, name) for method in METHODS for name in FUNCTIONS]
    results = list(run_parallel(run, [(*key, seed) for key in keys for seed in SEEDS], workers=workers))
    size = len(SEEDS)
    return {key: results[index * size:(index + 1) * size] for index, key in enumerate(keys)}


def draw(filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, parts = plt.subplots(1, 4, figsize=(12, 3.3), layout="constrained")
    for axes, (name, (function, limit)) in zip(parts, FUNCTIONS.items()):
        limit = min(limit, 5.12)
        line = [-limit + 2 * limit * place / 150 for place in range(151)]
        heights = [[sqrt(max(0, function([x, y]))) for x in line] for y in line]
        axes.contourf(line, line, heights, levels=25, cmap="viridis_r")
        best = 1 if name == "Rosenbrock" else 0
        axes.plot(best, best, "r+", markersize=10)
        axes.set_title(name)
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    print("%-24s" % "median of %d runs" % len(SEEDS) + "".join("%12s" % name for name in FUNCTIONS))
    table = compare()
    for method in METHODS:
        print("%-24s" % method + "".join("%12.2g" % median(table[method, name]) for name in FUNCTIONS))
    try:
        draw("functions.png")
        print("The picture is in functions.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
