---
title: "7.2: Does the cut matter?"
order: 2
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex07_2_does_the_cut_matter.html">Run in the browser</a></p>
```

Does the cut matter?
The same GA with three crossovers, on a problem whose bits work in groups.

**The problem.**
There are 32 bits in 8 groups of 4, and every group is a *trap*.

| Ones in the group | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Points | 3 | 2 | 1 | 0 | 4 |

The best group is 1111 with 4 points, but every single step towards it costs a point, except the last one.
So small steps lead to 0000 with 3 points.
A group only pays off when its 4 bits are right together, so they depend on each other.

**The idea.**
A good crossover should carry a solved group into the child without breaking it.
We place the bits of a group in two ways:

- **Neighbours:** bits 1 to 4 are the first group, bits 5 to 8 the second one, and so on.
- **Scattered:** the bits of a group are 8 places apart.

The problem is the same, and only the order of the bits in the list is different.
The curves are averages of 30 runs, and every run has 200 individuals.

![Solved groups with every crossover](/imgs/ex07_2_does_the_cut_matter.png)

**What to look for.**

| Solved groups at the end | Neighbours | Scattered |
|---|---|---|
| one-point | 7.5 | 2.2 |
| two-point | 7.1 | 2.7 |
| uniform | 2.4 | 2.2 |
| no crossover | 3.9 | 3.6 |

- With neighbours, one cut breaks at most one group, so the child gets solved groups from both parents.
- Uniform crossover breaks nearly every group in which the parents differ.
  It is even worse than no crossover at all.
- With scattered bits, every cut breaks many groups, and none of the three crossovers helps any more.

So the order of the genes is a part of the representation.
Put genes that depend on each other next to each other, or choose a crossover that knows your groups (for example `G1DListCrossoverUniformBlock`).

**Exercises** ([solutions](/examples/07_crossover/ex07_solutions.md)):

1. Why is it a trap?
   Compute the average points of a random group whose first bit is 0, and of one whose first bit is 1.
2. Give one point for every 1, as in OneMax, so that no bit depends on another one.
   Which crossover is the fastest now?
3. Try populations of 50, 100 and 400 individuals.
   Do they help one-point crossover, and do they help uniform crossover?

Filename: `examples/pyevolve_ex07_2_does_the_cut_matter.py`

```python
{{< include ../../../../examples/pyevolve_ex07_2_does_the_cut_matter.py >}}
```
