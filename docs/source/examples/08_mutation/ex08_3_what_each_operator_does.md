---
title: "8.3: What does each operator do?"
order: 3
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex08_3_what_each_operator_does.html">Run in the browser</a></p>
```

What does each operator do?
The same GA with both operators, with only one of them, and with none.

**The idea.**
Selection, crossover and mutation have different jobs.
The best way to see the job of a part is to take it away.
The problem is OneMax with 100 bits again, with 50 individuals, 100 generations and 30 runs.

![The best individual and the number of different individuals](/imgs/ex08_3_what_each_operator_does.png)

**What to look for.**

| Setup | Ones after 20 generations | Ones at the end | Different individuals at the end |
|---|---|---|---|
| both | 88.9 | 100.0 | 48.9 |
| only crossover | 91.3 | 97.7 | 1.0 |
| only mutation | 72.9 | 92.6 | 45.1 |
| only selection | 61.5 | 61.5 | 1.1 |

- **Selection** only copies.
  It never finds anything better than the best individual of the first population, and soon all individuals are the same.
- **Crossover** mixes what is already there, and it is fast.
  But if a bit is 0 in all individuals, crossover can never make a 1, so the search stops before the goal.
- **Mutation** makes new genes and keeps the individuals different, but alone it is slow.
- Together they reach the goal: crossover collects the good genes, and mutation brings back the lost ones.

**Pyevolve and the books.**
A `G1DList` uses `G1DListMutatorSwap` if you do not choose a mutator.
It exchanges two genes, and books recommend this for permutations.
For a list of numbers it is a trap, because it never makes a new number (exercise 3).
So Pyevolve prints a warning if you forget to choose a mutator and the genome is not a permutation.

**Exercises** ([solutions](/examples/08_mutation/ex08_solutions.md)):

1. Use only crossover with 20 and with 200 individuals.
   Why does the population size matter so much?
2. Give "only mutation" 400 generations.
   Does it reach the goal?
3. Every gene of a list of 20 integers between 0 and 999 has its own goal: 0, 50, 100, ..., 950.
   Compare the default mutator with `G1DListMutatorIntegerRange`.
   How many numbers of the best individual were not in the first population?

Filename: `examples/pyevolve_ex08_3_what_each_operator_does.py`

```python
{{< include ../../../../examples/pyevolve_ex08_3_what_each_operator_does.py >}}
```
