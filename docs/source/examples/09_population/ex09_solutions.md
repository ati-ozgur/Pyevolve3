---
title: "Solutions of chapter 9"
order: 7
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex09_solutions.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

Solutions of the exercises of chapter 9, population and stopping.

**9.1, exercise 1: more time.**
Not completely: after 1,200 generations the random start reaches 8088, and the 52 greedy tours 7670.
One greedy tour ends at 7942 and the copies at 8030.
The random start comes close to the others, but it pays for it with many more evaluations.

**9.1, exercise 2: one good individual takes over.**
In generation 5 they are 22% of the tours, in generation 8 85% and in generation 11 99%.
This is the takeover of lesson 6.2: one individual that is much better than the others soon has only relatives around it.
So a single good start also costs diversity.

**9.1, exercise 3: your own project.**
Typical rules are: always take the cheapest, the nearest, the most urgent or the largest one next.
The result of the rule is also the first baseline of your article.

**9.2, exercise 1: elitism and mutation.**
With the rate 0.02, the GA ends at 2.8 without elitism and at 1.6 with 1 or 25 elites.
With the rate 0.2, it ends at 38.4 without elitism, at 10.7 with one elite and at 1.2 with 25.
The more mutation destroys, the more important it is to keep the good ones.

**9.2, exercise 2: many elites on the traps.**
Without elitism the GA reaches 85.1% of the optimum, with 1 elite 91.7%, with 5 91.4%, with 25 90.8% and with 45 89.9%.
Here one elite is enough, and many elites are a little worse: they leave less room for new individuals.
There are always 6000 evaluations.
With `setElitismReevaluation(True)` and 45 elites there are 11355, and the results are exactly the same.
So this setting is only useful if the same individual can get another score the next time, e.g. from a random simulation: then an individual that was lucky once does not stay the best one forever.

**9.3, exercise 1: fewer and more evaluations.**
With 2,000 evaluations, 50 individuals are the best for the traps (88.7%), and 200 reach only 78.6%.
With 30,000 evaluations, 500 individuals are the best (99.8%), and 50 reach 98.2%.
The more evaluations you have, the larger the population may be.

**9.3, exercise 2: without mutation.**
The small populations suffer: with 10 individuals OneMax falls from 100.0% to 72.6%, and the traps from 85.8% to 61.4%.
They contain too few different genes, and without mutation nothing new comes in.
Now 200 individuals are the best for both problems (100.0% and 96.8%).
For the traps this is even better than with mutation (92.5%), because mutation breaks solved groups.

**9.3, exercise 3: your own project.**
If one evaluation takes 1 second, 6,000 evaluations take 100 minutes, and 30 runs take 50 hours.
Measure this first, and plan your experiments with the result.

**9.4, exercise 1: two cures together.**
A little: the larger population with weaker selection reaches 58.1, and with more mutation 57.8 (alone 57.4).
An even larger population with 1,000 individuals reaches 57.1, because it has too few generations: its diversity is still 29.0% at the end.

**9.4, exercise 2: random immigrants.**
Hardly: 6 immigrants give 52.6 and 20 give 53.0, and the GA without them 52.2.
Random individuals are much worse than the others, so selection removes them before crossover can use their genes.
New genes are not enough, they also need time to prove themselves.

**9.6, exercise 1: without crossover.**
No: now both grow equally fast, to 37.9% and 37.8% after one generation.
Only crossover sees the length of a schema.

**9.6, exercise 2: no free lunch.**
Over all 1024 landscapes, both searches find the height 2.4375 on average, exactly the same.
On the 248 smooth ones, where all the steps together are at most 3 high, the climbing search is better (2.081 and 2.044).
A clever search is only better if the problem has the structure that it expects.

Filename: `examples/pyevolve_ex09_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex09_solutions.py >}}
```
