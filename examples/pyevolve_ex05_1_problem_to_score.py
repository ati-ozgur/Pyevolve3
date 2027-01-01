"""From problem to score: put eight queens on a chessboard so that no queen attacks another one.

**One gene means:** the row of the queen in one column.
Gene 1 is the queen in column 1, so there is always exactly one queen in every column.

**The idea.**
The problem says what a *solution* is, but the GA needs a score for every board, also for the bad ones.
One way is to look at two queens at a time.
Two queens attack each other if they are in the same row, in the same column or on the same diagonal.
Such a pair gets 0 points, and every other pair gets 1 point.

![Two queens that attack each other, two queens that do not, and two full boards; every red line is an attack](/imgs/ex05_1_pairs_of_queens.png)

Eight queens make 8 x 7 / 2 = 28 pairs, so the score of a full board is 28 minus the number of attacks.
The third board has one attack (red line), so its score is 28 - 1 = 27.
The fourth board has 10 attacks (count the red lines), so its score is 28 - 10 = 18.
A solution has no attacks and the score 28.
Queens also count as attacking each other when a third queen stands between them.

We run the same GA with two scores:

| Score | A board without attacks | A board with 1 attack | A board with 10 attacks |
|---|---|---|---|
| solved or not | 1 | 0 | 0 |
| pairs of queens that do not attack each other | 28 | 27 | 18 |

![The average number of attacks on the best board of 30 runs](/imgs/ex05_1_problem_to_score.png)

**What to look for.**
Over 30 seeds::

    solved or not  solved in  0 of 30 runs, attacks at the end 8.0
    pairs          solved in 24 of 30 runs, attacks at the end 0.2

A random board has about 8 attacking pairs, so the first GA learned nothing in 100 generations.
All its boards have the score 0, so selection cannot prefer the better ones.
With the second score, every attack less is a step in the right direction.
Both scores have the same best boards: the difference is what they say about all the others.

**Exercises** ([solutions](/examples/05_fitness/ex05_solutions.md)):

1. Make as many random boards as the GA does, and keep the best one.
   Which of the two GAs is better than this?
2. Count the queens that nobody attacks, instead of the pairs.
   Is this a good score too?
3. Use a permutation as the genome, so that two queens are never in the same row.
   Which score does the GA need now?
4. What is the score in your own project, and can it tell a bad solution from a very bad one?
"""  # noqa: E501
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverG1DList import G1DListCrossoverSinglePoint
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorIntegerRange
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import SelectorTournament

QUEENS = 8
PAIRS = QUEENS * (QUEENS - 1) // 2
POPULATION = 50
GENERATIONS = 100
SEEDS = range(1, 31)
ONE_ATTACK = [1, 6, 1, 3, 7, 0, 2, 5]
TEN_ATTACKS = [5, 6, 1, 0, 3, 0, 3, 2]


def attacking_pairs(rows):
    """The pairs of columns whose queens attack each other, in a row or on a diagonal"""
    return [(a, b) for a in range(QUEENS) for b in range(a + 1, QUEENS)
            if rows[a] == rows[b] or abs(rows[a] - rows[b]) == b - a]


def attacks(rows):
    return len(attacking_pairs(rows))


def solved_or_not(rows):
    return 1 if attacks(rows) == 0 else 0


def peaceful_pairs(rows):
    return PAIRS - attacks(rows)


SCORES = {"solved or not": solved_or_not, "pairs": peaceful_pairs}


def queens_genome():
    genome = G1DList(QUEENS)
    genome.setParams(rangemin=0, rangemax=QUEENS - 1)
    genome.mutator.set(G1DListMutatorIntegerRange)
    genome.crossover.set(G1DListCrossoverSinglePoint)
    return genome


def run(seed, score, make_genome=queens_genome, set_mutation=lambda ga: ga.setGeneMutationRate(0.1)):
    """Returns the best board, and the attacks on the best board of every generation"""
    genome = make_genome()
    genome.evaluator.set(score)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(POPULATION)
    ga.setGenerations(GENERATIONS)
    set_mutation(ga)
    ga.selector.set(SelectorTournament)
    ga.setSortType(Consts.sortType["raw"])
    history = []
    ga.stepCallback.set(lambda engine: history.append(attacks(engine.bestIndividual())))
    ga.terminationCriteria.set(lambda engine: attacks(engine.bestIndividual()) == 0)
    ga.evolve(freq_stats=0)
    best = list(ga.bestIndividual())
    return best, history + [attacks(best)] * (GENERATIONS - len(history))


def compare(scores, seeds=SEEDS, **settings):
    """Returns for every score the best boards, and the average attacks of every generation"""
    results = {}
    for name, score in scores.items():
        runs = [run(seed, score, **settings) for seed in seeds]
        boards, histories = zip(*runs)
        results[name] = boards, [mean(attacks_left) for attacks_left in zip(*histories)]
    return results


def report(results):
    for name, (boards, _) in results.items():
        left = [attacks(board) for board in boards]
        print("%-14s solved in %2d of %d runs, attacks at the end %.1f" % (
            name, left.count(0), len(left), mean(left)))


def text(rows):
    return "\n".join(" ".join("Q" if row == line else "." for row in rows) for line in range(QUEENS))


def draw_board(axes, queens, attacking, title):
    """Draws the queens, given as {column: row}, and a red line for every attack"""
    axes.imshow([[(row + column) % 2 for column in range(QUEENS)] for row in range(QUEENS)],
                cmap="Greys", vmin=0, vmax=4)
    for a, b in attacking:
        axes.plot([a, b], [queens[a], queens[b]], color="tab:red", linewidth=2)
    for column, row in queens.items():
        axes.text(column, row, "\N{BLACK CHESS QUEEN}", fontsize=17, ha="center", va="center_baseline")
    axes.set_title(title, fontsize=10)
    axes.set_xticks([])
    axes.set_yticks([])


def draw_pairs(filename):
    """Draws what the score counts: two boards with one pair of queens, and two full boards"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, boards = plt.subplots(1, 4, figsize=(10, 2.9), layout="constrained")
    draw_board(boards[0], {1: 5, 4: 2}, [(1, 4)], "an attack: 0 points")
    draw_board(boards[1], {1: 5, 4: 3}, [], "no attack: 1 point")
    for axes, rows in zip(boards[2:], (ONE_ATTACK, TEN_ATTACKS)):
        draw_board(axes, dict(enumerate(rows)), attacking_pairs(rows),
                   "score %d - %d = %d" % (PAIRS, attacks(rows), peaceful_pairs(rows)))
    figure.savefig(filename, dpi=90)
    plt.close(figure)


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    for name, (_, history) in results.items():
        axes.plot(history, label=name)
    axes.set_ylim(bottom=0)
    axes.set_xlabel("generation")
    axes.set_ylabel("attacks on the best board")
    axes.legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    comparison = compare(SCORES)
    report(comparison)
    print("A solution:\n%s" % text(min(comparison["pairs"][0], key=attacks)))
    try:
        draw_pairs("pairs_of_queens.png")
        draw(comparison, "problem_to_score.png")
        print("The pictures are in pairs_of_queens.png and problem_to_score.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
