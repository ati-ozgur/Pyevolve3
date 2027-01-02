---
title: "3.3: Minimizing"
order: 3
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex03_3_minimize.html">Run in the browser</a></p>
```

A GA that looks for the lowest score: the sum of 50 integers from 0 to 10.

**The idea.**
Many real problems ask for a minimum, e.g. of costs or of a distance.
`ga.setMinimax(Consts.minimaxType["minimize"])` is the only setting for this; selection, elitism and the best individual then follow the lowest score.
The genes are now integers in a `G1DList`, with a smallest and a largest value.

**What to look for.**
In the statistics, the best score is now the one called `Min`, and it goes down to 0.
The run does not use all its 500 generations: `ConvergenceCriteria` stops it when the whole population has the same score.
Pyevolve also prints a warning about the default mutator; exercise 2 shows what it means.

**Exercises** ([solutions](/examples/03_first_ga/ex03_solutions.md)):

1. Solve the same problem without `setMinimax`, by changing only the evaluation function.
2. The default mutator swaps two genes, so it never changes the sum.
   Replace it by `G1DListMutatorIntegerRange`, which gives a gene a new random value.
   Is the result better?
3. Switch the mutation off with `ga.setGeneMutationRate(0)`.
   Which sum does the GA reach now, and why?
4. Let the genes go from 0 to 100.
   Is the problem harder for the GA?

Filename: `examples/pyevolve_ex03_3_minimize.py`

```python
{{< include ../../../../examples/pyevolve_ex03_3_minimize.py >}}
```
