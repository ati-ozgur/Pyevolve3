---
title: "3.1: Simple GA"
order: 1
---

The first GA: a list of 50 integers from 0 to 10 in which every gene should become 0.

**The idea.**
Three things describe a problem for a GA: the genome (here a `G1DList` of 50 integers), the range of its genes, and an evaluation function that gives every individual a score.
The score here is the number of zeros, and the GA looks for the highest score, 50.
Everything else, e.g. crossover and mutation, has a default.

**What to look for.**
The best and the average score rise together, fast at first and then slowly.
The run does not use all its 500 generations: `ConvergenceCriteria` stops it when the whole population is the same.

**Exercises** ([solutions](/examples/03_first_ga/ex03_solutions.md)):

1. Switch the mutation off with `ga.setMutationRate(0)`.
   How many zeros does the GA find now, and why?
2. Let the genes go from 0 to 100.
   Is the problem harder for the GA?

Filename: `examples/pyevolve_ex03_1_simple.py`

```python
{{< include ../../../../examples/pyevolve_ex03_1_simple.py >}}
```
