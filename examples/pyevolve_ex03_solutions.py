"""Solutions of the exercises of chapter 3, the first GA.

Every answer comes from 10 runs with the seeds 1 to 10, because one run can be luck.

**3.1, exercise 1: without one operator.**
Without crossover, the GA still finds the answer, but it needs more than twice as many generations.
Without mutation, it is as fast as before when it succeeds, but in 5 of 10 runs it gets stuck with one or two zeros: when a bit is 0 in the whole population, crossover cannot bring the 1 back.

**3.1, exercise 2: the tournament size.**
A tournament of 1 picks a random parent, so there is no selection: the GA only drifts, and elitism keeps the best string that it meets.
A tournament of 5 is about twice as fast as one of 2.
This is an easy problem, and on harder ones strong selection can get stuck early (chapter 6).

**3.2, exercise 1: the mutation rate.**
The printed table shows it: 0.01 is the best of the three.
0.1 flips about 5 of the 50 bits in every child, which destroys good strings faster than selection can collect them.

**3.3, exercise 1: without `setMinimax`.**
Maximize `500 - sum(genome)`: 500 is the largest possible sum, so the score is never negative.

**3.3, exercise 2: another mutator.**
It is worse: after 500 generations the sum is still about 39.
Near the optimum nearly every new random value is worse than the old one, while a swap in a list of zeros does no harm.

**3.3, exercise 3: no mutation.**
The sum stays between 70 and 116.
Crossover can only use values that the first population has at the same place.
The default mutator makes no new values either, but it moves the small ones to new places.

**3.3, exercise 4: genes from 0 to 100.**
It is harder: the GA needs about 362 instead of 254 generations, and 4 of the 10 runs stop too early, with a sum of 50.
A gene now has 101 possible values instead of 11, so zeros are rare in the first population.

**3.4, exercise 1: stop from the callback.**
Return `True` when the best score is the number of bits.

**3.4, exercise 2: plot the curves.**
See `plot_history`, which writes `onemax_history.png` if matplotlib is installed.
"""  # noqa: E501
from statistics import mean

import pyevolve_ex03_1_onemax_by_hand as by_hand
import pyevolve_ex03_2_onemax_pyevolve as with_pyevolve

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorIntegerRange, G1DListMutatorSwap
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections import Selectors

SEEDS = range(1, 11)
GENES = 50


def minimize_ga(seed, evaluator=lambda genome: sum(genome), rangemax=10, mutator=G1DListMutatorSwap):
    """The GA of lesson 3.3, ready to run"""
    genome = G1DList(GENES)
    genome.setParams(rangemin=0, rangemax=rangemax)
    genome.evaluator.set(evaluator)
    genome.mutator.set(mutator)
    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.selector.set(Selectors.GRouletteWheel)
    ga.setGenerations(500)
    ga.setGeneMutationRate(0.02)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.terminationCriteria.set(GSimpleGA.ConvergenceCriteria)
    return ga


def maximize_instead(seed):
    ga = minimize_ga(seed, evaluator=lambda genome: 10 * GENES - sum(genome))
    ga.setMinimax(Consts.minimaxType["maximize"])
    return ga


def new_values(seed):
    return minimize_ga(seed, mutator=G1DListMutatorIntegerRange)


def no_mutation(seed):
    ga = minimize_ga(seed)
    ga.setGeneMutationRate(0)
    return ga


def wide_range(seed):
    return minimize_ga(seed, rangemax=100)


def stop_from_callback(seed):
    ga = with_pyevolve.make_ga(seed)
    ga.terminationCriteria.clear()
    ga.stepCallback.set(lambda engine: engine.bestIndividual().score == by_hand.BITS)
    return ga


def history(seed):
    """Returns the best and the average score of every generation"""
    ga = with_pyevolve.make_ga(seed)
    best, average = [], []

    def remember(engine):
        scores = [individual.score for individual in engine.getPopulation()]
        best.append(max(scores))
        average.append(mean(scores))
        return False

    ga.stepCallback.set(remember)
    ga.evolve(freq_stats=0)
    return best, average


def plot_history(seed, filename="onemax_history.png"):
    best, average = history(seed)
    print("3.4, 2: best score in the generations 0, 10, 20: %s" % best[:21:10])
    try:
        import matplotlib
    except ImportError:
        print("        no plot, matplotlib is not installed")
        return
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figure, axes = plt.subplots()
    axes.plot(best, label="best")
    axes.plot(average, label="average")
    axes.set_xlabel("generation")
    axes.set_ylabel("number of ones")
    axes.legend()
    figure.savefig(filename)
    plt.close(figure)


def report(title, results):
    """results: (generations, score) of every seed"""
    generations, scores = zip(*results)
    print("%-40s %6.1f generations, score %d to %d" % (title, mean(generations), min(scores), max(scores)))


def report_ga(title, make_ga):
    results = []
    for seed in SEEDS:
        ga = make_ga(seed)
        ga.evolve(freq_stats=0)
        results.append((ga.getCurrentGeneration(), ga.bestIndividual().score))
    report(title, results)


def report_onemax(title, module=by_hand, **settings):
    """Changes the settings of lesson 3.1, which lesson 3.2 uses too, and puts them back"""
    old = {name: getattr(by_hand, name) for name in settings}
    try:
        for name, value in settings.items():
            setattr(by_hand, name, value)
        results = [module.run(seed) for seed in SEEDS]
    finally:
        for name, value in old.items():
            setattr(by_hand, name, value)
    report(title, [(generations, sum(best)) for generations, best in results])


def run_main():
    print("Average over %d seeds\n" % len(SEEDS))
    report_onemax("3.1    the lesson")
    report_onemax("3.1, 1 no crossover", CROSSOVER_RATE=0)
    report_onemax("3.1, 1 no mutation", MUTATION_RATE=0)
    report_onemax("3.1, 2 tournament of 1", TOURNAMENT_SIZE=1)
    report_onemax("3.1, 2 tournament of 5", TOURNAMENT_SIZE=5)
    for rate in (0.001, 0.01, 0.1):
        report_onemax("3.2, 1 mutation rate %g" % rate, module=with_pyevolve, MUTATION_RATE=rate)
    report_ga("3.3    the lesson", minimize_ga)
    report_ga("3.3, 1 maximize 500 - sum", maximize_instead)
    report_ga("3.3, 2 new random values", new_values)
    report_ga("3.3, 3 no mutation", no_mutation)
    report_ga("3.3, 4 genes from 0 to 100", wide_range)
    report_ga("3.4, 1 stop from the callback", stop_from_callback)
    plot_history(seed=1)


if __name__ == "__main__":
    run_main()
