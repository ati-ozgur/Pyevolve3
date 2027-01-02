---
title: "8.2: The mutation rate"
order: 2
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex08_2_mutation_rate.html">Run in the browser</a></p>
```

The mutation rate: how many genes should a mutation change?

**The idea.**
The mutation rate is the chance that a gene mutates.
We run the same GA with eight rates, from 0.0003 to 0.5.
The problem is OneMax with 100 bits: the more ones, the better.
A run has 50 individuals and 50 generations, and every point is the average of 20 runs.

![The result with every mutation rate](/imgs/ex08_2_mutation_rate.png)

**What to look for.**

| Ones at the end | 0.0003 | 0.001 | 0.003 | 0.01 | 0.03 | 0.1 | 0.3 | 0.5 |
|---|---|---|---|---|---|---|---|---|
| with crossover | 98.2% | 99.2% | 99.8% | 99.7% | 91.7% | 77.2% | 68.6% | 67.0% |
| without crossover | 69.4% | 74.2% | 80.0% | 84.3% | 82.9% | 77.2% | 70.0% | 67.2% |

- A rate that is too low finds too few new genes, and the search is slow.
- A rate that is too high destroys good individuals faster than selection collects them.
  With 0.5, every child is a completely random individual, so the GA is only a random search.
- The best rates are near 1 / number of genes, here 0.01: one mutation per child on average.
  This is a well-known rule of thumb and a good first try, but not a law.
- With crossover, a low rate does little harm, because crossover does most of the work here.

**Pyevolve and the books.**
In books, the mutation rate is the chance of each gene, and `ga.setGeneMutationRate(0.01)` does this.
The older `ga.setMutationRate(0.01)` does it only if the rate times the number of genes is below 1.
Here it is 1, so every child gets exactly one mutation (exercise 2).
The page [What does the mutation rate mean?](/mutation_rate.md) explains the difference.

**Exercises** ([solutions](/examples/08_mutation/ex08_solutions.md)):

1. Use 20 bits instead of 100.
   Where are the best rates without crossover now?
2. Compare `setGeneMutationRate(0.01)`, `setGenomeMutationCount(1)` and `setMutationRate(0.01)`.
   How many children get no mutation at all?
3. Switch elitism off with `ga.setElitism(False)` and try the rates again.
   Which rates suffer most?

Filename: `examples/pyevolve_ex08_2_mutation_rate.py`

```python
{{< include ../../../../examples/pyevolve_ex08_2_mutation_rate.py >}}
```
