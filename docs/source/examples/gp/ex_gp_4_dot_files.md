---
title: "GP 4: Write trees as dot files"
order: 4
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex_gp_4_dot_files.html">Run in the browser</a></p>
```

Write the trees of a population into a dot file, to look at them.

The problem is the one of [GP 2](/examples/gp/ex_gp_2_formula.md), but the run has only 2 generations: this example is about the pictures.

**What to look for.**

- The step callback (lesson 3.4) writes 40 trees of the first population into `pop.dot`.
  This needs the package pydot-ng.
- Graphviz makes a picture of the file, for example with `dot -Tpng pop.dot -o pop.png`.
- The first trees are random, and most of them are bad: the worst errors are very large.

Filename: `examples/pyevolve_ex_gp_4_dot_files.py`

```python
{{< include ../../../../examples/pyevolve_ex_gp_4_dot_files.py >}}
```
