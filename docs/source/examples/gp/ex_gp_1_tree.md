---
title: "GP 1: Tree genome"
order: 1
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex_gp_1_tree.html">Run in the browser</a></p>
```

A tree as the genome: the first step to genetic programming.

**One gene means:** the number in one node of a tree.

**The idea.**
A list has a fixed length, but a tree can grow and shrink.
The crossover exchanges two branches, and the parameters `max_depth` and `max_siblings` keep the trees small.

**What to look for.**

- Every node gives more points the smaller its number is: a 0 gives 10 points.
- So a good tree has many nodes, and small numbers in them.
  With a depth of 3 and two branches per node, a tree has at most 15 nodes, and the best possible score is 150.

Filename: `examples/pyevolve_ex_gp_1_tree.py`

```python
{{< include ../../../../examples/pyevolve_ex_gp_1_tree.py >}}
```
