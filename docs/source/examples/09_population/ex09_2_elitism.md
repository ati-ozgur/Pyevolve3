---
title: "9.2: Elitism"
order: 2
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex09_2_elitism.html">Run in the browser</a></p>
```

Elitism: should the best individuals survive without a change?

**The idea.**
Crossover and mutation can destroy the best individual.
*Elitism* copies the best ones, the *elites*, into the next generation.
We run the same GA with 0, 1, 5, 25 and 45 elites of 50 individuals, on a landscape with many valleys (exercise 2 of lesson 8.1).
The score is the depth, and 0 is the deepest point.

![The best score with and without elitism](/imgs/ex09_2_elitism.png)

**What to look for.**
The numbers are averages of 30 runs, and lower is better.

| Elites | After 20 generations | At the end | Generations that are worse than the one before |
|---|---|---|---|
| 0 | 42.6 | 12.8 | 63.2 of 149 |
| 1 | 36.2 | 3.0 | 0 |
| 5 | 32.0 | 1.0 | 0 |
| 25 | 30.1 | 0.4 | 0 |
| 45 | 34.6 | 0.6 | 0 |

- Without elitism, the best score goes up and down, because good individuals get lost again.
- One elite is enough to make sure that the best score never gets worse.
- More elites mean more exploitation.
  It helps here up to half of the population, but not on every problem (exercise 2).

**Pyevolve and the books.**

- Pyevolve keeps one elite by default, and `ga.setElitism(False)` switches it off.
  Many books describe a GA without elitism first.
- Books copy the elites always.
  Pyevolve replaces a bad child only if the elite is better than the child at the same place of the ranking.
- The score of an elite is known already, so nobody has to compute it again.
  Up to version 0.9, Pyevolve did it in every generation; now only `ga.setElitismReevaluation(True)` does (exercise 2).

**Exercises** ([solutions](/examples/09_population/ex09_solutions.md)):

1. Try the mutation rates 0.02 and 0.2 with 0, 1 and 25 elites.
   When is elitism most important?
2. Use the traps of lesson 9.3 with 0, 1, 5, 25 and 45 elites.
   Is half of the population still a good choice?
   Count the evaluations too, without and with `ga.setElitismReevaluation(True)`.
   For which problems is this setting useful?

Filename: `examples/pyevolve_ex09_2_elitism.py`

```python
{{< include ../../../../examples/pyevolve_ex09_2_elitism.py >}}
```
