---
title: "Solutions of chapter 13"
order: 12
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex13_solutions.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

Solutions of the exercises of chapter 13, permutations and the travelling salesman.

**13.1, exercise 1: a broken child.**
The child is 0 1 2 0 2 4: the cities 0 and 2 come twice, and 3 and 5 are missing.
Repaired, it is 0 1 2 3 5 4.

**13.1, exercise 2: how many children are legal?**
A child is legal if the cities before the cut are the same in both parents, in any order.
After one city the chance is 1/4, after two cities 1/6 (there are 6 pairs), and after three cities 1/4.
The average is 22.2%, and we counted 22.36%.

**13.1, exercise 3: random keys.**
No: the tours have the length 11767, which is better than with CX and worse than with all others.
Every child is legal, but a small change of one number can move a city far away in the tour, and the crossover keeps numbers and not steps.
Legal children are not enough, they must also be similar to their parents.

**13.11, exercise 1: how much local search?**

| Setting | Longer than the optimum | Runs with the optimum |
|---|---|---|
| 10 individuals | 0.84% | 3 of 30 |
| 20 individuals | 0.66% | 1 of 30 |
| 40 individuals | 0.93% | 1 of 30 |
| 20 individuals, 2-opt for a quarter | 1.13% | 2 of 30 |

All of them are much better than the GA alone (9.34%), and the differences between them are small.
The local search decides, and its exact dose matters less.

**13.11, exercise 2: learning without inheritance.**
It reaches only 4.38%, as the restarts do.
The individuals get a good score for what they *could* be, but their children start again from the unimproved genome.
In biology, parents do not write into their genes what they have learned: this is the theory of Darwin and Baldwin.
The theory of Lamarck, that they do, is wrong in nature, but it works well in a program.

**13.11, exercise 3: your own project.**
Often the mutation is a good start: try all small changes of this kind and keep the best one, or the first one that helps.
The staff rostering of lesson 12.5 has such changes: replace, swap and balance.

Filename: `examples/pyevolve_ex13_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex13_solutions.py >}}
```
