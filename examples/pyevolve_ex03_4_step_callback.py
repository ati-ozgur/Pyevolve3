"""Look into a running GA: the engine calls your own function, the step callback, in every generation.

**The idea.**
The callback gets the engine, and so the population, the best individual and the statistics.
Use it to print, to store or to plot what happens.
When it returns `True`, the evolution stops.
The GA is the one of lesson 3.2, so only the callback is new.

**What to look for.**
Every 5 generations the callback prints the best string, and you can watch the zeros disappear.

**Exercises** ([solutions](/examples/03_first_ga/ex03_solutions.md)):

1. Remove the stopping rule with `ga.terminationCriteria.clear()`, and stop the run from the callback as soon as all bits are 1.
2. Store the best and the average score of every generation, and plot both as curves.
"""  # noqa: E501
from pyevolve_ex03_2_onemax_pyevolve import make_ga


def show_best(ga_engine):
    generation = ga_engine.getCurrentGeneration()
    if generation % 5 == 0:
        best = ga_engine.bestIndividual()
        print("generation %2d: %2d ones  %s" % (generation, best.score, "".join(map(str, best))))
    return False


def run_main():
    ga = make_ga(seed=1)
    ga.stepCallback.set(show_best)
    ga.evolve(freq_stats=0)
    print("stopped at generation %d" % ga.getCurrentGeneration())


if __name__ == "__main__":
    run_main()
