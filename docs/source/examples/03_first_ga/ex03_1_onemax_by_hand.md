---
title: "3.1: OneMax, a GA by hand"
order: 1
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex03_1_onemax_by_hand.html">Run in the browser</a></p>
```

A whole genetic algorithm by hand, in plain Python and without Pyevolve.

**The problem** is OneMax, the "hello world" of genetic algorithms: a string of 50 bits, and the score is the number of ones.
We know the answer, all ones, so we can watch how the GA finds it.
It is a standard test problem: see "Max Ones" in Section 11.2.1 of the course book, Sean Luke, *Essentials of Metaheuristics*, [page 221](https://people.cs.gmu.edu/~sean/book/metaheuristics/Essentials.pdf#page=223).
The book credits it to David Ackley, *A Connectionist Machine for Genetic Hillclimbing*, 1987.

**The idea.**
One generation has four steps:

- *selection*: two random individuals play a tournament, and the better one becomes a parent
- *crossover*: two parents are cut at the same random place and exchange their ends
- *mutation*: every bit flips with a small probability
- *elitism*: the best parent survives if no child is as good

**What to look for.**
No step knows the answer, and still all bits are 1 after about 30 generations, i.e. about 2,400 evaluated strings out of 2^50 (about 10^15).

**Exercises** ([solutions](/examples/03_first_ga/ex03_solutions.md)):

1. Run it without crossover, then without mutation.
   Which one hurts more, and what goes wrong?
2. Use tournaments of 1 and of 5 individuals.
   What does a tournament of 1 mean?

Filename: `examples/pyevolve_ex03_1_onemax_by_hand.py`

```python
{{< include ../../../../examples/pyevolve_ex03_1_onemax_by_hand.py >}}
```
