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

**4.2, exercises 1 and 2: the score and the mutation must fit.**
Average of 5 runs, which stop after 1,000 generations:

| Score | Mutation | Solved | Wrong letters at the end |
|---|---|---|---|
| distance (number) | small step (number) | 5 of 5, after 382 generations | 0 |
| distance (number) | random letter (symbol) | 0 of 5 | 21 |
| right or wrong (symbol) | small step (number) | 0 of 5 | 22 |
| right or wrong (symbol) | random letter (symbol) | 5 of 5, after 824 generations | 0 |

With the distance, a letter that is nearly right needs a small step, and a random letter is nearly always worse.
With right or wrong, a small step from a wrong letter usually gives another wrong letter with the same score, so the GA does not see the way.
The first pair is faster because the distance also says how wrong a letter is.

**4.2, exercise 3: number or symbol?**
A temperature and the number of trucks are numbers: 21 is close to 22, so small steps make sense.
A colour, a nurse and a city are symbols: nurse 3 is not "nearly" nurse 4, so use a random new value.

**4.3, exercise 1: the population.**
The GA finds the hole in 13 of 30 runs with 20 points, in 23 with 80 and in all 30 with 160.
More points at the start mean that one of them is more likely to lie near the hole, but every generation also costs more measurements.

**4.3, exercise 2: no mutation.**
Crossover only combines the east of one point with the north of another.
So the GA can reach only the crossings of the coordinates in the first population, and it stops near the deepest point: the average depth in the hole is 76 m instead of 88 m.

**4.3, exercise 3: the step.**
With steps of 0.05 km the GA finds the hole in 17 of 30 runs, and with 5 km in 24.
Large steps can jump from the basin into the hole.

"""  # noqa: E501
from statistics import mean
from unittest.mock import patch

import pyevolve_ex04_1_thief_in_the_shop as thief
import pyevolve_ex04_2_text_matching as matching
import pyevolve_ex04_3_deepest_point as lake

from pyevolve.perturbations.MutatorG1DList import G1DListMutatorIntegerGaussian, G1DListMutatorIntegerRange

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


def wrong_letters(genome):
    """Every letter is right or wrong, and no wrong letter is better than another"""
    return sum(1 for gene, target in zip(genome, matching.TARGET) if gene != target)


def try_matching(evaluator, mutator, seeds):
    """Returns the average generations, the number of solved runs and the average number of wrong letters"""
    results = [matching.run(seed, evaluator, mutator) for seed in seeds]
    wrong = [wrong_letters(best) for _, best in results]
    return mean(generations for generations, _ in results), wrong.count(0), mean(wrong)


def text_matching(seeds=range(1, 6)):
    scores = (("distance", matching.distance), ("right or wrong", wrong_letters))
    mutators = (("small step", G1DListMutatorIntegerGaussian), ("random letter", G1DListMutatorIntegerRange))
    for score_name, evaluator in scores:
        for mutator_name, mutator in mutators:
            generations, solved, wrong = try_matching(evaluator, mutator, seeds)
            print("4.2    %-14s + %-13s: %4.0f generations, solved in %d of %d runs, %4.1f wrong letters" % (
                score_name, mutator_name, generations, solved, len(seeds), wrong))


def find_hole(**settings):
    """Returns in how many runs the GA finds the hole, and the average depth of these runs"""
    runs = [lake.run(seed, **settings) for seed in lake.SEEDS]
    depths = [lake.score(best) for best in runs if lake.in_the_hole(best)]
    return len(depths), mean(depths)


def deepest_point():
    for title, settings in (
            ("   the lesson", {}), ("1 population 20", {"population": 20}), ("1 population 80", {"population": 80}),
            ("1 population 160", {"population": 160}), ("2 no mutation", {"mutation": 0}),
            ("3 step 0.05 km", {"step": 0.05}), ("3 step 5 km", {"step": 5})):
        found, average = find_hole(**settings)
        print("4.3, %-17s hole found in %2d of %d runs, average depth there %.0f m" % (
            title, found, len(lake.SEEDS), average))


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
    text_matching()
    deepest_point()


if __name__ == "__main__":
    run_main()
