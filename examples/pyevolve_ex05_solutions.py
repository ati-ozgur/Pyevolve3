"""Solutions of the exercises of chapter 5, fitness.

**5.1, exercise 1: random boards.**
The GA makes 5,050 boards, and the best of 5,050 random boards has 1.4 attacks on average.
This is much better than the GA with the score "solved or not", which ends with 8.0: it does not even know which of its boards is the best one.
The GA with the good score ends with 0.2.
Only 92 of the 16,777,216 possible boards are solutions, so neither random boards nor the bad score will meet one in time.

**5.1, exercise 2: queens that nobody attacks.**
This is a good score too: it solves 17 of 30 runs, and the pairs solve 24.
With 200 seeds the two are closer, 126 and 140, so 30 runs are not enough to say which one is better (chapter 10).
What matters is that a board with fewer problems gets a better score.

**5.1, exercise 3: a permutation.**
Now both scores solve all 30 runs.
92 of only 40,320 permutations are solutions, so even "solved or not" meets one by luck.
It needs longer: its average board has less than 1 attack after 15 generations, and after 1 generation with the pairs.
With 20 queens luck is not enough any more: "solved or not" ends with 12.9 attacks, and the pairs with 2.5.
Neither of them solves it in 100 generations, but only the pairs come close.
So a good genome makes the problem smaller, and a good score shows the way.

**5.1, exercise 4: your own project.**
A good score gives partial credit: count the broken rules, the missing pieces or the distance to the goal.
Try it with two bad solutions by hand: if you can say which one is better, the score should say it too.

**5.2, exercise 1: fewer extra points.**
Only "no scaling" changes: it ends with 34.3 ones without extra points, with 27.3 for 100 and with 25.1 for 1000.
Linear scaling ends with 35.5 each time, because it looks at the distance to the average, which stays the same.

**5.2, exercise 2: tournament selection.**
They do not hurt at all: the GA ends with 49.1 ones with and without the extra points.
A tournament only asks which one is better, not how much better.
This is one reason why tournaments are so popular, and why the other lessons use them.

**5.2, exercise 3: more pressure.**
The GA ends with 35.5, 45.5 and 48.1 ones for 1.2, 1.5 and 2.
With 2, the best one gets 40% of the wheel and the worst one nothing: more exploitation and less exploration.
OneMax has no traps, so more pressure only helps here; chapter 6 shows when it does not.

**5.2, exercise 4: a fixed cost.**
It is the same as the extra points: the slices become equal, and the selection gets weaker.
Leave the fixed cost out of the score, or use scaling, ranking or a tournament.
"""  # noqa: E501
import random
from statistics import mean
from unittest.mock import patch

import pyevolve_ex05_1_problem_to_score as queens
import pyevolve_ex05_2_why_scaling as wheel

from pyevolve import Consts, Scaling
from pyevolve.perturbations.permutation import G1DListCrossoverOX, G1DListMutatorExchange
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import GTournamentSelectorAlternative


def best_random_board(seed, boards=queens.POPULATION * (queens.GENERATIONS + 1)):
    """Returns the attacks on the best of many random boards"""
    random.seed(seed)
    return min(queens.attacks([random.randrange(queens.QUEENS) for _ in range(queens.QUEENS)]) for _ in range(boards))


def free_queens(rows):
    """The number of queens that nobody attacks"""
    return sum(all(a == b or (rows[a] != rows[b] and abs(rows[a] - rows[b]) != abs(a - b))
                   for b in range(queens.QUEENS)) for a in range(queens.QUEENS))


def shuffle_rows(genome, **args):
    genome.genomeList = random.sample(range(queens.QUEENS), queens.QUEENS)


def permutation_genome():
    genome = G1DList(queens.QUEENS)
    genome.initializator.set(shuffle_rows)
    genome.mutator.set(G1DListMutatorExchange)
    genome.crossover.set(G1DListCrossoverOX)
    return genome


def compare_permutations():
    return queens.compare(queens.SCORES, make_genome=permutation_genome,
                          set_mutation=lambda ga: ga.setMutationRate(0.5))


def problem_to_score():
    random_boards = [best_random_board(seed) for seed in queens.SEEDS]
    print("5.1, 1 random boards:  solved in %2d of %d runs, attacks at the end %.1f" % (
        random_boards.count(0), len(random_boards), mean(random_boards)))
    for seeds in (queens.SEEDS, range(1, 201)):
        print("5.1, 2")
        queens.report(queens.compare({"free queens": free_queens, "pairs": queens.peaceful_pairs}, seeds))
    print("5.1, 3 with a permutation")
    results = compare_permutations()
    queens.report(results)
    for name, (_, history) in results.items():
        print("%-14s the average board has less than 1 attack after %d generations" % (
            name, next(generation for generation, left in enumerate(history) if left < 1)))
    with patch.multiple(queens, QUEENS=20, PAIRS=190):
        print("5.1, 3 with a permutation of 20 queens")
        queens.report(compare_permutations())


def why_scaling():
    for extra in (0, 100, 1000):
        for name in ("no scaling", "linear"):
            print("5.2, 1 %4d extra points, %-10s %.1f ones at the end" % (
                extra, name, wheel.average_run(wheel.SCALINGS[name], extra=extra)[-1]))
    for extra in (0, 1000):
        ones = wheel.average_run(None, extra=extra, selector=GTournamentSelectorAlternative)
        print("5.2, 2 %4d extra points, tournament %.1f ones at the end" % (extra, ones[-1]))
    for multiplier in (1.2, 1.5, 2.0):
        with patch.object(Consts, "CDefScaleLinearMultiplier", multiplier):
            chances = wheel.chances([1001, 1002, 1003, 1004, 1005], Scaling.LinearScaling)
            print("5.2, 3 multiplier %.1f: %.1f ones at the end, best one %.0f%%, worst one %.0f%%" % (
                multiplier, wheel.average_run(Scaling.LinearScaling)[-1], chances[0], chances[-1]))


def run_main():
    problem_to_score()
    why_scaling()


if __name__ == "__main__":
    run_main()
