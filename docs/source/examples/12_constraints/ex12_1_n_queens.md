---
title: "12.1: N queens"
order: 1
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex12_1_n_queens.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

N queens: can the genome keep a rule, so that the score does not have to?

**The idea.**
We place 16 queens on a board of 16 x 16 squares, and no queen may attack another one.
So there are four rules: one queen per column, one per row, and one on every diagonal of both directions.
The simplest way is to count all broken rules in the score, as in lesson 5.1.
But a good genome cannot break some of the rules at all:

| Genome | One gene means | Rules that can break | Different genomes |
|---|---|---|---|
| **any square** | the square of a queen | all four | 3.4e+38 |
| **one queen per column** | the row of the queen in this column | rows and diagonals | 1.8e+19 |
| **permutation of the rows** | the same, but every row appears once | only the diagonals | 2.1e+13 |

Each step makes the number of genomes about a million times smaller or more, and no solution gets lost.

![The attacks that are left with the three genomes](/imgs/ex12_1_n_queens.png)

**What to look for.**
The numbers are averages of 30 runs, and the score is the number of pairs of queens that attack each other.

| Genome | First generation | Generation 50 | Generation 300 | Solved |
|---|---|---|---|---|
| any square | 14.63 | 8.23 | 2.23 | 0 of 30 |
| one queen per column | 9.03 | 3.50 | 0.53 | 14 of 30 |
| permutation of the rows | 4.00 | 1.13 | 0.27 | 22 of 30 |

- The better the genome, the better the first generation: nobody had to search for it.
- The best way to treat a constraint is often to choose a genome that cannot break it.
  For the rules that are left, lesson 12.2 shows four other ways.
- A permutation needs its own operators, because a usual crossover would put the same row into a child twice.
  Chapter 13 is about them.

**Exercises** ([solutions](/examples/12_constraints/ex12_solutions.md)):

1. Use the crossovers `G1DListCrossoverPMX` and `G1DListCrossoverOX` for the permutation, and then no crossover (rate 0).
   What is different about the cycle crossover of this example?
2. Place 32 queens.
   Which genome can still solve the problem?
3. Which rules of your own project could your genome keep by itself?

Filename: `examples/pyevolve_ex12_1_n_queens.py`

```python
{{< include ../../../../examples/pyevolve_ex12_1_n_queens.py >}}
```
