---
title: "GP 2: Find a formula"
order: 2
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex_gp_2_formula.html">Run in the browser</a></p>
```

Genetic programming: find a formula from examples.

**One gene means:** one part of a formula, a variable or an operation.

**The problem.**
Which formula gives the longest side of a right triangle, if we know the two short sides a and b? We know the answer, sqrt(a² + b²), but the GA sees only 25 pairs of numbers and the right results.

**The idea.**
The genome is a tree that can be calculated: the leaves are `a` and `b`, and the other nodes are `gp_add`, `gp_sub`, `gp_mul` and `gp_sqrt`.
The score is the average error (RMSE), so 0 is perfect.

**What to look for.**

- The GA finds the formula of the books, with the error 0.
- Try the seeds 2 to 9: two of them find this formula, three find a longer one that is also right, and three only come close.
  The longer ones have parts like a - a that do nothing: in genetic programming this is called *bloat*.

The [tutorial](/gp_tutorial.md) explains the program.

Filename: `examples/pyevolve_ex_gp_2_formula.py`

```python
{{< include ../../../../examples/pyevolve_ex_gp_2_formula.py >}}
```
