"""Solutions of the exercises of chapter 6, selection.

**6.1, exercise 1: another best score.**
Only the roulette wheel changes: the best one gets 18.0% with the score 9.5 and 95.5% with the score 1000.
Linear ranking (15.2%) and the tournaments (19.0% and 41.5%) stay exactly the same, because the best one is still the best one.
So with the roulette wheel, one very good individual can take over the population at once.

**6.1, exercise 2: a tournament of 3.**
The best one wins whenever it is in the pool.
It is missing with a chance of 0.9 x 0.9 x 0.9 = 72.9%, so it wins 27.1% of the tournaments.
The worst one wins only if it is drawn three times: 0.1 x 0.1 x 0.1 = 0.1%.

**6.1, exercise 3: always the best.**
The best one is chosen 100% of the time, so both parents are the same individual.
Crossover of two equal parents gives the same child again, so only mutation can find something new.
This is hill climbing with a population, and lesson 6.3 shows how it does.

**6.1, exercise 4: the other tournament.**
`GTournamentSelector` fills its pool with the roulette wheel, so good individuals have an advantage twice.
With a pool of 2, the best one is chosen 63.6% of the time instead of 19.0%.
Books mean the other one, `GTournamentSelectorAlternative`, which fills the pool at random.
Write in your article which one you used.

**6.2, exercise 1: the estimate.**
It gives 8.8, 5.6 and 3.8 generations for tournaments of 2, 3 and 5, and we count 10.0, 6.4 and 4.6.
It is about one generation too short, but it shows the right trend: twice the pressure is not half the time.

**6.2, exercise 2: a large population.**
No: a tournament of 2 needs 13.5 generations instead of 10.0, and a tournament of 5 needs 6.1 instead of 4.6.
The copies multiply in every generation, so the time grows only with the logarithm of the population size.
A larger population therefore does not protect you for long against too much pressure.

**6.2, exercise 3: without elitism.**
In the first generations there are only a few copies of the best one, and sometimes nobody chooses them.
Linear ranking loses the best one in 12 of 30 runs, a tournament of 2 in 3, a tournament of 3 in 1 and a tournament of 5 in none.
Weak selection needs elitism more than strong selection does.

**6.3, exercise 1: a short run.**
For 50 generations, the tournament of 5 is the best one (12969, and 14098 for a tournament of 3).
After 500 generations the tournament of 3 is a little better (9050 and 9235).
Little time needs more exploitation, and much time allows more exploration.

**6.3, exercise 2: more mutation.**
Now strong selection is no problem any more: a tournament of 20 ends with 8252, as good as a tournament of 3 with 8274, and it is the fastest one.
Even "always the best" ends with 8450 instead of 11652.
Weak selection does not improve: linear ranking ends with 15034, and with 14738 before.
Mutation explores and selection exploits, so the best pressure depends on the mutation rate.
Never tune one of them alone.

**6.3, exercise 3: one run each.**
A single run can be lucky.
The 30 runs of the tournament of 3 end between 8504 and 9723, and those of the tournament of 5 between 8337 and 10514.
So one run each can show any of the two as the better one.
Use many seeds and a statistical test (chapter 10).
"""  # noqa: E501
from math import log
from statistics import mean

import pyevolve_ex06_1_who_gets_chosen as choice
import pyevolve_ex06_2_takeover_time as takeover
import pyevolve_ex06_3_selectors_compared as berlin

from pyevolve.planning import run_parallel
from pyevolve.selections.Selectors import GRankBestSelector, GTournamentSelector, GTournamentSelectorAlternative


def who_gets_chosen():
    for best in (9.5, 1000):
        results = choice.compare([best] + choice.SCORES[1:])
        print("6.1, 1 best score %6.1f: %s" % (best, ", ".join(
            "%s %.1f%%" % (name, counted[0]) for name, (counted, _) in results.items())))
    computed = choice.tournament_chances(choice.SCORES, 3)
    counted = choice.count_choices(GTournamentSelectorAlternative, tournamentPool=3)
    print("6.1, 2 tournament of 3, best one: computed %.1f%%, counted %.1f%%; worst one: computed %.1f%%" % (
        computed[0], counted[0], computed[-1]))
    print("6.1, 3 always the best: %.0f%%" % choice.count_choices(GRankBestSelector)[0])
    for pool in (2, 5):
        print("6.1, 4 GTournamentSelector, pool of %d, best one: %.1f%%" % (
            pool, choice.count_choices(GTournamentSelector, tournamentPool=pool)[0]))


def estimate(pool, size):
    """The takeover time of a tournament (Goldberg and Deb 1991)"""
    return (log(size) + log(log(size))) / log(pool)


def takeover_time():
    tournaments = {name: setting for name, setting in takeover.SELECTORS.items() if "tournament" in name}
    for size in (100, 1000):
        for name, (times, _, _) in takeover.compare(tournaments, size=size, generations=40).items():
            pool = tournaments[name][1]["tournamentPool"]
            print("6.2, 1 and 2: %4d individuals, %s: estimate %4.1f, counted %4.1f" % (
                size, name, estimate(pool, size), mean(times)))
    for name, (selector, params) in takeover.SELECTORS.items():
        runs = [takeover.run(seed, selector, params, elitism=False) for seed in takeover.SEEDS]
        print("6.2, 3 %-15s loses the best one in %2d of %d runs" % (
            name, sum(copies[-1] == 0 for copies, _ in runs), len(runs)))


def selectors_compared():
    for rate in (0.02, 0.2):
        print("6.3, 1 and 2: mutation rate %.2f" % rate)
        berlin.report(berlin.compare(mutation_rate=rate))
    for name in ("tournament of 3", "tournament of 5"):
        ends = [lengths[-1] for lengths, _ in run_parallel(berlin.run, [(name, seed) for seed in berlin.SEEDS])]
        print("6.3, 3 %s: the 30 runs end between %d and %d" % (name, min(ends), max(ends)))


def run_main():
    who_gets_chosen()
    takeover_time()
    selectors_compared()


if __name__ == "__main__":
    run_main()
