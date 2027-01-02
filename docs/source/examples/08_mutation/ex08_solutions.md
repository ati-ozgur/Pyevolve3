---
title: "Solutions of chapter 8"
order: 4
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex08_solutions.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

Solutions of the exercises of chapter 8, mutation.

**8.1, exercise 1: too fast and too slow.**
With 10%, the steps are too small before the goal is near: the distance stays at 22.03 after generation 100.
With 1%, the steps are still large at the end, and the distance is 1.10 (4%: 0.01).
The right speed depends on the number of generations, so it is one more setting to choose.

**8.1, exercise 2: many valleys.**
The medium steps are the best (9.13), and the shrinking steps end at 16.35.
The deepest valley has the score 0, and the next valley is 5 away.
Small steps cannot jump over the hill between two valleys, so they stay where they are (128.48).
The shrinking steps could jump at the start, but after generation 100 they are too small and nearly nothing changes any more (17.64 and 16.35).
So the best step size depends on the landscape, and on this one it pays to go on exploring.

**8.1, exercise 3: integer steps.**
With the default settings the average is 0.11, which is nearly 0 for steps of about 10.
With `gauss_mu=2` it is 2.03, so the mutation pushes every gene upwards.
With a step size of 1, nothing changes in 38.2% of the cases: the step is a real number, and every step shorter than 0.5 is rounded to 0.
Until version 0.9 the fraction was cut off, and then it was 68%.
So leave `gauss_mu` at 0, and choose a step size larger than 1, or more mutations.

**8.2, exercise 1: fewer genes.**
The best rates are 0.01 and 0.03 (100%), and 0.1 is nearly as good (99.0%), although it was far too high for 100 bits.
The rule says 1 / 20 = 0.05, which lies between them.
So the best rate goes up when the number of genes goes down: never copy a rate from an article without looking at the length.

**8.2, exercise 2: three settings.**
With the chance per gene, 36.8% of the children get no mutation, and others get two or more.
With the other two settings every child gets exactly one.
With crossover the results are 99.7, 99.0 and 99.0, and without crossover 84.3, 85.9 and 85.9.
`setMutationRate(0.01)` gives the same results as one mutation per child, because 0.01 x 100 = 1.
The difference is small here, but write in an article which setting you used.

**8.2, exercise 3: without elitism.**
High rates suffer most: with crossover, 0.1 falls from 77.2% to 70.2% and 0.5 from 67.0% to 61.1%.
Low rates lose only about half a point, because many children are still good copies of their parents.
Elitism keeps one good individual safe from mutation, so it hides a rate that is too high.

**8.3, exercise 1: the population size without mutation.**
With 20 individuals the search stops at 82.8 ones, with 50 at 97.7, and with 200 it reaches 100.0.
Without mutation, all genes must come from the first population, and small populations lose more of them by chance.
So mutation is also an insurance for small populations.

**8.3, exercise 2: more time for mutation.**
Nearly: it has 99.9 ones after 400 generations.
Mutation alone can reach every solution, it only needs more time.
Crossover alone cannot, however long it runs.

**8.3, exercise 3: the default mutator.**
With the default mutator (swap), a gene is 36.7 away from its goal on average, and with `G1DListMutatorIntegerRange` only 12.2.
Swap brings 0.0 new numbers, and the other one 7.1 of 20.
So always choose a mutator that fits your genes.
Pyevolve prints a warning here, because a `G1DList` of numbers uses the default mutator.

Filename: `examples/pyevolve_ex08_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex08_solutions.py >}}
```
