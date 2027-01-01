"""Simulated annealing: a hill climber that sometimes takes a step in the wrong direction.

**The problem.**
Visit 52 places in Berlin (berlin52) on a short tour.
A neighbour of a tour is the same tour with one part turned around, and the shortest tour is 7542 long.

**The idea.**
Hill climbing never takes a worse solution, so it cannot leave a local optimum.
*Simulated annealing* takes it sometimes, with the chance exp(-d / T):

- *d* is how much worse the new tour is, so a small loss is more likely than a large one.
- *T* is the *temperature*.
  It is high at the start, and it falls during the run.

| Temperature | Chance to take a tour that is 100 longer |
|---|---|
| 300 (start) | 71.7% |
| 100 | 36.8% |
| 30 | 3.6% |
| 10 | 0.0% |

So the search explores first, and at the end it is a hill climber.
The name comes from metal: it gets hard without cracks if it cools slowly.

![One run of each method](/imgs/ex02_3_simulated_annealing.png)

**What to look for.**
30 runs with 30,000 evaluated tours each:

| Method | Average tour | Best tour | Runs with the optimum |
|---|---|---|---|
| hill climbing | 8298 | 8026 | 0 |
| simulated annealing | 7896 | 7542 | 3 |

- In the picture, hill climbing is fast, and then it is stuck after about 3,000 tours.
  Simulated annealing is much worse for a long time, and better at the end.
- It is no GA: there is only one solution, no population and no crossover.
  But it is a strong and simple method, so compare your GA with it.
- The GA of lesson 13.1 evaluates about as many tours, and its best crossover reaches 8280.
  A GA is not always the best choice, and lesson 13.11 shows how it becomes better.

The article of week 2 of the [course](/course.qmd) uses simulated annealing for a real problem: the duty roster of pharmacies.

**Exercises** ([solutions](/examples/02_before_the_ga/ex02_solutions.md)):

1. Keep the temperature constant, at 300, at 30 and at 3.
   Then cool from 100 to 10.
   Is cooling necessary?
2. Is hill climbing better if it makes ten short climbs with 3,000 tours each?
"""  # noqa: E501
import random
from math import exp
from statistics import mean, stdev

from pyevolve.planning import run_parallel
from pyevolve.planning.benchmark import tour_cost, tsplib_distances

DISTANCES = tsplib_distances("berlin52")
CITIES = range(len(DISTANCES))
OPTIMUM = 7542
EVALUATIONS = 30000
HOT, COLD = 300, 3  # the first and the last temperature
SEEDS = range(1, 31)


def length(tour):
    return tour_cost(tour, DISTANCES)


def neighbour(tour):
    """Turns a random part of the tour around"""
    first, last = sorted(random.sample(range(len(tour) + 1), 2))
    return tour[:first] + tour[first:last][::-1] + tour[last:]


def temperature(progress, hot=HOT, cold=COLD):
    """Falls from hot to cold, by the same factor in every step; the progress goes from 0 to 1"""
    return hot * (cold / hot) ** progress


def search(seed, hot=HOT, cold=COLD, evaluations=EVALUATIONS):
    """Simulated annealing; returns the best length so far and the current length, 200 times during the run

    With hot = 0 it is hill climbing.
    """
    random.seed(seed)
    tour = random.sample(CITIES, len(CITIES))
    now = best = length(tour)
    history = []
    for step in range(1, evaluations):
        new = neighbour(tour)
        worse = length(new) - now
        if worse <= 0 or hot and random.random() < exp(-worse / temperature(step / evaluations, hot, cold)):
            tour = new
            now += worse
            best = min(best, now)
        if step % (evaluations // 200) == 0:
            history.append((best, now))
    return history + [(best, now)]


def compare(workers=None):
    """Returns all runs of hill climbing and of simulated annealing"""
    settings = {"hill climbing": 0, "simulated annealing": HOT}
    runs = list(run_parallel(search, [(seed, hot) for hot in settings.values() for seed in SEEDS], workers=workers))
    return dict(zip(settings, (runs[:len(SEEDS)], runs[len(SEEDS):])))


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    places = [EVALUATIONS * step / 200 for step in range(1, 201)]
    for name, runs in results.items():
        axes.plot(places, [now for _, now in runs[0][:200]], label="%s, seed 1" % name)
    axes.axhline(OPTIMUM, color="grey", linestyle=":", label="optimum")
    axes.set_yscale("log")
    axes.set_yticks([7500, 10000, 15000, 20000], ["7500", "10000", "15000", "20000"])
    axes.minorticks_off()
    axes.set_xlabel("evaluated tours")
    axes.set_ylabel("current tour (log scale)")
    axes.legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    print("the chance to accept a tour that is 100 longer: " + ", ".join(
        "%.1f%% at %d" % (100 * exp(-100 / heat), heat) for heat in (300, 100, 30, 10)))
    comparison = compare()
    for name, runs in comparison.items():
        ends = [history[-1][0] for history in runs]
        print("%-20s mean %5.0f, standard deviation %3.0f, best %5.0f, optimum in %2d of %d runs" % (
            name, mean(ends), stdev(ends), min(ends), ends.count(OPTIMUM), len(ends)))
    try:
        draw(comparison, "simulated_annealing.png")
        print("The picture is in simulated_annealing.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
