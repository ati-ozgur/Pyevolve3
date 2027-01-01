"""Solutions of the exercises of chapter 3, the first GA.

Every answer comes from 10 runs with the seeds 1 to 10, because one run can be luck.

**3.1, exercise 1: no mutation.**
The GA finds only 14 to 26 zeros instead of 50.
Crossover can only use values that the first population has at the same place.
The default mutator swaps two genes: it makes no new values either, but it moves the zeros to new places.

**3.1, exercise 2: genes from 0 to 100.**
Zeros are rare in the first population, but the GA still finds all 50, only later (about 198 instead of 165 generations).

**3.2, exercise 1: without `setMinimax`.**
Maximize `500 - sum(genome)`: 500 is the largest possible sum, so the score is never negative.

**3.2, exercise 2: another mutator.**
It is worse: after 500 generations the sum is still about 34.
Near the optimum nearly every new random value is worse than the old one, while a swap in a list of zeros does no harm.

**3.3, exercise 1: stop from the callback.**
Return `True` when the best score is the number of genes.

**3.3, exercise 2: plot the curves.**
See `plot_history`, which writes `onemax_history.png` if matplotlib is installed.

**3.4, exercise 1: without one operator.**
Without crossover, the GA still finds the answer, but it needs more than twice as many generations.
Without mutation, it is as fast as before when it succeeds, but in 5 of 10 runs it gets stuck with one or two zeros: when a bit is 0 in the whole population, crossover cannot bring the 1 back.

**3.4, exercise 2: the tournament size.**
A tournament of 1 picks a random parent, so there is no selection: the GA only drifts, and elitism keeps the best string that it meets.
A tournament of 5 is about twice as fast as one of 2.
This is an easy problem, and on harder ones strong selection can get stuck early (chapter 6).

**3.5, exercise 1: the mutation rate.**
The printed table shows it: 0.1 flips about 5 of the 50 bits in every child, which destroys good strings faster than selection can collect them.
"""  # noqa: E501
from statistics import mean

import pyevolve_ex03_4_onemax_by_hand as by_hand
import pyevolve_ex03_5_onemax_pyevolve as with_pyevolve

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorIntegerRange, G1DListMutatorSwap
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections import Selectors

SEEDS = range(1, 11)
GENES = 50


def count_zeros(genome):
    return float(sum(1 for value in genome if value == 0))


def simple_ga(seed, evaluator=count_zeros, rangemax=10, mutator=G1DListMutatorSwap):
    """The GA of lesson 3.1, ready to run"""
    genome = G1DList(GENES)
    genome.setParams(rangemin=0, rangemax=rangemax)
    genome.evaluator.set(evaluator)
    genome.mutator.set(mutator)
    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.selector.set(Selectors.GRouletteWheel)
    ga.setGenerations(500)
    ga.terminationCriteria.set(GSimpleGA.ConvergenceCriteria)
    return ga


def no_mutation(seed):
    ga = simple_ga(seed)
    ga.setMutationRate(0)
    return ga


def wide_range(seed):
    return simple_ga(seed, rangemax=100)


def maximize_instead(seed):
    return simple_ga(seed, evaluator=lambda genome: 10 * GENES - sum(genome))


def minimize_with_new_values(seed):
    ga = simple_ga(seed, evaluator=lambda genome: sum(genome), mutator=G1DListMutatorIntegerRange)
    ga.setMinimax(Consts.minimaxType["minimize"])
    return ga


def stop_from_callback(seed):
    ga = simple_ga(seed)
    ga.terminationCriteria.clear()
    ga.stepCallback.set(lambda engine: engine.bestIndividual().score == GENES)
    return ga


def history(seed):
    """Returns the best and the average score of every generation"""
    ga = simple_ga(seed)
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
    print("3.3, 2: best score in the generations 0, 50, 100: %s" % best[:101:50])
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
    axes.set_ylabel("number of zeros")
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
    """Changes the settings of lesson 3.4, which lesson 3.5 uses too, and puts them back"""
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
    report_ga("3.1    the lesson", simple_ga)
    report_ga("3.1, 1 no mutation", no_mutation)
    report_ga("3.1, 2 genes from 0 to 100", wide_range)
    report_ga("3.2, 1 maximize 500 - sum", maximize_instead)
    report_ga("3.2, 2 minimize, new random values", minimize_with_new_values)
    report_ga("3.3, 1 stop from the callback", stop_from_callback)
    plot_history(seed=1)
    report_onemax("3.4    the lesson")
    report_onemax("3.4, 1 no crossover", CROSSOVER_RATE=0)
    report_onemax("3.4, 1 no mutation", MUTATION_RATE=0)
    report_onemax("3.4, 2 tournament of 1", TOURNAMENT_SIZE=1)
    report_onemax("3.4, 2 tournament of 5", TOURNAMENT_SIZE=5)
    for rate in (0.001, 0.01, 0.1):
        report_onemax("3.5, 1 mutation rate %g" % rate, module=with_pyevolve, MUTATION_RATE=rate)


if __name__ == "__main__":
    run_main()
