---
title: "3.2: Minimizing"
order: 2
---

The same kind of GA, but it looks for the lowest score: the sum of 50 integers from 0 to 10.

**The idea.**
Many real problems ask for a minimum, e.g. of costs or of a distance.
`ga.setMinimax(Consts.minimaxType["minimize"])` is the only setting that changes; selection, elitism and the best individual then follow the lowest score.

**What to look for.**
In the statistics, the best score is now the one called `Min`, and it goes down to 0.

**Exercises** ([solutions](/examples/03_first_ga/ex03_solutions.md)):

1. Solve the same problem without `setMinimax`, by changing only the evaluation function.
2. The default mutator swaps two genes, so it never changes the sum.
   Replace it by `G1DListMutatorIntegerRange`, which gives a gene a new random value.
   Is the result better?

Filename: `examples/pyevolve_ex03_2_minimize.py`

```python
{{< include ../../../../examples/pyevolve_ex03_2_minimize.py >}}
```
