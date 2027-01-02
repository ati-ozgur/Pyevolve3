---
title: "9.4: Early convergence"
order: 4
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex09_4_early_convergence.html">Run in the browser</a></p>
```

Early convergence: what can we do if the GA gets stuck too soon?

**The idea.**
A population *converges* when its individuals become more and more alike.
At the end this is good, because the GA exploits what it has found.
But if it happens too early, all individuals are nearly the same, crossover has nothing to mix, and the search stops far from the optimum.

Our GA has this problem: 60 individuals, a strong selection (tournament of 5) and nearly no mutation, on 15 traps of 4 bits.
We try four cures, always with 12,000 evaluations and 30 runs.
*Diversity* is the average share of bits in which two individuals differ: about 50% for random ones.

![The best score and the diversity with every cure](/imgs/ex09_4_early_convergence.png)

**What to look for.**

| Setup | Score (of 60) | Diversity after 1,200 evaluations |
|---|---|---|
| the GA that gets stuck | 52.2 | 1.0% |
| weaker selection (tournament of 2) | 52.9 | 11.8% |
| more mutation (1 / number of bits) | 52.9 | 7.5% |
| larger population (300) | 57.4 | 46.1% |
| restarts (5 short runs, keep the best) | 53.8 | 1.0% |

- The first GA has used only a tenth of its evaluations when its diversity is gone.
  The other nine tenths are wasted.
- The larger population is the slowest at the start, and the best at the end.
- More mutation keeps some diversity until the end, but here it does not bring new solved groups: 4 bits must change together.
- Restarts cost nothing when the search is stuck anyway.

So draw the diversity of your own GA, and not only its best score.

**Exercises** ([solutions](/examples/09_population/ex09_solutions.md)):

1. Combine the larger population with weaker selection, and with more mutation.
   Is it better than the larger population alone?
2. *Random immigrants*: replace the 6 or the 20 worst individuals by random ones in every generation.
   Does this cure work here?

Filename: `examples/pyevolve_ex09_4_early_convergence.py`

```python
{{< include ../../../../examples/pyevolve_ex09_4_early_convergence.py >}}
```
