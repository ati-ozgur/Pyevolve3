---
title: "8.1: Small and large steps"
order: 1
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex08_1_step_size.html">Run in the browser</a></p>
```

Small and large steps: how far should a mutation move a real number?

**The idea.**
Gaussian mutation adds a random number to a gene.
Small numbers are more likely than large ones, and the *step size* (`gauss_sigma`) says what small means: about two of three steps are shorter than it.
A large step size explores, and a small one exploits.

We look for the point (10, 10, ..., 10) with 10 real genes between -50 and 50.
There is no crossover, so only mutation can move, and it changes one gene per child on average.
We compare three fixed step sizes, and one that starts with 20 and becomes 4% smaller in every generation.

![The distance to the goal with four step sizes](/imgs/ex08_1_step_size.png)

**What to look for.**
The numbers are averages of 30 runs.

| Distance to the goal | Generation 20 | Generation 100 | Generation 200 |
|---|---|---|---|
| small (1) | 51.60 | 26.40 | 3.55 |
| medium (10) | 25.54 | 3.68 | 1.93 |
| large (50) | 34.75 | 14.35 | 8.44 |
| shrinking (from 20) | 23.26 | 0.53 | 0.01 |

- Small steps are safe but slow.
- Large steps are fast at the start, but near the goal nearly every one jumps over it.
- Shrinking steps explore first and exploit later, and they are the best here.

**Pyevolve and the books.**

- In books, the average step of Gaussian mutation is 0, so it goes up as often as down.
  This is also true for the Gaussian mutators of Pyevolve.
  Until version 0.9 the ones for integers had an average step of 2, so old programs without `gauss_mu=0` pushed their genes upwards (exercise 3).
- If a step leaves the range, Pyevolve sets the gene to the limit.
  Luke's book draws a new step instead, so there the genes are not collected at the limits.

**Exercises** ([solutions](/examples/08_mutation/ex08_solutions.md)):

1. Make the steps shrink by 10% and by 1% in every generation instead of 4%.
   What goes wrong?
2. Use a landscape with many valleys: the score of a gene x is ((x - 10) / 5)² + 10 - 10 cos(2π (x - 10) / 5).
   Which step size is the best now?
3. Mutate the integer 0 with `G1DListMutatorIntegerGaussian` 20,000 times.
   What is the average with the default settings, and with `gauss_mu=2`?
   How often does nothing change with `gauss_sigma=1`?

Filename: `examples/pyevolve_ex08_1_step_size.py`

```python
{{< include ../../../../examples/pyevolve_ex08_1_step_size.py >}}
```
