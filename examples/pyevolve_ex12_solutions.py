"""Solutions of the exercises of chapter 12, constraints.

**12.2, exercise 1: how large is a good penalty?**

| Points per kilo | 1 | 1.2 | 2 | 5 | 20 | 100 |
|---|---|---|---|---|---|---|
| % of the optimum | 0.00 | 0.00 | 98.78 | 97.13 | 96.23 | 96.01 |

Most items are worth more than 1.2 points per kilo or not much less, so with a small penalty it pays to overload the van: the best *score* belongs to an illegal load.
A very large penalty works nearly like score 0 near the limit: the GA may not use loads that are a little too heavy on its way to a better one.
So the best penalty is just large enough, and you have to test it.

**12.2, exercise 2: a better start.**
Now the first loads are light enough, and score 0 reaches 95.52%, the penalty 95.93%, the repair 100.00% and the decoder 98.71%.
It saves the way "score 0", and changes the others only a little.

**12.2, exercise 3: a sorted decoder.**
The decoder now reaches 100.00% in all runs.
It loads the good items first, so it contains the greedy rule: the genome with only ones *is* the greedy load, and the GA improves it.
Knowledge about the problem helps more than any setting of the GA.
"""  # noqa: E501
from statistics import mean
from unittest.mock import patch

import pyevolve_ex12_2_thief_in_the_warehouse as warehouse


def average_value(way, **settings):
    """The average result of 30 runs, in percent of the optimum"""
    return 100 * mean(warehouse.run(seed, way, **settings)[-1] for seed in warehouse.SEEDS) / warehouse.optimum()


def sorted_goods():
    return [warehouse.GOODS[place] for place in warehouse.best_first(range(warehouse.ITEMS))]


def solve_thief_in_the_warehouse():
    for points in (1, 1.2, 2, 5, 20, 100):
        with patch.object(warehouse, "PENALTY", points):
            print("12.2, 1 penalty %5s: %.2f%%" % (points, average_value("penalty")))
    for way in warehouse.WAYS:
        print("12.2, 2 fewer ones, %-8s %.2f%%" % (way, average_value(way, share=0.1)))
    with patch.object(warehouse, "GOODS", sorted_goods()):
        print("12.2, 3 decoder with sorted items: %.2f%%" % average_value("decoder"))


if __name__ == "__main__":
    solve_thief_in_the_warehouse()
