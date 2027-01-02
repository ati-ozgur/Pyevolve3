---
title: "13.2: Eight queens"
order: 2
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex13_2_eight_queens.html">Run in the browser</a></p>
```

The eight-queens problem solved with every permutation crossover

Place eight queens on a chessboard so that no two attack each other.
As in the eight-queens example of Eiben and Smith (*Introduction to Evolutionary Computing*), a board is a permutation of the rows 0-7: the queen of column `i` stands in row `board[i]`, so no two queens share a row or a column, and only diagonal attacks are left.
The penalty of a queen is the number of queens it attacks, the penalty of a board the sum over its queens (twice the number of attacking pairs), and the GA minimizes it; a board with penalty 0 is a solution.

The example solves the problem with each of the 31 crossovers of `pyevolve.planning.PERMUTATION_CROSSOVERS`, with CutCrossfill as Eiben and Smith fill it (`cutcrossfill_after_cut=True`, "CutCrossfill (E&S)") and with no crossover at all ("none", children are copies of their parents), over `SEEDS` (50) runs each: population `POPULATION_SIZE` (20), crossover rate 1.0, swap mutation with probability 0.2 per child, linear ranking selection (the `GSimpleGA` default) with elitism, at most `GENERATIONS` (500) generations, stopping as soon as a board has penalty 0.
With a population of 100 (Eiben and Smith's) a random first population often already holds a solution (92 of the 40320 boards are solutions), and every crossover needs only a few generations; the small population makes the crossovers' differences visible.

The distance-aware crossovers (GX, IGX, SCX, CSOX, SRX, CSRX, DPX, UHX, EAX, GPX2) need distances between "cities", here rows: the distance from row `a` to row `b` is 1 when queens in rows `a` and `b` of neighbouring columns attack each other (`|a - b| == 1`) and 0 otherwise, so these crossovers prefer to put rows that do not attack next to each other.

It prints a table with, per crossover, the runs that found a solution, the generations they needed (median, mean and the slowest run) and the mean time of a run, and writes `eight_queens_crossovers.png` to the current directory (needs matplotlib, the `graph` extra): the share of solved runs and the generations each solved run needed, per crossover.
The runs are spread over the CPU cores (`WORKERS`); every run seeds `random` itself, so the results do not depend on the number of workers.

Every crossover finds a solution in every run; what differs is how many generations it needs.
The docs page [Eight queens: every crossover compared](/eight_queens.qmd) runs this example when the docs are built and shows its table and figure.
The distance-aware crossovers are usually the fastest, but their "distances" are part of the penalty, so they get knowledge of the problem that the blind crossovers do not have.

Filename: `examples/pyevolve_ex13_2_eight_queens.py`

```python
{{< include ../../../../examples/pyevolve_ex13_2_eight_queens.py >}}
```
