---
title: "7.3: Crossover for real numbers"
order: 3
---

Crossover for real numbers: where do the children of two parents lie?

**The idea.**
Real genes can do more than change places: a crossover can also compute new numbers from the two parents.

- **Uniform:** toss a coin for every gene, as in lesson 7.1.
- **Arithmetic:** every child is a weighted average of both parents, with one random weight for all genes.
- **SBX** (simulated binary crossover): every gene of a child lies near the same gene of one of the parents, a little inside or outside.
  The further apart the parents are, the larger the steps.

Two parents with two genes each are two points on a map.
We draw 1,000 children of the parents (20, 30) and (60, 70).

![1,000 children of two parents with every crossover](/imgs/ex07_3_real_crossover.png)

Then a GA with 10 real genes looks for a goal, in 30 runs for each crossover.
In one case the goal is inside the region of the first population, and in the other case outside.

**What to look for.**
Uniform crossover only finds the corners of the rectangle between the parents, and arithmetic crossover only the line between them.
SBX makes clouds around the corners.

| Crossover | Children outside the rectangle | Distance at the end, goal inside | Distance at the end, goal outside |
|---|---|---|---|
| uniform | 0% | 0.3 | 51.8 |
| arithmetic | 0% | 0.3 | 120.1 |
| SBX | 75% | 0.3 | 36.9 |

If the goal is inside, all three are equally good.
If it is outside, the crossover must be able to leave the region of the parents.
Arithmetic crossover pulls the population to its middle, so only mutation can move it, and that is slow.

**Pyevolve and the books.**
Pyevolve's SBX changes every gene.
The well-known libraries DEAP and jMetalPy change each gene only with a chance of 50%, and keep the gene of the parent otherwise.
So the children of Pyevolve are further from their parents (exercise 3).

**Exercises** ([solutions](/examples/07_crossover/ex07_solutions.md)):

1. `Consts.CDefG1DListSBXEtac` says how close the children stay to their parents (10 by default).
   Try 2 and 50.
2. Write *line recombination* of Luke's book: arithmetic crossover with a weight between -0.25 and 1.25.
   Does it reach the goal outside?
3. Write the SBX that changes each gene only with a chance of 50%, and compare it.

Filename: `examples/pyevolve_ex07_3_real_crossover.py`

```python
{{< include ../../../../examples/pyevolve_ex07_3_real_crossover.py >}}
```
