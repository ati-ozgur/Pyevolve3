---
title: "Solutions of chapter 12"
order: 7
---

Solutions of the exercises of chapter 12, constraints.

**12.1, exercise 1: other crossovers.**

| Crossover | 16 queens: attacks left | Solved | 32 queens: attacks left | Solved |
|---|---|---|---|---|
| cycle (CX) | 0.27 | 22 of 30 | 0.20 | 24 of 30 |
| PMX | 0.50 | 16 of 30 | 2.03 | 1 of 30 |
| OX | 0.63 | 12 of 30 | 4.17 | 0 of 30 |
| none | 0.03 | 29 of 30 | 1.03 | 5 of 30 |

In a child of CX, every queen stands where it stood in one of the parents.
PMX moves some queens, and OX moves many: it keeps the *order* of the genes, which is good for tours but means nothing for queens.
With 16 queens, the GA without crossover is even the best one, and with 32 queens CX is.
So always test your GA without crossover too (lesson 8.3).

**12.1, exercise 2: 32 queens.**
Only the permutation with CX solves it often: 24 of 30 runs, with 0.20 attacks left on average.
One queen per column solves it in 2 runs (1.57 attacks left), and any square never (6.57).

**12.1, exercise 3: your own project.**
Examples: a permutation for "everything exactly once", a list of allowed values for each gene, or one gene per group for "choose one of these".

Filename: `examples/pyevolve_ex12_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex12_solutions.py >}}
```
