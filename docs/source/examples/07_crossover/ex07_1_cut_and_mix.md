---
title: "7.1: Cut and mix"
order: 1
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex07_1_cut_and_mix.html">Run in the browser</a></p>
```

Cut and mix: cross two parents many times, and look which genes come from whom.

**The idea.**
Crossover builds a child from the genes of two parents.
All 12 genes of our mom are A and all 12 genes of our dad are B, so every gene of a child shows where it comes from.

- **One-point:** cut both parents at one random place, and join the left part of mom and the right part of dad.
- **Two-point:** cut at two random places, and take the middle part from dad.
- **Uniform:** toss a coin for every gene.

![15 children of each crossover, and which genes stay together](/imgs/ex07_1_cut_and_mix.png)

**What to look for.**
These three crossovers never make a new gene: every gene of a child is an old gene of a parent in the same place.
With them, new genes come only from mutation.

The curves on the right show which genes stay together.

| Same parent as gene 1 | Gene 2 | Gene 7 | Gene 12 |
|---|---|---|---|
| one-point | 91% | 45% | 0% |
| two-point | 83% | 51% | 100% |
| uniform | 50% | 50% | 50% |

With one-point crossover, neighbours usually stay together, and the two ends never do.
With two-point crossover, the two ends stay together: it treats the genes like a ring.
Uniform crossover does not care about the places at all.
Lesson 7.2 shows when this matters.

**Pyevolve and the books.**
In Pyevolve, both cuts of the two-point crossover are inside the list, so the first and the last gene always come from the same parent.
In some books and libraries a cut can also be at an end of the list, and then the two ends are sometimes separated (exercise 3).

**Exercises** ([solutions](/examples/07_crossover/ex07_solutions.md)):

1. Compute the numbers of one-point crossover by hand: there are 11 places for the cut.
2. How often is a child only a copy of one parent?
   Count it for the three crossovers, and explain the number of two-point crossover.
3. Write the two-point crossover of Luke's book *Essentials of Metaheuristics*: a cut can also be before the first gene.
   What changes in the curve?
4. Set `Consts.CDefG1DBinaryStringUniformProb`, the chance of the coin, to 0.1.
   How many genes of a child come from dad, and how many children are copies?

Filename: `examples/pyevolve_ex07_1_cut_and_mix.py`

```python
{{< include ../../../../examples/pyevolve_ex07_1_cut_and_mix.py >}}
```
