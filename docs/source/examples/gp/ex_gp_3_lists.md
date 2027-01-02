---
title: "GP 3: Genetic programming on lists"
order: 3
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex_gp_3_lists.html">Run in the browser</a></p>
```

Genetic programming with lists: the variables can be more than numbers.

**One gene means:** one part of a formula, a list or an operation on lists.

**The problem.**
Find a formula for 2 · a · b, where `a` and `b` are lists with five numbers, and the operations work on every position of the lists.

**What to look for.**

- The GA finds a short formula for it, with the score 1.00.
- The lists are new random ones in every evaluation, so the same formula can get another score the next time.
  Only a formula that is always right keeps the score 1.00.
- With pydot-ng and Graphviz, the program also draws the best tree into `tree.png`.

Filename: `examples/pyevolve_ex_gp_3_lists.py`

```python
{{< include ../../../../examples/pyevolve_ex_gp_3_lists.py >}}
```
