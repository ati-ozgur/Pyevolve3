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
"""  # noqa: E501
from statistics import mean
from unittest.mock import patch

import pyevolve_ex09_1_initial_population as start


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


if __name__ == "__main__":
    solve_initial_population()
