---
title: "4.6: A PC for 1,000 euros"
order: 6
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex04_6_pc.html">Run in the browser</a></p>
```

Build the best PC for games for 1,000 euros: a processor, a graphics card, memory, a disk, a screen and a case.

**One gene means:** the chosen part.
Every gene has its own list of possible values: gene 1 is one of 5 processors, gene 3 one of 4 memory sizes.
In Pyevolve these lists are called *alleles* (`GAlleles`), and a gene can hold any Python object, here a tuple with name, price and points.

**The idea.**
The slower one of processor and graphics card decides how fast a game runs, so both must fit together.
The other parts add a few points, and a PC that is too expensive scores 0.
All prices and points are invented.

**What to look for.**
Only 4,800 PCs are possible, so we can try them all: the best one has 90 points and costs 990 euros.
The GA finds it in 24 of 30 runs, and the other runs end with 88 or 89 points.
The initializator and the mutator know the alleles, so a processor never lands in the place of the disk.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. Go through the parts in the order of the list, and always buy the most expensive one that still fits the budget.
   How good is this PC, and what is wrong with it?
2. Try the budgets 400, 700, 1,300 and 2,300 euros.
   Which one is the most difficult for the GA, and why?
3. What goes wrong with the default mutator of `G1DList`, which swaps two genes?

Filename: `examples/pyevolve_ex04_6_pc.py`

```python
{{< include ../../../../examples/pyevolve_ex04_6_pc.py >}}
```
