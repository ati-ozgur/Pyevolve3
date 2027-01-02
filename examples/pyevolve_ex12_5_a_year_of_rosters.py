"""A year of rosters: what if the problem is larger and has more rules?

**One gene means:** the person who stands at this post on this day, as in lesson 12.3.
Now there are 365 days, so the genome has 2,190 genes.

**The new rules.**

- *Hard:* nobody works during the leave (20 days for everybody), or on the day after a duty.
  At least one of the four building guards has 10 or more years of service.
- *Soft:* the duties on weekends, public holidays and religious holidays are shared equally, and so are all duties and their points.
  A public holiday gives 2 points and a religious one 3.
- Every day has a *lead guard*, and only people with 10 or more years of service can lead.
  The leading duties are shared equally too.

The cost is a weighted sum again, and the best possible cost is 17.13.

**The methods.**

- **Greedy:** every duty goes to the person with the smallest load so far.
  It forgets the leading duties, because they depend on all four guards of the day.
- **Hill climbing:** starts with one greedy roster, makes a small change, and keeps it if the cost is not worse.
  The changes are *replace*, *balance* and *swap*, which exchanges the people of two days.
- **GA:** a fifth of the first population is greedy, and the mutation uses *replace* and *balance*.
  The crossover takes a block of days from the other parent, and *repairs* the two days at the cuts, because somebody could work on two days running there.

Hill climbing and the GA may make 4,000 rosters each.
No method ever makes a roster that breaks a hard rule.

![The cost of 30 runs; random rosters are far above the picture](/imgs/ex12_5_a_year_of_rosters.png)

**What to look for.**

| Method | Mean | Best | Worst |
|---|---|---|---|
| random | 120.01 | 105.04 | 139.94 |
| greedy | 25.54 | 21.31 | 29.40 |
| hill climbing | 19.00 | 17.13 | 21.91 |
| GA | 19.66 | 17.40 | 22.52 |

- In lesson 12.3 the greedy rule was perfect, and now it is not any more.
- The GA is much better than greedy, but not better than the simple hill climbing.
  Hill climbing even has the better average, but this difference can be luck (p = 0.234, A12 = 0.59, lesson 10.1).
- **These settings are small, so that the program is fast.**
  For better and more realistic results, set `POPULATION = 40` and `GENERATIONS = 300`, which makes 12,000 rosters in each run.
  Then hill climbing reaches 17.55 on average and the GA 18.21, and the difference is significant (p = 0.001, A12 = 0.74).
  So the number of evaluations can change your conclusion, and an article must report it.
- This result is not a mistake of the example, and it is an important one.
  A GA is not always the best method, so compare it with a simple local search that uses the same changes and the same number of evaluations.
  If you publish only the comparison with greedy, your readers learn less than you know.
- The project has the same order in its own 30 runs with other seeds: 17.95 for hill climbing and 18.50 for the GA.
  There the difference was not significant (p = 0.071, corrected for several tests).

The program needs about half a minute on a computer with 12 cores, and longer on a laptop; the larger settings need about three times as long.

**Where this example comes from.**
It is a project of Atilla Özgür, Furkan Korkmaz and Kahraman Berkay, who wrote it together (Apache License 2.0).
An article about it is in preparation.
The holidays are the real ones of 2027 in Türkiye, and all people and leaves are invented.

**Exercises** ([solutions](/examples/12_constraints/ex12_solutions.md)):

1. Which part of its cost does the greedy rule lose, compared with the best possible roster?
   Print the six parts of the cost.
2. Start the GA without greedy rosters.
   How much does the good start help?
3. Hill climbing has the change *swap*, and the GA does not.
   Is this the reason for the difference?
"""  # noqa: E501
import random
from datetime import date, timedelta
from statistics import mean, pstdev

from pyevolve_ex12_3_staff_rostering import BUILDINGS, GATES, PEOPLE, POSTS, STAFF, TEAMS

from pyevolve import Consts, GSimpleGA
from pyevolve.planning import run_parallel
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament
from pyevolve.statistical_tests import mann_whitney_u, vargha_delaney_a12

DAYS = 365
DATES = [date(2027, 1, 1) + timedelta(day) for day in range(DAYS)]
RELIGIOUS = {67, 68, 69, 135, 136, 137, 138}  # public calendar of Türkiye, days from 0
PUBLIC = {0, 112, 120, 195, 241, 301}
WEEKEND = {day for day in range(DAYS) if DATES[day].weekday() >= 5}
SENIOR = {person for person in PEOPLE if STAFF[person][2] >= 10}  # years of service

# The first days of the two leaves of every person; every leave has 10 days
LEAVES = [
    (14, 315), (104, 256), (69, 330), (13, 302), (32, 196), (84, 350), (117, 313), (114, 317),
    (82, 202), (134, 258), (80, 244), (29, 342), (125, 292), (64, 323), (87, 257), (72, 219),
    (14, 277), (142, 191), (137, 324), (44, 290), (26, 312), (112, 242), (10, 349), (71, 336),
    (108, 316), (121, 214), (58, 261), (79, 187), (87, 207), (118, 299), (147, 310), (58, 349),
    (65, 237), (144, 244), (12, 262), (127, 213), (74, 202), (109, 263), (52, 219), (90, 297),
]
ABSENT = [{day for first in leaves for day in range(first, first + 10)} for leaves in LEAVES]
OPTIMUM = 17.129061
# Small numbers, so that the program ends in about half a minute.
# For better and more realistic results, increase both: 40 and 300 need about three times as long.
POPULATION = 20
GENERATIONS = 200
EVALUATIONS = POPULATION * GENERATIONS  # hill climbing makes as many rosters as the GA
SEEDS = range(1, 31)


def points(day):
    return 3 if day in RELIGIOUS else 2 if day in PUBLIC else 1


POINTS = [points(day) for day in range(DAYS)]
BUILDING = [building for _, building, _ in STAFF]
ABSENT_ON = [{person for person in PEOPLE if day in ABSENT[person]} for day in range(DAYS)]
RANK = {person: place for place, person in enumerate(
    sorted(SENIOR, key=lambda person: (-STAFF[person][2], person)))}  # the most years of service first


def measure(genes):
    """Returns the number of broken rules, and how many duties of every kind each person has"""
    counts = {kind: [0] * len(STAFF) for kind in ("lead", "religious", "public", "weekend", "duties")}
    lead, duties = counts["lead"], counts["duties"]
    broken = 0
    yesterday = set()
    for day in range(DAYS):
        posts = genes[day * POSTS:(day + 1) * POSTS]
        today = set(posts)
        broken += sum(posts.count(person) > 1 for person in today) if len(today) < POSTS else 0
        broken += len(today & yesterday) + len(today & ABSENT_ON[day])
        seniors = []
        for building, person in enumerate(posts[:BUILDINGS]):
            broken += BUILDING[person] != building
            if person in RANK:
                seniors.append((lead[person], RANK[person], person))
        if seniors:  # the senior who led least often leads this day
            lead[min(seniors)[2]] += 1
        else:
            broken += 1
        for person in posts:
            duties[person] += 1
        yesterday = today
    counts["points"] = duties[:]  # one point per duty, and more on holidays
    for kind, days, more in (("religious", RELIGIOUS, 2), ("public", PUBLIC, 1), ("weekend", WEEKEND, 0)):
        for day in days:
            for person in genes[day * POSTS:(day + 1) * POSTS]:
                counts[kind][person] += 1
                counts["points"][person] += more
    return broken, counts


WEIGHTS = {"lead": 15, "religious": 12, "public": 8, "weekend": 10, "duties": 5, "points": 5}


def cost(genes):
    broken, counts = measure(genes)
    counts["lead"] = [counts["lead"][person] for person in SENIOR]  # only seniors lead
    return 1000 * broken + sum(weight * pstdev(counts[kind]) for kind, weight in WEIGHTS.items())


# Rosters that keep all rules
def people_of(genes, day):
    return genes[day * POSTS:(day + 1) * POSTS] if 0 <= day < DAYS else []


def new_roster(choose, remember=lambda day, today: None):
    """Fills the days one after the other; `choose` picks one of the people who may take the post"""
    genes = []
    for day in range(DAYS):
        tired = people_of(genes, day - 1)
        ready = [person for person in PEOPLE if day not in ABSENT[person] and person not in tired]
        today = [choose(day, [person for person in team if person in ready]) for team in TEAMS]
        if not SENIOR & set(today):
            senior = choose(day, [person for person in ready if person in SENIOR])
            today[STAFF[senior][1]] = senior
        for _ in range(GATES):
            today.append(choose(day, [person for person in ready if person not in today]))
        remember(day, today)
        genes += today
    return genes


def random_roster():
    return new_roster(lambda day, free: random.choice(free))


def greedy_roster():
    """Every post goes to the person with the smallest load so far; the leading duties are forgotten"""
    load = {kind: [0] * len(STAFF) for kind in ("religious", "public", "weekend", "both")}
    special = (("weekend", WEEKEND), ("public", PUBLIC), ("religious", RELIGIOUS))

    def choose(day, free):
        kinds = [load[kind] for kind, days in special if day in days]
        return min(free, key=lambda person: (
            10 * sum(count[person] for count in kinds) + load["both"][person] / 2 + random.random() * 0.5))

    def remember(day, today):
        for person in today:
            load["both"][person] += 1 + POINTS[day]  # duties and points
            for kind, days in special:
                load[kind][person] += day in days

    return new_roster(choose, remember)


# The moves: they keep all rules, and the GA and hill climbing share them
def candidates(genes, day, post):
    """The people who may take this post on this day"""
    busy = {person for near in (day - 1, day, day + 1) for person in people_of(genes, near)}
    return [person for person in (TEAMS[post] if post < BUILDINGS else PEOPLE)
            if person not in busy and day not in ABSENT[person]]


def allowed(genes, day):
    today = people_of(genes, day)
    near = people_of(genes, day - 1) + people_of(genes, day + 1)
    return (len(set(today)) == POSTS and not set(today) & set(near) and SENIOR & set(today[:BUILDINGS])
            and not any(day in ABSENT[person] for person in today))


def change(genes, new):
    """Writes the new people into their places, and takes them back if a rule breaks"""
    old = {place: genes[place] for place in new}
    for place, person in new.items():
        genes[place] = person
    if not all(allowed(genes, place // POSTS) for place in new):
        for place, person in old.items():
            genes[place] = person


def random_post():
    return random.randrange(BUILDINGS) if random.random() < 0.7 else BUILDINGS + random.randrange(GATES)


def replace(genes):
    """Gives a random duty to a random allowed person"""
    day, post = random.randrange(DAYS), random_post()
    free = candidates(genes, day, post)
    if free:
        change(genes, {day * POSTS + post: random.choice(free)})


def swap(genes):
    """Swaps the people of the same kind of post on two days, so nobody gets more duties"""
    one, other = random.sample(range(DAYS), 2)
    first = second = random_post()
    if first >= BUILDINGS:
        second = BUILDINGS + random.randrange(GATES)
    one, other = one * POSTS + first, other * POSTS + second
    change(genes, {one: genes[other], other: genes[one]})


def balance(genes):
    """Takes a duty of one kind from one of the busiest people, and gives it to one of the least busy"""
    days = sorted(random.choice((range(DAYS), WEEKEND, PUBLIC, RELIGIOUS)))
    duties = [0] * len(STAFF)
    for day in days:
        for person in people_of(genes, day):
            duties[person] += 1
    giver = random.choice([person for person in PEOPLE if duties[person] == max(duties)])
    place = random.choice([day * POSTS + post for day in days for post in range(POSTS)
                           if genes[day * POSTS + post] == giver])
    free = [person for person in candidates(genes, place // POSTS, place % POSTS)
            if duties[person] < duties[giver] - 1]
    if free:
        fewest = min(duties[person] for person in free)
        change(genes, {place: random.choice([person for person in free if duties[person] == fewest])})


# The methods; each of them makes the same number of rosters
def hill_climbing(seed, evaluations=EVALUATIONS):
    """Starts with a greedy roster, and keeps every change that is not worse"""
    random.seed(seed)
    best = greedy_roster()
    best_cost = cost(best)
    for _ in range(evaluations - 1):
        neighbour = best[:]
        random.choices((replace, swap, balance), (1, 4, 1))[0](neighbour)
        new_cost = cost(neighbour)
        if new_cost <= best_cost:
            best, best_cost = neighbour, new_cost
    return best_cost


def repair(genes, day):
    """Replaces everybody who also works on a neighbouring day; returns False if that is not possible"""
    for post in range(POSTS):
        place = day * POSTS + post
        if genes[place] in people_of(genes, day - 1) + people_of(genes, day + 1):
            free = candidates(genes, day, post)
            if not free:
                return False
            genes[place] = random.choice(free)
    return bool(SENIOR & set(people_of(genes, day)[:BUILDINGS]))


def swap_days(genome, **args):
    """The days between two cuts come from the other parent, and the days at the cuts are repaired"""
    first, last = sorted(random.sample(range(1, DAYS), 2))
    block = slice(first * POSTS, last * POSTS)
    children = []
    for one, other in ((args["mom"], args["dad"]), (args["dad"], args["mom"]))[:args["count"]]:
        child = one.clone()
        child.resetStats()
        child.genomeList[block] = other.genomeList[block]
        if not (repair(child.genomeList, first) and repair(child.genomeList, last)):
            child.genomeList = one.genomeList[:]
        children.append(child)
    return (*children, None)[:2]


def ga(seed, evaluations=EVALUATIONS, greedy_share=0.2, moves=(replace, balance)):
    def initialize(genome, **args):
        genome.genomeList = greedy_roster() if random.random() < greedy_share else random_roster()

    def mutate(genome, **args):
        count = random.randint(1, 2)
        for _ in range(count):
            random.choice(moves)(genome.genomeList)
        return count

    genome = G1DList(DAYS * POSTS)
    genome.initializator.set(initialize)
    genome.evaluator.set(lambda chromosome: cost(chromosome.genomeList))
    genome.crossover.set(swap_days)
    genome.mutator.set(mutate)

    engine = GSimpleGA.GSimpleGA(genome, seed=seed)
    engine.setMinimax(Consts.minimaxType["minimize"])
    engine.setPopulationSize(POPULATION)
    engine.setGenerations(evaluations // POPULATION - 1)  # the first population is evaluated too
    engine.setCrossoverRate(0.6)
    engine.setElitismReplacement(2)
    engine.selector.set(SelectorTournament)
    engine.setSortType(Consts.sortType["raw"])
    engine.evolve(freq_stats=0)
    return engine.bestIndividual().score


def random_cost(seed):
    random.seed(seed)
    return cost(random_roster())


def greedy_cost(seed):
    random.seed(seed)
    return cost(greedy_roster())


METHODS = {"random": random_cost, "greedy": greedy_cost, "hill climbing": hill_climbing, "GA": ga}


def compare(methods=tuple(METHODS), seeds=SEEDS, workers=None):
    """Returns the cost of every run for every method"""
    return {method: list(run_parallel(METHODS[method], [(seed,) for seed in seeds], workers=workers))
            for method in methods}


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    shown = [method for method in results if method != "random"]
    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    axes.boxplot([results[method] for method in shown], widths=0.5)
    for place, method in enumerate(shown, start=1):
        size = len(results[method])
        axes.plot([place + 0.3 + 0.12 * index / size for index in range(size)], results[method], ".", color="grey")
    axes.set_xticks(range(1, len(shown) + 1), shown)
    axes.axhline(OPTIMUM, color="grey", linestyle=":")
    axes.text(0.55, OPTIMUM + 0.15, "optimum", color="grey")
    axes.set_ylabel("cost of the roster")
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = compare()
    for name, costs in comparison.items():
        print("%-13s mean %6.2f, best %6.2f, worst %6.2f" % (name, mean(costs), min(costs), max(costs)))
    test = mann_whitney_u(comparison["hill climbing"], comparison["GA"])
    print("hill climbing against GA: p = %.3f, A12 = %.2f" % (
        test.pvalue, vargha_delaney_a12(comparison["GA"], comparison["hill climbing"])))
    try:
        draw(comparison, "a_year_of_rosters.png")
        print("The picture is in a_year_of_rosters.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
