---
title: "7.3: Crossover for real numbers"
order: 3
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex07_3_real_crossover.html">Run in the browser</a></p>
```

Crossover for real numbers: where do the children of two parents lie?

**The idea.**
Real genes can do more than change places: a crossover can also compute new numbers from the two parents.

- **Uniform:** toss a coin for every gene, as in lesson 7.1.
- **Arithmetic:** every child is a weighted average of both parents, with one random weight for all genes.
- **SBX** (simulated binary crossover): toss a coin for every gene.
  Either the gene stays as it is, or its new value lies near the value of one of the parents, a little inside or outside.
  The further apart the parents are, the larger the steps.

Two parents with two genes each are two points on a map.
We draw 1,000 children of the parents (20, 30) and (60, 70).

![1,000 children of two parents with every crossover](/imgs/ex07_3_real_crossover.png)

Then a GA with 10 real genes looks for a goal, in 30 runs for each crossover.
In one case the goal is inside the region of the first population, and in the other case outside.

**What to look for.**
Uniform crossover only finds the corners of the rectangle between the parents, and arithmetic crossover only the line between them.
SBX makes clouds around the corners.
The crosses in the clouds are the children with only one new gene.

| Crossover | Children outside the rectangle | Distance at the end, goal inside | Distance at the end, goal outside |
|---|---|---|---|
| uniform | 0% | 0.3 | 51.8 |
| arithmetic | 0% | 0.3 | 120.1 |
| SBX | 43% | 0.3 | 47.4 |

If the goal is inside, all three are equally good.
If it is outside, the crossover must be able to leave the region of the parents.
Arithmetic crossover pulls the population to its middle, so only mutation can move it, and that is slow.
SBX can leave the region, but with its usual setting the steps are small, and it is only a little better than uniform crossover.
Exercise 1 changes this.

**Pyevolve and the books.**
Books describe both crossovers in more than one way, so write in an article which one you used.

- **SBX:** the paper of Deb and Agrawal (1995) crosses each gene with a chance of 50%, and so does Pyevolve.
  Up to version 0.9, Pyevolve crossed every gene (exercise 3).
- **Arithmetic:** Pyevolve draws a new weight for each of the two children.
  In other books the second child gets the rest: if the first one takes 30% of mom, the second one takes 70%.

**Exercises** ([solutions](/examples/07_crossover/ex07_solutions.md)):

1. The parameter `sbx_eta` says how close the children stay to their parents (10 by default).
   Try 2 and 50 with `genome.setParams(sbx_eta=2)`.
2. Write *line recombination* of Luke's book: arithmetic crossover with a weight between -0.25 and 1.25.
   Does it reach the goal outside?
3. Cross every gene with `sbx_gene_rate=1.0`, as in the older versions of Pyevolve.
   What changes?

Filename: `examples/pyevolve_ex07_3_real_crossover.py`

```python
{{< include ../../../../examples/pyevolve_ex07_3_real_crossover.py >}}
```
