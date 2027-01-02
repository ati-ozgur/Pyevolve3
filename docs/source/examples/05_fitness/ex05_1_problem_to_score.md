---
title: "5.1: From problem to score"
order: 1
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex05_1_problem_to_score.html">Run in the browser</a></p>
```

From problem to score: put eight queens on a chessboard so that no queen attacks another one.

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
Over 30 seeds:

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

Filename: `examples/pyevolve_ex05_1_problem_to_score.py`

```python
{{< include ../../../../examples/pyevolve_ex05_1_problem_to_score.py >}}
```
