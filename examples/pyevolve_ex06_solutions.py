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
"""  # noqa: E501
import pyevolve_ex06_1_who_gets_chosen as choice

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


def run_main():
    who_gets_chosen()


if __name__ == "__main__":
    run_main()
