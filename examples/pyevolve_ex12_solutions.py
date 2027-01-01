"""Solutions of the exercises of chapter 12, constraints.

**12.2, exercise 1: how large is a good penalty?**

| Points per kilo | 1 | 1.2 | 2 | 5 | 20 | 100 |
|---|---|---|---|---|---|---|
| % of the optimum | 0.00 | 0.00 | 98.78 | 97.13 | 96.23 | 96.01 |

46 items are worth more than 1.2 points per kilo, and together they weigh 1890 kg.
So with a small penalty it pays to overload the van, and the best *score* belongs to an illegal load.
A very large penalty works nearly like score 0 near the limit: the GA may not use loads that are a little too heavy on its way to a better one.
So the best penalty is just large enough, and you have to test it.

**12.2, exercise 2: a better start.**
Now the first loads are light enough, and score 0 reaches 95.52%, the penalty 96.76%, the repair 100.00% and the decoder 98.71%.
It saves the way "score 0", and changes the others only a little.

**12.2, exercise 3: a sorted decoder.**
The decoder now reaches 100.00% in all runs.
It loads the good items first, so it contains the greedy rule: the genome with only ones *is* the greedy load, and the GA improves it.
Knowledge about the problem helps more than any setting of the GA.

**12.3, exercise 1: one cell of the table.**
Every post has exactly one person in a legal table.
If you delete a post from a cell, nobody stands there.
If you write a post into a free cell, two people stand there.
If you change a post into another one, both things happen.
So a legal table needs at least two changes at the same time, and a mutation of single cells cannot do this.

**12.3, exercise 2: a better mutation for the table.**
No: now the table reaches 7.67, and the list with *replace* 8.17.
So the table was not a bad genome, it had the wrong operators.
A genome and its operators belong together, and you have to choose both.

**12.3, exercise 3: a new rule.**
The greedy rule does not know the new rule, and its cost is now 32.47.
The GA reaches 7.29, and it finds the old optimum 7.27, without breaking the new rule, in 29 of 30 runs.
We changed only the cost, and no operator.
This is a strong side of a GA: the rules of real problems change often, and a special rule must be written again every time.

**12.5, exercise 1: what the greedy rule forgets.**

| Part of the cost | Leading | Religious | Public | Weekend | Duties | Points |
|---|---|---|---|---|---|---|
| greedy | 9.81 | 3.13 | 2.63 | 4.90 | 2.40 | 2.66 |
| best possible | 2.88 | 2.62 | 2.40 | 4.90 | 2.17 | 2.17 |

6.93 of the 8.41 points between both, that is 82%, come from the leading duties, which the rule does not see.
The rest is nearly perfect.

**12.5, exercise 2: without a greedy start.**
The cost is 18.93 instead of 18.21, but the difference is not significant (p = 0.17).
So the good start helps at most a little here: the moves are strong enough to repair random rosters.

**12.5, exercise 3: a third move for the GA.**
No: with *swap* the GA reaches 18.33, which is not better than without it (p = 0.67), and hill climbing is still better (p = 0.0003).
Hill climbing spends all its 12,000 rosters on one solution, and the GA spreads them over 40.
This landscape seems to have few bad traps, so exploitation wins.
"""  # noqa: E501
import random
from statistics import mean, pstdev
from unittest.mock import patch

import pyevolve_ex12_2_thief_in_the_warehouse as warehouse
import pyevolve_ex12_3_staff_rostering as roster
import pyevolve_ex12_5_a_year_of_rosters as year

from pyevolve.planning import run_parallel
from pyevolve.statistical_tests import mann_whitney_u


def result(seed, way, points=5, share=0.5, best_items_first=False):
    """One run with other settings; they are changed here, because every run can have its own process"""
    goods = warehouse.GOODS
    if best_items_first:
        goods = [goods[place] for place in warehouse.best_first(range(warehouse.ITEMS))]
    with patch.multiple(warehouse, PENALTY=points, GOODS=goods):
        return warehouse.run(seed, way, share)[-1]


def average_value(*settings):
    """The average result of 30 runs, in percent of the optimum"""
    return 100 * mean(run_parallel(result, [(seed, *settings) for seed in warehouse.SEEDS])) / warehouse.optimum()


def solve_thief_in_the_warehouse():
    for points in (1, 1.2, 2, 5, 20, 100):
        print("12.2, 1 penalty %5s: %.2f%%" % (points, average_value("penalty", points)))
    for way in warehouse.WAYS:
        print("12.2, 2 fewer ones, %-8s %.2f%%" % (way, average_value(way, 5, 0.1)))
    print("12.2, 3 decoder with sorted items: %.2f%%" % average_value("decoder", 5, 0.5, True))


def hand_over(genome, **args):
    """A mutation for the table: a person who works on a random day gives the post to an allowed person"""
    table = genome.genomeList
    day = random.randrange(roster.DAYS)
    today = [person for person in roster.PEOPLE if table[person][day]]
    giver = random.choice(today)
    post = table[giver][day]
    taker = random.choice(roster.candidates(today, post - 1))
    table[giver][day], table[taker][day] = 0, post
    return 1


def run_table(seed):
    def genome():
        table = roster.table_genome(roster.G2DListCrossoverSingleVPoint)
        table.mutator.set(hand_over)
        return table

    with patch.dict(roster.METHODS, {"hand over in the table": genome}):
        return roster.run(seed, "hand over in the table")[-1]


def run_with_rest(seed, method):
    """The new rule is added here, because every run can have its own process"""
    old_cost = roster.cost

    def cost_with_rest(days):
        people = [{person for _, person in pairs} for pairs in days]
        return old_cost(days) + 2 * sum(len(one & other) for one, other in zip(people, people[2:]))

    if method == "greedy":
        return cost_with_rest(roster.days_of_list(roster.greedy(seed)))
    with patch.object(roster, "cost", cost_with_rest):
        return roster.run(seed, method)[-1]


def solve_staff_rostering():
    costs = list(run_parallel(run_table, [(seed,) for seed in roster.SEEDS]))
    print("12.3, 2 table with a better mutation: %.2f" % mean(costs))
    for method in ("greedy", "list, replace and balance"):
        costs = list(run_parallel(run_with_rest, [(seed, method) for seed in roster.SEEDS]))
        print("12.3, 3 with the new rule, %-25s %.2f, %d runs with the old optimum" % (
            method, mean(costs), sum(cost < roster.OPTIMUM + 0.00001 for cost in costs)))


def parts_of_the_cost(genes):
    _, counts = year.measure(genes)
    counts["lead"] = [counts["lead"][person] for person in year.SENIOR]
    return {kind: weight * pstdev(counts[kind]) for kind, weight in year.WEIGHTS.items()}


def solve_a_year_of_rosters():
    """This one needs some minutes"""
    greedy = []
    for seed in year.SEEDS:
        random.seed(seed)
        greedy.append(parts_of_the_cost(year.greedy_roster()))
    print("12.5, 1 parts of the greedy cost: %s" % ", ".join(
        "%s %.2f" % (kind, mean(parts[kind] for parts in greedy)) for kind in year.WEIGHTS))

    usual = year.compare(("hill climbing", "GA"))
    for name, share, moves in (("without a greedy start", 0, (year.replace, year.balance)),
                               ("with swap", 0.2, (year.replace, year.swap, year.balance))):
        costs = list(run_parallel(year.ga, [(seed, year.EVALUATIONS, share, moves) for seed in year.SEEDS]))
        print("12.5, 2 and 3 GA %s: %.2f, against the usual GA p = %.2f, against hill climbing p = %.4f" % (
            name, mean(costs), mann_whitney_u(costs, usual["GA"]).pvalue,
            mann_whitney_u(costs, usual["hill climbing"]).pvalue))


if __name__ == "__main__":
    solve_thief_in_the_warehouse()
    solve_staff_rostering()
    solve_a_year_of_rosters()
