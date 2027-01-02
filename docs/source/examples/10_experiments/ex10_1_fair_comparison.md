---
title: "10.1: A fair comparison"
order: 1
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex10_1_fair_comparison.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

A fair comparison: which method is really better?

**The idea.**
A GA is random, so one run shows luck as much as quality.
In the tours below, the GA with the crossover PMX wins with seed 1 (8618 against 9753), and the GA with OX wins with seed 2 (8310 against 9026).
One run of each could "prove" both.

So a fair comparison has rules:

1. **Many runs:** 30 seeds for every method, and the number is fixed before you start.
2. **The same budget:** all three GAs and the random search evaluate 30,100 tours.
3. **Baselines:** a simple rule (greedy) and random search show whether the GA is worth its time.
4. **All results:** a box plot shows the whole spread, not only the best run.
5. **A statistical test:** could the difference be only luck?

We compare three crossovers on berlin52, where the optimum is 7542.

![The tours of 30 runs; random search is far above the picture](/imgs/ex10_1_fair_comparison.png)

The box holds the middle half of the runs, the line in it is the median, and every dot is one run.

**What to look for.**

| Method | Best | Median | Mean | Standard deviation |
|---|---|---|---|---|
| GA with OX | 7934 | 8887 | 8884 | 492 |
| GA with PMX | 8150 | 8688 | 8674 | 262 |
| GA with ERX | 7618 | 8267 | 8280 | 249 |
| greedy, from a random city | 8181 | 9290 | 9361 | 454 |
| random search | 21815 | 22872 | 22809 | 467 |

- By the best run, OX is better than PMX, and by the mean it is the other way round.
  The best of many runs is mostly luck, so never report it alone.
- The GA with OX is only a little better than greedy, which needs no time at all.

**The test.**
The *Mann-Whitney U test* asks: if both methods were equal, how often would we see a difference like this or a larger one?
The answer is the *p-value*, and below 0.05 we usually call the difference *significant*.
*A12* says how large the difference is: the chance that a run of OX is better than a run of the other method, so 0.5 means equal.
We test four pairs, and more tests find more false differences, so Holm's method makes the p-values larger.

| GA with OX against | p-value | A12 | Size | Result |
|---|---|---|---|---|
| GA with PMX | 0.099 | 0.38 | small | no difference shown |
| GA with ERX | 0.0000042 | 0.14 | large | ERX is better |
| greedy | 0.0014 | 0.76 | large | OX is better |
| random search | < 0.0001 | 1.00 | large | OX is better in every pair |

- "No difference shown" does not mean "equal": perhaps there were too few runs to see it (exercise 2).
- A small p-value does not mean a large difference, so report A12 too.
- All of this is true for berlin52 only.
  Lesson 10.3 compares crossovers on many problems, with other tests.

**Exercises** ([solutions](/examples/10_experiments/ex10_solutions.md)):

1. Compare the GA with OX with itself: the seeds 1 to 30 against the seeds 31 to 60.
   Which p-value do you expect?
2. Take 3, 5, 10 and 30 runs of OX and ERX.
   How often does the test find the difference?
3. Use 30, 60 and 100 runs for OX and PMX.
   What happens to the p-value, and why may you not add runs until it is below 0.05?
4. Write the plan of your own experiment before you run it: the methods, the baselines, the problems, the budget, the number of runs and the test.

Filename: `examples/pyevolve_ex10_1_fair_comparison.py`

```python
{{< include ../../../../examples/pyevolve_ex10_1_fair_comparison.py >}}
```
