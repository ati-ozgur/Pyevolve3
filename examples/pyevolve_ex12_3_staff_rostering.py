"""Staff rostering: who stands guard on which day?

An institution has four buildings with a team of 10 people each, and two gates.
Every day in November needs 6 guards: one in each building, from its own team, and two at the gates, from any team.
That makes 180 duties for 40 people.
All names are invented.

**The rules.**

- *Hard* rules must hold: every post has one person, a building guard belongs to the building, and nobody has two posts on one day.
- *Soft* rules make a roster good: equal numbers of weekend duties, equal numbers of duties, and no duty on two days running.

The cost puts all rules together, and lower is better:

cost = 1000 x broken hard rules + 10 x spread of the weekend duties + 5 x spread of all duties + 2 x duties on two days running

The *spread* is the standard deviation: 0 means that all people have the same number.
180 duties cannot be shared equally by 40 people, so the best possible cost is not 0 but 7.27.

**Two genomes for the same problem.**

- **List:** one gene per post and day, and **one gene means** the person who stands there.
  The crossover takes whole days from the other parent, and the mutation gives a duty to another *allowed* person.
  So no operator ever breaks a hard rule.
- **Table:** one row per person and one column per day, and **one gene means** the post of this person on this day, or 0 for a free day.
  This looks natural, and the library has operators for it (`G2DList`).

Both start with the same legal random rosters, and use the same cost and 6,000 evaluations.

![Left: the cost with both genomes; right: a roster with the best possible cost](/imgs/ex12_3_staff_rostering.png)

**What to look for.**
The numbers are averages of 30 runs.

| Genome and operators | First generation | 2,000 rosters | 6,000 rosters | Runs with the optimum |
|---|---|---|---|---|
| table, uniform crossover | 52.66 | 52.65 | 52.56 | 0 of 30 |
| table, cut between days | 52.66 | 47.78 | 47.78 | 0 of 30 |
| list, replace | 52.66 | 13.14 | 8.17 | 0 of 30 |
| list, replace and balance | 52.66 | 7.73 | 7.27 | 30 of 30 |

- The table hardly improves: a single change of one cell always breaks a hard rule (exercise 1), and the crossover of cells does it too.
  The GA spends its time on rosters that are not allowed.
- The best GA has two moves: *replace* gives a duty to a random allowed person, and *balance* takes it from one of the busiest people and gives it to one of the least busy.
  Knowledge about the problem makes the difference, here it is in the operator.
- And now the surprise: a *greedy* rule, which gives every duty to the person with the fewest duties so far, finds the optimum at once.
  So this problem does not need a GA.
  Always try the simple rule first, and then read exercise 3 and lesson 12.5.

**Where this example comes from.**
It is a project of Atilla Özgür, Furkan Korkmaz and Kahraman Berkay, who wrote it together (Apache License 2.0).
An article about it is in preparation.

**Exercises** ([solutions](/examples/12_constraints/ex12_solutions.md)):

1. Take a legal table and change one cell.
   Why is at least one hard rule broken now, whatever you change?
2. Give the table a better mutation: take a person who works on a day, and give the post to an allowed person who is free on that day.
   Use it with the cut between days.
   Is the table still worse than the list with *replace*?
3. Add a rule: a duty two days after another one costs 2 points too.
   Compare the greedy rule and the best GA, and change nothing but the cost.
"""  # noqa: E501
import random
from statistics import mean, pstdev

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverG2DList import G2DListCrossoverSingleVPoint, G2DListCrossoverUniform
from pyevolve.perturbations.MutatorG2DList import G2DListMutatorIntegerRange
from pyevolve.planning import run_parallel
from pyevolve.representations.G1DList import G1DList
from pyevolve.representations.G2DList import G2DList
from pyevolve.selections.Selectors import SelectorTournament

STAFF = [  # name, building, years of service
    ("Sadiye Sakarya", 1, 9),
    ("Dündaralp Çorlu", 1, 7),
    ("Aliihsan Kısakürek", 1, 18),
    ("Satrettin Ergül", 2, 4),
    ("Oganer Akdeniz", 0, 25),
    ("Muhammet Tevetoğlu", 1, 28),
    ("Eşref Eraslan", 3, 14),
    ("Şüküfe Sezgin", 2, 18),
    ("Değmeer Türk", 3, 26),
    ("Temime Gül", 0, 9),
    ("Hasgül Ertaş", 2, 26),
    ("Cangür Duran", 0, 21),
    ("Mübetcel Demir", 1, 2),
    ("Şavki İhsanoğlu", 3, 20),
    ("Andiç Durmuş", 3, 28),
    ("Altuğ Arslan", 0, 15),
    ("Cindoruk Karadeniz", 1, 28),
    ("Mestur Şener", 2, 7),
    ("Nafii Mansız", 0, 12),
    ("Feden Akgündüz", 3, 29),
    ("Nazlihan Bilge", 0, 8),
    ("Almus Arsoy", 1, 15),
    ("Kefser Durdu", 0, 3),
    ("Korkmazalp Akar", 2, 14),
    ("Ünal Demirel", 2, 17),
    ("Selmin Erdoğan", 0, 4),
    ("Zöhrehan Ülker", 3, 18),
    ("Şahat Bilgin", 3, 8),
    ("Mihin Öcalan", 0, 4),
    ("Aykut Aslan", 3, 2),
    ("Mukbile Aksu", 2, 30),
    ("Sayın Bilir", 3, 6),
    ("Abid Sezer", 1, 22),
    ("Gümüştekin Tarhan", 2, 10),
    ("Zerafet Şensoy", 1, 4),
    ("Şefi Yüksel", 2, 22),
    ("Uraltay Hayrioğlu", 0, 29),
    ("Görgünay Yorulmaz", 1, 18),
    ("Melihcan Alemdar", 2, 26),
    ("Ulu Gülen", 3, 12),
]
PEOPLE = range(len(STAFF))
BUILDINGS, GATES, DAYS = 4, 2, 30
POSTS = BUILDINGS + GATES
TEAMS = [[person for person in PEOPLE if STAFF[person][1] == building] for building in range(BUILDINGS)]
WEEKEND = [day % 7 in (0, 6) for day in range(DAYS)]  # November 2026 starts on a Sunday
OPTIMUM = 7.269696
POPULATION = 40
EVALUATIONS = 6000
SEEDS = range(1, 31)


# The fitness function: a roster is a list of days, and a day is a list of pairs (post, person)
def measure(days):
    """Returns broken rules, the spread of the weekend duties, the spread of all duties, and duties on two days running"""  # noqa: E501
    broken = tired = 0
    duties, weekends = [0] * len(STAFF), [0] * len(STAFF)
    yesterday = set()
    for day, pairs in enumerate(days):
        posts = [post for post, _ in pairs]
        today = {person for _, person in pairs}
        broken += sum(abs(posts.count(post) - 1) for post in range(POSTS))  # one person per post
        broken += sum(post < BUILDINGS and STAFF[person][1] != post for post, person in pairs)  # own building
        broken += len(pairs) - len(today)  # one post per person
        for _, person in pairs:
            duties[person] += 1
            weekends[person] += WEEKEND[day]
        tired += len(today & yesterday)
        yesterday = today
    return broken, pstdev(weekends), pstdev(duties), tired


def cost(days):
    broken, weekends, duties, tired = measure(days)
    return 1000 * broken + 10 * weekends + 5 * duties + 2 * tired


# Genome 1: a list with one gene per post and day, and the gene is a person
def days_of_list(genes):
    return [list(enumerate(genes[start:start + POSTS])) for start in range(0, len(genes), POSTS)]


def candidates(today, post):
    """The people who may take this post and have no other one today"""
    return [person for person in (TEAMS[post] if post < BUILDINGS else PEOPLE) if person not in today]


def random_roster(choose=None):
    """Fills every post with a random allowed person, or with the one that `choose` picks"""
    genes = []
    for day in range(DAYS):
        today = []
        for post in range(POSTS):
            free = candidates(today, post)
            today.append(choose(day, free) if choose else random.choice(free))
        genes += today
        if choose:
            choose.remember(day, today)
    return genes


class Greedy:
    """Picks the person with the fewest duties; weekends and a duty yesterday count more"""
    def __init__(self):
        self.duties, self.weekends = [0] * len(STAFF), [0] * len(STAFF)
        self.last = [-10] * len(STAFF)

    def __call__(self, day, free):
        return min(free, key=lambda person: (
            100 * (self.last[person] == day - 1) + 10 * self.weekends[person] * WEEKEND[day]
            + self.duties[person] + random.random() * 0.5))

    def remember(self, day, today):
        for person in today:
            self.duties[person] += 1
            self.weekends[person] += WEEKEND[day]
            self.last[person] = day


def swap_days(genome, **args):
    """Crossover: the days between two cuts come from the other parent, and no day is cut"""
    first, last = sorted(random.sample(range(1, DAYS), 2))
    block = slice(first * POSTS, last * POSTS)
    children = []
    for one, other in ((args["mom"], args["dad"]), (args["dad"], args["mom"]))[:args["count"]]:
        child = one.clone()
        child.resetStats()
        child.genomeList[block] = other.genomeList[block]
        children.append(child)
    return (*children, None)[:2]


def replace(genes):
    """A move: gives a random duty to a random allowed person"""
    day, post = random.randrange(DAYS), random.randrange(POSTS)
    place = day * POSTS
    genes[place + post] = random.choice(candidates(genes[place:place + POSTS], post))


def balance(genes):
    """A move: takes a duty from one of the busiest people, and gives it to one of the least busy"""
    days = random.choice((range(DAYS), [day for day in range(DAYS) if WEEKEND[day]]))
    places = [day * POSTS + post for day in days for post in range(POSTS)]
    duties = [0] * len(STAFF)
    for place in places:
        duties[genes[place]] += 1
    giver = random.choice([person for person in PEOPLE if duties[person] == max(duties)])
    place = random.choice([place for place in places if genes[place] == giver])
    start = place - place % POSTS
    free = [person for person in candidates(genes[start:start + POSTS], place % POSTS)
            if duties[person] < duties[giver] - 1]
    if free:
        fewest = min(duties[person] for person in free)
        genes[place] = random.choice([person for person in free if duties[person] == fewest])


def move(moves):
    """Returns a mutator that makes one or two of the moves"""
    def mutate(genome, **args):
        count = random.randint(1, 2)
        for _ in range(count):
            random.choice(moves)(genome.genomeList)
        return count
    return mutate


def list_genome(moves, start=random_roster):
    def initialize(genome, **args):
        genome.genomeList = start()

    genome = G1DList(DAYS * POSTS)
    genome.initializator.set(initialize)
    genome.evaluator.set(lambda chromosome: cost(days_of_list(chromosome.genomeList)))
    genome.crossover.set(swap_days)
    genome.mutator.set(move(moves))
    return genome


# Genome 2: a table with one row per person and one column per day; 0 = free, 1 to 6 = the post
def days_of_table(table):
    return [[(row[day] - 1, person) for person, row in enumerate(table) if row[day]] for day in range(DAYS)]


def table_genome(crossover):
    """The operators of the library; the first tables hold random rosters, so both genomes start equally good"""
    def initialize(genome, **args):
        genome.genomeList = [[0] * DAYS for _ in STAFF]
        for place, person in enumerate(random_roster()):
            genome.genomeList[person][place // POSTS] = place % POSTS + 1

    genome = G2DList(len(STAFF), DAYS)
    genome.setParams(rangemin=0, rangemax=POSTS)
    genome.initializator.set(initialize)
    genome.evaluator.set(lambda chromosome: cost(days_of_table(chromosome.genomeList)))
    genome.crossover.set(crossover)
    genome.mutator.set(G2DListMutatorIntegerRange)
    return genome


METHODS = {
    "table, uniform crossover": lambda: table_genome(G2DListCrossoverUniform),
    "table, cut between days": lambda: table_genome(G2DListCrossoverSingleVPoint),
    "list, replace": lambda: list_genome([replace]),
    "list, replace and balance": lambda: list_genome([replace, balance]),
}


def run(seed, method):
    """Returns the cost of the best roster in every generation"""
    genome = METHODS[method]()
    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(POPULATION)
    ga.setGenerations(EVALUATIONS // POPULATION - 1)  # the first population is evaluated too
    if method.startswith("table"):
        ga.setGenomeMutationCount(1)
    ga.setCrossoverRate(0.6)
    ga.setElitismReplacement(2)
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    costs = []
    ga.stepCallback.set(lambda engine: costs.append(engine.bestIndividual().score))
    ga.evolve(freq_stats=0)
    return costs + [ga.bestIndividual().score]


def greedy(seed):
    random.seed(seed)
    return random_roster(Greedy())


def compare(workers=None):
    """Returns all runs for every method"""
    tasks = [(seed, method) for method in METHODS for seed in SEEDS]
    runs = list(run_parallel(run, tasks, workers=workers))
    size = len(SEEDS)
    return {method: runs[index * size:(index + 1) * size] for index, method in enumerate(METHODS)}


def draw(results, roster, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap

    figure, (left, right) = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained")
    for method, runs in results.items():
        evaluations = [POPULATION * (generation + 1) for generation in range(len(runs[0]))]
        left.plot(evaluations, [mean(costs) for costs in zip(*runs)], label=method)
    left.axhline(OPTIMUM, color="grey", linestyle=":", label="optimum = greedy")
    left.set_yscale("log")
    left.set_yticks([7, 10, 20, 50], ["7", "10", "20", "50"])
    left.minorticks_off()
    left.set_xlabel("evaluated rosters")
    left.set_ylabel("cost (log scale)")
    left.legend()

    rows = sorted(PEOPLE, key=lambda person: STAFF[person][1])  # one team after the other
    table = [[0] * DAYS for _ in rows]
    for day, pairs in enumerate(roster):
        for post, person in pairs:
            table[rows.index(person)][day] = 1 if post < BUILDINGS else 2
    right.imshow(table, cmap=ListedColormap(["white", "tab:blue", "tab:orange"]), aspect="auto", interpolation="none")
    for day in range(DAYS):
        if WEEKEND[day]:
            right.axvspan(day - 0.5, day + 0.5, color="grey", alpha=0.2)
    for building in range(1, BUILDINGS):
        right.axhline(10 * building - 0.5, color="grey", linewidth=0.8)
    right.set_xticks(range(0, DAYS, 7), range(1, DAYS + 1, 7))
    right.set_yticks([10 * building + 4.5 for building in range(BUILDINGS)],
                     ["building %d" % (building + 1) for building in range(BUILDINGS)])
    right.set_xlabel("day (grey: weekend); blue: own building, orange: gate")
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = compare()
    for name, runs in comparison.items():
        last = [costs[-1] for costs in runs]
        print("%-25s first generation %5.2f, 2000 rosters %5.2f, at the end %5.2f, optimum in %2d of %d runs" % (
            name, mean(costs[0] for costs in runs), mean(costs[2000 // POPULATION - 1] for costs in runs), mean(last),
            sum(number < OPTIMUM + 0.00001 for number in last), len(last)))
    best_roster = days_of_list(greedy(1))
    print("greedy: cost %.6f, broken rules %d, spread of weekends %.3f, spread of duties %.3f, tired %d" % (
        cost(best_roster), *measure(best_roster)))
    try:
        draw(comparison, best_roster, "staff_rostering.png")
        print("The picture is in staff_rostering.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
