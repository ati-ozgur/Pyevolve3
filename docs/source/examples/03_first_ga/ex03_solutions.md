---
title: "Solutions of chapter 3"
order: 6
---

Solutions of the exercises of chapter 3, the first GA.

Every answer comes from 10 runs with the seeds 1 to 10, because one run can be luck.

**3.1, exercise 1: no mutation.**
The GA finds only 14 to 26 zeros instead of 50.
Crossover can only use values that the first population has at the same place.
The default mutator swaps two genes: it makes no new values either, but it moves the zeros to new places.

**3.1, exercise 2: genes from 0 to 100.**
Zeros are rare in the first population, but the GA still finds all 50, only later (about 198 instead of 165 generations).

**3.2, exercise 1: without `setMinimax`.**
Maximize `500 - sum(genome)`: 500 is the largest possible sum, so the score is never negative.

**3.2, exercise 2: another mutator.**
It is worse: after 500 generations the sum is still about 34.
Near the optimum nearly every new random value is worse than the old one, while a swap in a list of zeros does no harm.

**3.3, exercise 1: stop from the callback.**
Return `True` when the best score is the number of genes.

**3.3, exercise 2: plot the curves.**
See `plot_history`, which writes `onemax_history.png` if matplotlib is installed.

**3.4, exercise 1: without one operator.**
Without crossover, the GA still finds the answer, but it needs more than twice as many generations.
Without mutation, it is as fast as before when it succeeds, but in 5 of 10 runs it gets stuck with one or two zeros: when a bit is 0 in the whole population, crossover cannot bring the 1 back.

**3.4, exercise 2: the tournament size.**
A tournament of 1 picks a random parent, so there is no selection: the GA only drifts, and elitism keeps the best string that it meets.
A tournament of 5 is about twice as fast as one of 2.
This is an easy problem, and on harder ones strong selection can get stuck early (chapter 6).

**3.5, exercise 1: the mutation rate.**
The printed table shows it: 0.1 flips about 5 of the 50 bits in every child, which destroys good strings faster than selection can collect them.

Filename: `examples/pyevolve_ex03_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex03_solutions.py >}}
```
