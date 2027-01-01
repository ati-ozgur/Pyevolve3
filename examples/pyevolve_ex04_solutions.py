"""Solutions of the exercises of chapter 4, representation.

**4.1, exercise 1: two simple rules.**
Most valuable first gives 3450 euros: the heavy carpet takes more than half of the bag.
Most value per kilo first gives 4600 euros, but it leaves 3.5 kg empty.
The best bag has 5050 euros: it leaves the telephone and takes the vase, and is then exactly full.
The second rule is quick and quite good, so a GA should always be compared with such a rule.

**4.1, exercise 2: without the limit.**
The thief takes everything, 74.5 kg.
The GA does exactly what the score says, not what you meant, so look at the solutions and not only at the scores.

**4.1, exercise 3: more items.**
Every new item doubles the number of bags.
15 items take 0.03 seconds, 30 items 18 minutes, and 50 items about 36 years.

**4.1, exercise 4: a smaller bag.**
With 20 kg, 7% of all bags fit; with 2 kg, only 0.03%.
Then nearly all bags of the first population score 0, and selection cannot tell a bag that is a little too heavy from one that is much too heavy.
The GA finds the best bag in 25, 27, 10 and 3 of 30 runs for 20, 10, 5 and 2 kg.
Chapter 12 shows better ways to treat a bag that is too heavy.
"""  # noqa: E501
from statistics import mean
from unittest.mock import patch

import pyevolve_ex04_1_thief_in_the_shop as thief

SEEDS = range(1, 31)


def fill(rule):
    """Takes the items in the order of the rule, the highest number first, and skips what does not fit"""
    genome = [0] * len(thief.ITEMS)
    for i in sorted(range(len(thief.ITEMS)), key=lambda i: rule(*thief.ITEMS[i][1:]), reverse=True):
        genome[i] = 1
        if thief.weight(genome) > thief.LIMIT:
            genome[i] = 0
    return genome


def most_valuable_first():
    return fill(lambda weight, value: value)


def most_value_per_kilo_first():
    return fill(lambda weight, value: value / weight)


def try_limit(limit):
    """Returns the share of bags that fit, the best value and in how many runs the GA finds it"""
    with patch.object(thief, "LIMIT", limit):
        bags = list(thief.all_bags())
        fitting = mean(thief.weight(bag) <= limit for bag in bags)
        best = max(map(thief.score, bags))
        found = sum(thief.score(thief.run(seed)) == best for seed in SEEDS)
    return fitting, best, found


def run_main():
    print("4.1, 1 most valuable first:       %s" % thief.describe(most_valuable_first()))
    print("4.1, 1 most value per kilo first: %s" % thief.describe(most_value_per_kilo_first()))
    print("4.1, 2 without the limit:         %s" % thief.describe(thief.run(seed=1, evaluator=thief.value)))
    for items in (15, 30, 50):
        print("4.1, 3 %d items: %d bags, %.2g seconds" % (items, 2 ** items, 2 ** items / 1e6))
    for limit in (20, 10, 5, 2):
        fitting, best, found = try_limit(limit)
        print("4.1, 4 limit %2d kg: %.2f%% of the bags fit, best value %d, found in %d of %d runs" % (
            limit, 100 * fitting, best, found, len(SEEDS)))


if __name__ == "__main__":
    run_main()
