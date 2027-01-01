"""Solutions of the exercises of chapter 2, random search, hill climbing and simulated annealing.

**2.1, exercise 1: more time.**

| Evaluations | Search | One hill | Many hills | Needle | Deceptive |
|---|---|---|---|---|---|
| 200 | hill climbing | 98% | 24% | 15% | 15% |
| 200 | with restarts | 76% | 58% | 23% | 19% |
| 2,000 | hill climbing | 100% | 22% | 59% | 18% |
| 2,000 | with restarts | 100% | 100% | 92% | 89% |

Hill climbing that is stuck on a small hill stays there, and more time does not help.
The restarts use the time for new chances.
Only on the needle does the long climb get better too, because on flat land it just walks around.

**2.1, exercise 2: the needle.**
One look misses with the chance 1 - 21/10000 = 0.9979, and 200 looks all miss with 0.9979^200 = 0.66.
So the chance to find it is 34%, as in the table.

**2.1, exercise 3: your own problem.**
For a shopping bag, a place is a bag, and a neighbour is the bag with one thing more or less.
Most real problems have many hills, and a few of them have parts that are deceptive.

**2.2, exercise 1: no step at all.**
It would look at the same place 200 times, and learn nothing.
`neighbour` draws again until the place is another one, so with a step size of 0 it would never end.

**2.2, exercise 2: two step sizes.**

| Landscape | Step 100 | Step 1,000 | Two step sizes |
|---|---|---|---|
| One hill | 98% | 70% | 100% |
| Many hills | 24% | 63% | 95% |
| Needle | 15% | 36% | 27% |
| Deceptive | 15% | 6% | 20% |

It is better on all landscapes but the needle, where only exploration counts.
The small steps climb, and the large ones jump to another hill.
A GA does something similar: mutation makes the small steps, and crossover can make the large ones.
"""
import random
from statistics import mean

import pyevolve_ex02_1_four_landscapes as landscapes


def solve_four_landscapes():
    for evaluations in (200, 2000):
        for name, height in landscapes.LANDSCAPES.items():
            shares = []
            for search in (landscapes.hill_climbing, landscapes.with_restarts):
                random.seed(1)
                shares.append(100 * mean(search(height, evaluations) >= landscapes.TOP for _ in range(landscapes.RUNS)))
            print("2.1, 1 %4d evaluations, %-11s hill climbing %3.0f%%, with restarts %3.0f%%" % (
                evaluations, name, *shares))


def mixed_steps(height):
    """Hill climbing with a small step in 9 of 10 cases, and a very large one in the last case"""
    place = random.randrange(landscapes.PLACES)
    best = height(place)
    for _ in range(landscapes.EVALUATIONS - 1):
        new = landscapes.neighbour(place, 3000 if random.random() < 0.1 else 100)
        if height(new) >= best:
            place, best = new, height(new)
    return best


def solve_one_setting():
    for name, height in landscapes.LANDSCAPES.items():
        random.seed(1)
        share = mean(mixed_steps(height) >= landscapes.TOP for _ in range(landscapes.RUNS))
        print("2.2, 2 two step sizes, %-11s %3.0f%%" % (name, 100 * share))


if __name__ == "__main__":
    solve_four_landscapes()
    solve_one_setting()
