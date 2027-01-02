---
title: "Solutions of chapter 3"
order: 5
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex03_solutions.html">Run in the browser</a></p>
```

Solutions of the exercises of chapter 3, the first GA.

Every answer comes from 10 runs with the seeds 1 to 10, because one run can be luck.

**3.1, exercise 1: without one operator.**
Without crossover, the GA still finds the answer, but it needs more than twice as many generations.
Without mutation, it is as fast as before when it succeeds, but in 5 of 10 runs it gets stuck with one or two zeros: when a bit is 0 in the whole population, crossover cannot bring the 1 back.

**3.1, exercise 2: the tournament size.**
A tournament of 1 picks a random parent, so there is no selection: the GA only drifts, and elitism keeps the best string that it meets.
A tournament of 5 is about twice as fast as one of 2.
This is an easy problem, and on harder ones strong selection can get stuck early (chapter 6).

**3.2, exercise 1: the mutation rate.**
The printed table shows it: 0.01 is the best of the three.
0.1 flips about 5 of the 50 bits in every child, which destroys good strings faster than selection can collect them.

**3.3, exercise 1: without `setMinimax`.**
Maximize `500 - sum(genome)`: 500 is the largest possible sum, so the score is never negative.

**3.3, exercise 2: another mutator.**
It is worse: after 500 generations the sum is still about 39.
Near the optimum nearly every new random value is worse than the old one, while a swap in a list of zeros does no harm.

**3.3, exercise 3: no mutation.**
The sum stays between 70 and 116.
Crossover can only use values that the first population has at the same place.
The default mutator makes no new values either, but it moves the small ones to new places.

**3.3, exercise 4: genes from 0 to 100.**
It is harder: the GA needs about 362 instead of 254 generations, and 4 of the 10 runs stop too early, with a sum of 50.
A gene now has 101 possible values instead of 11, so zeros are rare in the first population.

**3.4, exercise 1: stop from the callback.**
Return `True` when the best score is the number of bits.

**3.4, exercise 2: plot the curves.**
See `plot_history`, which writes `onemax_history.png` if matplotlib is installed.

Filename: `examples/pyevolve_ex03_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex03_solutions.py >}}
```
