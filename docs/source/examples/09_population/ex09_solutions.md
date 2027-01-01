---
title: "Solutions of chapter 9"
order: 3
---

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

Filename: `examples/pyevolve_ex09_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex09_solutions.py >}}
```
