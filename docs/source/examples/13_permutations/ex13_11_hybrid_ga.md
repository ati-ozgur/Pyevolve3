---
title: "13.11: Hybrid GA with local search"
order: 11
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex13_11_hybrid_ga.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

A hybrid GA: what happens if every child may learn before it is evaluated?

**The idea.**
A GA is good at finding the right area, and slow at the last details.
A *local search* is the opposite: it improves one solution quickly, and then it is stuck.
A *hybrid GA*, also called *memetic algorithm*, uses both: the GA makes the children, and the local search improves each of them.

Our local search is *2-opt*: take two steps out of the tour, and connect the two parts the other way, which turns one part around.
If the tour is shorter, keep it, and repeat this until no such change helps any more.
It removes every crossing of lesson 13.3.

We compare three methods on eil101 (101 cities, optimum 629):

- **GA:** the one of lesson 13.1 with OX
- **2-opt with restarts:** 2-opt from a random tour, again and again, and the best tour counts
- **GA with 2-opt:** a GA with only 20 individuals, and 2-opt improves every one of them

**A fair budget.**
One evaluation of the hybrid GA costs much more than one of the GA, because 2-opt is hidden in it.
So we do not count evaluations, but how often a method looks up the distance between two cities: 50 million times for each.

![The distance to the optimum](/imgs/ex13_11_hybrid_ga.png)

**What to look for.**
The numbers are averages of 30 runs.

| Longer than the optimum | After 1 million distances | After 10 million | After 50 million |
|---|---|---|---|
| GA | 169.83% | 20.86% | 9.34% |
| 2-opt with restarts | 7.06% | 4.94% | 4.17% |
| GA with 2-opt | 7.06% | 2.95% | 0.66% |

- At the start the two methods with 2-opt are equal, because the first population *is* 2-opt from random tours.
- Then the restarts forget everything they have found, and the GA combines good tours.
  So the GA does help, but only together with the local search.
- For many real problems, the best GAs are hybrid ones.
  For the travelling salesman, the crossover EAX of lesson 10.3 has a local search in itself.

**Exercises** ([solutions](/examples/13_permutations/ex13_solutions.md)):

1. Try 10 and 40 individuals, and then 20 individuals where 2-opt improves only a quarter of the tours.
   Where is the balance between the GA and the local search?
2. Our children *inherit* what their parents have learned: the improved tour goes back into the genome.
   Use the improved length as the score, but leave the genome as it was (`write_back=False`).
   What changes?
3. Which small change could a local search use in your own project?

Filename: `examples/pyevolve_ex13_11_hybrid_ga.py`

```python
{{< include ../../../../examples/pyevolve_ex13_11_hybrid_ga.py >}}
```
