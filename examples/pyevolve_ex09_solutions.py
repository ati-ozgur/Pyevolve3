"""Solutions of the exercises of chapter 9, population and stopping.

**9.1, exercise 1: more time.**
Not completely: after 1,200 generations the random start reaches 8088, and the 52 greedy tours 7670.
One greedy tour ends at 7942 and the copies at 8030.
The random start comes close to the others, but it pays for it with many more evaluations.

**9.1, exercise 2: one good individual takes over.**
In generation 5 they are 22% of the tours, in generation 8 85% and in generation 11 99%.
This is the takeover of lesson 6.2: one individual that is much better than the others soon has only relatives around it.
So a single good start also costs diversity.

**9.1, exercise 3: your own project.**
Typical rules are: always take the cheapest, the nearest, the most urgent or the largest one next.
The result of the rule is also the first baseline of your article.

**9.2, exercise 1: elitism and mutation.**
With the rate 0.02, the GA ends at 2.8 without elitism and at 1.6 with 1 or 25 elites.
With the rate 0.2, it ends at 38.4 without elitism, at 10.7 with one elite and at 1.2 with 25.
The more mutation destroys, the more important it is to keep the good ones.

**9.2, exercise 2: many elites on the traps.**
Without elitism the GA reaches 85.1% of the optimum, with 1 elite 91.7%, with 5 91.4%, with 25 90.8% and with 45 89.9%.
Here one elite is enough, and many elites are a little worse: they leave less room for new individuals.
There are always 6000 evaluations.
With `setElitismReevaluation(True)` and 45 elites there are 11355, and the results are exactly the same.
So this setting is only useful if the same individual can get another score the next time, e.g. from a random simulation: then an individual that was lucky once does not stay the best one forever.

**9.3, exercise 1: fewer and more evaluations.**
With 2,000 evaluations, 50 individuals are the best for the traps (88.7%), and 200 reach only 78.6%.
With 30,000 evaluations, 500 individuals are the best (99.8%), and 50 reach 98.2%.
The more evaluations you have, the larger the population may be.

**9.3, exercise 2: without mutation.**
The small populations suffer: with 10 individuals OneMax falls from 100.0% to 72.6%, and the traps from 85.8% to 61.4%.
They contain too few different genes, and without mutation nothing new comes in.
Now 200 individuals are the best for both problems (100.0% and 96.8%).
For the traps this is even better than with mutation (92.5%), because mutation breaks solved groups.

**9.3, exercise 3: your own project.**
If one evaluation takes 1 second, 6,000 evaluations take 100 minutes, and 30 runs take 50 hours.
Measure this first, and plan your experiments with the result.

**9.4, exercise 1: two cures together.**
A little: the larger population with weaker selection reaches 58.1, and with more mutation 57.8 (alone 57.4).
An even larger population with 1,000 individuals reaches 57.1, because it has too few generations: its diversity is still 29.0% at the end.

**9.4, exercise 2: random immigrants.**
Hardly: 6 immigrants give 52.6 and 20 give 53.0, and the GA without them 52.2.
Random individuals are much worse than the others, so selection removes them before crossover can use their genes.
New genes are not enough, they also need time to prove themselves.

**9.6, exercise 1: without crossover.**
No: now both grow equally fast, to 37.9% and 37.8% after one generation.
Only crossover sees the length of a schema.

**9.6, exercise 2: no free lunch.**
Over all 1024 landscapes, both searches find the height 2.4375 on average, exactly the same.
On the 248 smooth ones, where all the steps together are at most 3 high, the climbing search is better (2.081 and 2.044).
A clever search is only better if the problem has the structure that it expects.
"""  # noqa: E501
from itertools import product
from statistics import mean
from unittest.mock import patch

import pyevolve_ex09_1_initial_population as start
import pyevolve_ex09_2_elitism as elitism
import pyevolve_ex09_3_population_size as sizes
import pyevolve_ex09_4_early_convergence as early
import pyevolve_ex09_6_why_a_ga_works as theory

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverBinary import G1DBinaryStringXSinglePoint
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import SelectorTournament


def relatives(generations=15, seeds=range(1, 11)):
    """The share of tours, in percent, that share more than half of their steps with the greedy tour"""
    def steps(tour):
        return {frozenset(step) for step in zip(tour, tour[1:] + tour[:1])}

    greedy = start.greedy_tour(0)
    shares = []
    with patch.object(start, "GENERATIONS", generations):
        for seed in seeds:
            history = []
            start.run(seed, [greedy], lambda engine, history=history: history.append(100 * mean(
                len(steps(list(tour)) & steps(greedy)) > len(greedy) / 2 for tour in engine.getPopulation())))
            shares.append(history)
    return [mean(values) for values in zip(*shares)]


def solve_initial_population():
    with patch.object(start, "GENERATIONS", 1200):
        for name, runs in start.compare().items():
            print("9.1, 1 %-16s after 1200 generations %.0f" % (name, mean(lengths[-1] for lengths in runs)))
    print("9.1, 2 relatives of the greedy tour: %s" % " ".join("%.0f%%" % share for share in relatives()))


def run_traps(seed, elites, reevaluation=False):
    """Returns the best score of the traps, in percent of the optimum, and the number of evaluations"""
    evaluations = []

    def count(bits):
        evaluations.append(1)
        return sizes.traps(bits)

    genome = G1DBinaryString(sizes.BITS)
    genome.evaluator.set(count)
    genome.crossover.set(G1DBinaryStringXSinglePoint)
    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(50)
    ga.setGenerations(119)
    ga.setGeneMutationRate(1 / sizes.BITS)
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    ga.setElitism(elites > 0)
    if elites:
        ga.setElitismReplacement(elites)
    ga.setElitismReevaluation(reevaluation)
    ga.evolve(freq_stats=0)
    return 100 * ga.bestIndividual().score / sizes.BITS, len(evaluations)


def solve_elitism():
    for rate in (0.02, 0.2):
        print("9.2, 1 mutation rate %.2f" % rate)
        elitism.report(elitism.compare((0, 1, 25), rate=rate))
    for elites in elitism.ELITES:
        for reevaluation in (False, True):
            scores, evaluations = zip(*(run_traps(seed, elites, reevaluation) for seed in elitism.SEEDS))
            print("9.2, 2 traps, %2d elites, evaluated again: %-5s %.1f%% of the optimum, %.0f evaluations" % (
                elites, reevaluation, mean(scores), mean(evaluations)))


def solve_population_size():
    print("9.3, 1 with 2,000 evaluations")
    sizes.report(sizes.compare(evaluations=2000))
    print("9.3, 1 with 30,000 evaluations (10 runs)")
    with patch.object(sizes, "SEEDS", range(1, 11)), patch.object(sizes, "PROBLEMS", {"traps": sizes.traps}):
        sizes.report(sizes.compare(evaluations=30000))
    print("9.3, 2 without mutation")
    sizes.report(sizes.compare(rate=0))


def immigrants(number):
    """A step callback that replaces the worst individuals by random ones"""
    def replace_worst(engine):
        population = engine.getPopulation()
        for place in range(number):
            individual = population[len(population) - 1 - place]
            individual.initialize(ga_engine=engine)
            individual.evaluate()
        population.sort()
    return replace_worst


def solve_early_convergence():
    for name, settings in (("weaker selection", {"size": 300, "tournament": 2}),
                           ("more mutation", {"size": 300, "rate": 1 / early.BITS}),
                           ("1,000 individuals", {"size": 1000})):
        _, best, different = early.average_run(**settings)
        print("9.4, 1 larger population, %-17s score %.1f, diversity at the end %.1f%%" % (
            name, best[-1], different[-1]))
    for number in (0, 6, 20):
        # the immigrants are evaluated too, so there are fewer generations
        share = early.EVALUATIONS * early.USUAL["size"] // (early.USUAL["size"] + number)
        scores = [early.run_once(seed, evaluations=share, callback=immigrants(number), **early.USUAL)[-1][1]
                  for seed in early.SEEDS]
        print("9.4, 2 %2d immigrants: score %.1f" % (number, mean(scores)))


def left_to_right(seen):
    return len(seen)


def climb(seen):
    """The free place that is nearest to the best place so far"""
    best = max(seen, key=seen.get) if seen else 2
    return min((place for place in range(5) if place not in seen), key=lambda place: abs(place - best))


def search(choose, landscape, evaluations=3):
    """Returns the best height that the search finds"""
    seen = {}
    for _ in range(evaluations):
        place = choose(seen)
        seen[place] = landscape[place]
    return max(seen.values())


def solve_why_a_ga_works():
    for name, (shares, _) in theory.average_run(crossover=False).items():
        print("9.6, 1 without crossover, %-5s %.1f%%, then %.1f%%" % (name, shares[0], shares[1]))
    landscapes = list(product(range(4), repeat=5))
    smooth = [heights for heights in landscapes if sum(abs(a - b) for a, b in zip(heights, heights[1:])) <= 3]
    for choose in (left_to_right, climb):
        print("9.6, 2 %-13s all %d landscapes %.4f, %d smooth ones %.3f" % (
            choose.__name__, len(landscapes), mean(search(choose, heights) for heights in landscapes),
            len(smooth), mean(search(choose, heights) for heights in smooth)))


if __name__ == "__main__":
    solve_initial_population()
    solve_elitism()
    solve_population_size()
    solve_early_convergence()
    solve_why_a_ga_works()
