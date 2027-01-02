"""Solutions of the exercises of chapter 12, constraints.

**12.1, exercise 1: other crossovers.**

| Crossover | 16 queens: attacks left | Solved | 32 queens: attacks left | Solved |
|---|---|---|---|---|
| cycle (CX) | 0.27 | 22 of 30 | 0.20 | 24 of 30 |
| PMX | 0.50 | 16 of 30 | 2.03 | 1 of 30 |
| OX | 0.63 | 12 of 30 | 4.17 | 0 of 30 |
| none | 0.03 | 29 of 30 | 1.03 | 5 of 30 |

In a child of CX, every queen stands where it stood in one of the parents.
PMX moves some queens, and OX moves many: it keeps the *order* of the genes, which is good for tours but means nothing for queens.
With 16 queens, the GA without crossover is even the best one, and with 32 queens CX is.
So always test your GA without crossover too (lesson 8.3).

**12.1, exercise 2: 32 queens.**
Only the permutation with CX solves it often: 24 of 30 runs, with 0.20 attacks left on average.
One queen per column solves it in 2 runs (1.57 attacks left), and any square never (6.57).

**12.1, exercise 3: your own project.**
Examples: a permutation for "everything exactly once", a list of allowed values for each gene, or one gene per group for "choose one of these".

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
The cost is 19.98 instead of 19.66, but the difference is not significant (p = 0.33).
So the good start helps at most a little here: the moves are strong enough to repair random rosters.

**12.5, exercise 3: a third move for the GA.**
With 4,000 rosters we cannot say it: with *swap* the GA reaches 19.18, which is not significantly better than without it (p = 0.27), and it is as good as hill climbing (p = 0.81).
With 12,000 rosters the answer is no: with *swap* the GA reaches 18.33, which is not better than without it (p = 0.67), and hill climbing is still better (p = 0.0003).
Hill climbing spends all its rosters on one solution, and the GA spreads them over its population.
This landscape seems to have few bad traps, so exploitation wins.

**12.6, exercise 1: plain numbers.**
We get the most valuable bag, with 5050 euros and the noise 21.
One euro counts as much as one point of noise, and the values are in the thousands, so the noise does not matter.
Before you add two objectives, bring them to the same scale.

**12.6, exercise 2: more shares.**
No, it finds the same 8 bags.
The bags with the noise 8, 9 and 18 lie below the line: for every share, one of their neighbours on the line has a higher score.
The bags with the noise 2 and 3 lie exactly on the line.
For one single share (0.8633...) they are as good as their neighbours, but for no share they are better.

**12.6, exercise 3: the noise as a constraint.**
It finds 12 of the 13 bags, also those below the line.
With the limit 3, the GA misses the best bag (2500 euros) in all five runs and ends with 2350 euros: this is a mistake of the GA and not of the method.
This is the *epsilon-constraint method*: one objective stays, and the others become limits.
It is often easier to explain too: "at most 10 points of noise" means more to people than "a share of 0.55".
"""  # noqa: E501
import random
from fractions import Fraction
from statistics import mean, pstdev
from unittest.mock import patch

import pyevolve_ex12_1_n_queens as queens
import pyevolve_ex12_2_thief_in_the_warehouse as warehouse
import pyevolve_ex12_3_staff_rostering as roster
import pyevolve_ex12_5_a_year_of_rosters as year
import pyevolve_ex12_6_several_objectives as objectives

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.permutation import G1DListCrossoverCycle, G1DListCrossoverOX, G1DListCrossoverPMX
from pyevolve.planning import run_parallel
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import SelectorTournament
from pyevolve.statistical_tests import mann_whitney_u


def attacks_left(seed, name, crossover, rate, number):
    """The result of one run with another number of queens"""
    decode, _, permutation, size = queens.GENOMES[name]
    largest = number ** 2 - 1 if name == "any square" else number - 1
    with patch.object(queens, "QUEENS", number), \
            patch.dict(queens.GENOMES, {name: (decode, largest, permutation, size)}):
        return queens.run(seed, name, crossover, rate)[-1]


def print_queens(title, *settings):
    results = list(run_parallel(attacks_left, [(seed, *settings) for seed in queens.SEEDS]))
    print("%s: %.2f attacks left, solved %d of %d" % (title, mean(results), results.count(0), len(results)))


def solve_n_queens():
    permutation = "permutation of the rows"
    for number in (16, 32):
        for name, crossover, rate in (("CX", G1DListCrossoverCycle, 0.9), ("PMX", G1DListCrossoverPMX, 0.9),
                                      ("OX", G1DListCrossoverOX, 0.9), ("none", G1DListCrossoverOX, 0)):
            print_queens("12.1, 1 %d queens, crossover %-4s" % (number, name), permutation, crossover, rate, number)
    for name in queens.GENOMES:
        print_queens("12.1, 2 32 queens, %-23s" % name, name, G1DListCrossoverCycle, 0.9, 32)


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


def best_with_score(score):
    """Returns (noise, value) of the best bag of a few runs"""
    best = []
    for seed in objectives.SEEDS:
        genome = G1DBinaryString(len(objectives.ITEMS))
        genome.evaluator.set(score)
        ga = GSimpleGA.GSimpleGA(genome, seed=seed)
        ga.setPopulationSize(60)
        ga.setGenerations(50)
        ga.setGeneMutationRate(1 / len(objectives.ITEMS))
        ga.selector.set(SelectorTournament)
        ga.setSortType(Consts.sortType["raw"])
        ga.evolve(freq_stats=0)
        best.append(list(ga.bestIndividual()))
    _, value, noise = objectives.totals(max(best, key=score))
    return noise, value


def plain_numbers(bag):
    kilos, value, noise = objectives.totals(bag)
    return max(0, value - noise) if kilos <= objectives.LIMIT else 0


def quiet_bag(limit):
    def score(bag):
        kilos, value, noise = objectives.totals(bag)
        return value if kilos <= objectives.LIMIT and noise <= limit else 0
    return score


def best_of_all_shares(points, steps=1000):
    """All points that have the best weighted sum for some share; fractions, so that equal scores are really equal"""
    found = set()
    for step in range(steps + 1):
        share = Fraction(step, steps)
        scores = {(noise, value): (1 - share) * Fraction(value, objectives.MOST_VALUE)
                  + share * (1 - Fraction(noise, objectives.MOST_NOISE)) for noise, value in points}
        best = max(scores.values())
        found |= {point for point, score in scores.items() if score == best}
    return found


def solve_several_objectives():
    print("12.6, 1 plain numbers: noise %d, value %d" % best_with_score(plain_numbers))
    points = objectives.all_points()
    front = objectives.pareto_front(points)
    print("12.6, 2 all shares find: %s" % sorted(best_of_all_shares(front) & set(front)))
    found = {best_with_score(quiet_bag(limit)) for limit in range(22)}
    print("12.6, 3 limits for the noise find %d of %d bags" % (len(found & set(front)), len(front)))


if __name__ == "__main__":
    solve_n_queens()
    solve_thief_in_the_warehouse()
    solve_staff_rostering()
    solve_a_year_of_rosters()
    solve_several_objectives()
