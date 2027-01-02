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
| distance (number) | small step (number) | 5 of 5, after 413 generations | 0 |
| distance (number) | random letter (symbol) | 0 of 5 | 21 |
| right or wrong (symbol) | small step (number) | 0 of 5 | 21 |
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


**4.4, exercise 1: one trip, many genomes.**
20 genomes describe the same trip: it can start in each of the 10 cities, and go in both directions.
See `same_tour`.
Such a representation is *redundant*: two parents can be the same trip and look completely different.

**4.4, exercise 2: more cities.**
15 cities have about 44 billion tours, which take 12 hours.
20 cities have about 6 * 10^16 tours, which take about 1,900 years.

**4.4, exercise 3: the nearest city first.**
The result depends on the first city: from Kayseri or Samsun the rule finds the best tour, and from İzmir it needs 3775 km, 23% more.
So try every first city, and use the best result as the baseline for your GA.

**4.4, exercise 4: a normal crossover.**
Only 3% of the children are valid; the others visit one city twice and miss another.
Chapter 13 shows crossovers that always give valid tours.

**4.5, exercise 1: one dimension.**
It makes no difference, 47 generations in both cases: every pixel counts for itself, and the uniform crossover does not care about neighbours.
The 2D genome is easier to read, and it allows crossovers that cut along rows or columns.

**4.5, exercise 2: one cut.**
The GA needs about 99 instead of 47 generations.
One cut gives only 11 ways to combine two pictures, while the uniform crossover mixes all pixels freely.
This is good here because no pixel depends on another one; chapter 7 shows a problem where it is not.

**4.5, exercise 3: symmetry.**
Every run draws another symmetric pattern, because very many pictures have the best score.
Nobody gave the GA a picture to copy: the score only says what is good, not what the answer is.
Real problems are like this.


**4.6, exercise 1: the most expensive part first.**
This PC has only 49 points: the best processor takes more than half of the money, and then the small graphics card slows down every game.
With the graphics card first it has 84 points, still less than the 90 points of the GA.
The genes depend on each other, so choosing them one after the other does not work.

**4.6, exercise 2: other budgets.**
400 euros is the most difficult: the GA finds the best PC in 14 of 30 runs, and sometimes no PC that it can pay at all.
Only 25 of the 4,800 PCs are cheap enough, so nearly all scores are 0, as with the small bag of the thief.

**4.6, exercise 3: swapping genes.**
Nearly every swap puts a part in the wrong place, e.g. a disk where the processor should be.
Such a genome has no meaning: the operators must know what a gene means.


**4.7, exercise 1: 7 and 8.**
In binary 0111 and 1000: all four bits change.
In Gray code 0100 and 1100: one bit changes.

**4.7, exercise 2: other secret numbers.**

| Secret number | Binary | Gray | Real |
|---|---|---|---|
| 512 | 2 of 30 | 20 of 30 | 28 of 30 |
| 1023 | 24 of 30 | 13 of 30 | 29 of 30 |
| 300 | 2 of 30 | 16 of 30 | 27 of 30 |

1023 is 1111111111 in binary, so this is nearly OneMax and easy for the binary code, even easier than for Gray code.
A test problem whose answer is 0 or the largest number can make a bad coding look good.

**4.7, exercise 3: the step.**
The GA solves 1, 25, 28, 5 and 0 of 30 runs with steps of 1, 3, 10, 30 and 100.
Small steps do not get there in 100 generations, and large steps jump over the answer.
So the real coding is the best one only with a good step: a coding always comes with its mutation.

**4.8, exercise 1: a price for every feature.**
Only 13.3 features are left instead of 21.6, and the accuracy on the test data is the same: 99.06% and 99.04%.
So many of the 21.6 features do no harm and no good, and the GA keeps them by chance.
A small price removes them, and a smaller model is faster and easier to explain.

**4.8, exercise 2: little validation data.**
The validation result looks better (99.83%), but the test result is worse: 98.33%.
This is even less than equal votes with all features (98.46%).
With 100 connections, one right answer more counts a whole percent, so the GA finds genomes that fit exactly these connections.
More validation data makes the score honest, but every evaluation takes longer.

**4.8, exercise 3: your own data.**
It loses the honest answer.
The test data has then helped to choose the model, so its result is too good, like the validation result here.
Nobody can tell you any more how the model works on new data.
"""  # noqa: E501
import random
from functools import partial
from math import factorial
from statistics import mean
from unittest.mock import patch

import pyevolve_ex04_1_thief_in_the_shop as thief
import pyevolve_ex04_2_text_matching as matching
import pyevolve_ex04_3_deepest_point as lake
import pyevolve_ex04_4_tour as trip
import pyevolve_ex04_5_smiley as smiley
import pyevolve_ex04_6_pc as computer
import pyevolve_ex04_7_three_codings as dials

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverBinary import G1DBinaryStringXUniform, G2DBinaryStringXSingleHPoint
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorIntegerGaussian, G1DListMutatorIntegerRange
from pyevolve.planning import run_parallel
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import SelectorTournament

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


def same_tour(tour):
    """Returns the same text for all genomes of one round trip: start in city 0, and go to the smaller neighbour first"""  # noqa: E501
    start = list(tour).index(0)
    tour = list(tour[start:]) + list(tour[:start])
    return tour if tour[1] < tour[-1] else tour[:1] + tour[:0:-1]


def nearest_city_first(start):
    """Always drives to the nearest city that is still missing"""
    tour = [start]
    while len(tour) < len(trip.CITIES):
        missing = [city for city in range(len(trip.CITIES)) if city not in tour]
        tour.append(min(missing, key=lambda city: trip.KM[tour[-1]][city]))
    return tour


def share_of_valid_children(pairs=10000):
    """One-point crossover of two random tours: in how many children is every city there once?"""
    random.seed(1)
    cities = range(len(trip.CITIES))
    valid = 0
    for _ in range(pairs):
        mom, dad = (random.sample(cities, len(cities)) for _ in range(2))
        cut = random.randint(1, len(cities) - 1)
        valid += len(set(mom[:cut] + dad[cut:])) == len(cities)
    return valid / pairs


def tour():
    print("4.4, 1 the GA finds: %s" % trip.describe(trip.run(seed=1)))
    print("4.4, 1 the same as:  %s" % trip.describe(same_tour(trip.run(seed=1))))
    for cities in (10, 15, 20):
        print("4.4, 2 %d cities: %d tours" % (cities, factorial(cities - 1) // 2))
    for start, city in enumerate(trip.CITIES):
        print("4.4, 3 nearest city first, from %-10s %4.0f km" % (city[0], trip.length(nearest_city_first(start))))
    print("4.4, 4 valid children of a one-point crossover: %.0f%%" % (100 * share_of_valid_children()))


def mirror_pixels(genome):
    """Counts the pixels of the left half that are the same as their mirror image"""
    size = smiley.SIZE
    return sum(genome[i][j] == genome[i][size - 1 - j] for i in range(size) for j in range(size // 2))


def smiley_in_one_dimension(seed):
    """Returns the generations that the GA needs with a 1D genome"""
    target = sum(smiley.TARGET, [])
    genome = G1DBinaryString(smiley.PIXELS)
    genome.evaluator.set(lambda bits: sum(bit == pixel for bit, pixel in zip(bits, target)))
    genome.crossover.set(G1DBinaryStringXUniform)
    genome.setParams(bestrawscore=smiley.PIXELS)
    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(80)
    ga.setGenerations(300)
    ga.setGeneMutationRate(0.005)
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    ga.terminationCriteria.set(GSimpleGA.RawScoreCriteria)
    ga.evolve(freq_stats=0)
    return ga.getCurrentGeneration()


def draw_smiley(seeds=range(1, 11)):
    print("4.5    2D, uniform crossover: %3.0f generations" % mean(smiley.run(seed)[0] for seed in seeds))
    print("4.5, 1 1D, uniform crossover: %3.0f generations" % mean(map(smiley_in_one_dimension, seeds)))
    print("4.5, 2 2D, cut at one row:    %3.0f generations" % mean(
        smiley.run(seed, crossover=G2DBinaryStringXSingleHPoint)[0] for seed in seeds))
    for seed in (1, 2):
        _, best = smiley.run(seed, evaluator=mirror_pixels, best=smiley.PIXELS // 2)
        print("4.5, 3 symmetric, seed %d:\n%s" % (seed, smiley.text(best)))


def most_expensive_first(order):
    """Starts with the cheapest parts, and then buys the most expensive one that the budget allows, in this order"""
    chosen = {name: min(parts, key=lambda part: part[1]) for name, parts in computer.PARTS.items()}
    for name in order:
        for part in sorted(computer.PARTS[name], key=lambda part: part[1], reverse=True):
            if computer.price({**chosen, name: part}.values()) <= computer.BUDGET:
                chosen[name] = part
                break
    return list(chosen.values())


def try_budget(budget):
    """Returns the best score, in how many runs the GA finds it, and its worst result"""
    with patch.object(computer, "BUDGET", budget):
        best = max(map(computer.score, computer.all_pcs()))
        scores = [computer.score(computer.run(seed)) for seed in computer.SEEDS]
    return best, scores.count(best), min(scores)


def build_pc():
    names = list(computer.PARTS)
    print("4.6, 1 processor first: %s" % computer.describe(most_expensive_first(names)))
    print("4.6, 1 graphics first:  %s" % computer.describe(most_expensive_first(sorted(names, key="graphics".__ne__))))
    for budget in (400, 700, 1000, 1300, 2300):
        print("4.6, 2 budget %4d: best %3d points, found in %2d of 30 runs, worst run %3d" % (
            (budget,) + try_budget(budget)))


def coding(seeds=dials.SEEDS):
    for number in (7, 8):
        print("4.7, 1 %d is %s in binary and %s in Gray code" % (
            number, dials.to_binary(number)[-4:], dials.to_gray(number)[-4:]))
    for secret in (1023, 300):
        print("4.7, 2 secret number %d" % secret)
        dials.report(dials.compare(secret), secret)
    for step in (1, 3, 10, 30, 100):
        runs = [dials.run(seed, partial(dials.real_genome, step))[0] for seed in seeds]
        errors = [dials.error(run, dials.SECRET) for run in runs]
        print("4.7, 3 step %3d: solved in %2d of %d runs, average error %4.1f" % (
            step, errors.count(0), len(errors), mean(errors)))


def select_features(seed, training, validation, test, price=0, rows=None):  # noqa: PLR0913
    """The GA of lesson 4.8 with a price per feature, or with fewer validation connections"""
    import pyevolve_ex04_8_feature_selection as selection
    validation = [part[:rows] for part in validation]

    def score(genome):
        chosen, weights = selection.read(genome)
        return max(0, selection.accuracy(chosen, weights, training, validation) - price * len(chosen))

    with selection.threadpool_limits(1), selection.catch_warnings():
        selection.simplefilter("ignore")
        chosen, weights = selection.read(selection.ga(seed, score))
        return (len(chosen), selection.accuracy(chosen, weights, training, validation),
                selection.accuracy(chosen, weights, training, test))


def feature_selection(seeds=SEEDS):
    try:
        import pyevolve_ex04_8_feature_selection as selection
    except ImportError:
        print("4.8 needs scikit-learn")
        return
    features, attack, _ = selection.load()
    data = [(seed, *selection.split(features, attack, seed)) for seed in seeds]
    for title, settings in (("the lesson", (0, None)), ("1 price 0.05", (0.05, None)), ("2 100 rows", (0, 100))):
        results = run_parallel(select_features, [(*task, *settings) for task in data])
        print("4.8, %-12s %4.1f features, validation %.2f%%, test %.2f%%" % (title, *map(mean, zip(*results))))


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
    tour()
    draw_smiley()
    build_pc()
    coding()
    feature_selection()


if __name__ == "__main__":
    run_main()
