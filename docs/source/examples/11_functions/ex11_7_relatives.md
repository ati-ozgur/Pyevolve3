---
title: "11.7: The relatives of the GA"
order: 7
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex11_7_relatives.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

The relatives of the GA: evolution strategy, differential evolution and particle swarm.

**One gene means:** one variable of a function, a real number.

**The idea.**
All of them have a population, and they differ in the way they make a new solution:

- **Genetic algorithm:** crossover of two parents, and a small mutation with a fixed step.
- **Evolution strategy (ES):** every individual also has its own step size, and the children inherit it with a small change.
  Good step sizes make good children, so the step size evolves too: this is *self-adaptation* (lesson 10.4).
- **Differential evolution (DE):** the step is the difference of two other individuals.
  If the population is wide, the steps are large, and if it has come together, they are small.
  A child replaces its parent only if it is not worse.
- **Particle swarm (PSO):** nobody dies.
  Every particle flies through the landscape, and it is pulled to its own best place and to the best place of all.

A fourth relative, *ant colony optimization* (ACO), is for tours: ants prefer the steps that were part of good tours before.

![The four functions with two variables, yellow is good, and the cross is the minimum](/imgs/ex11_7_relatives.png)

**What to look for.**
Every method makes 20,000 evaluations with 10 genes.
The minimum of every function is 0, and the table shows the median of 30 runs:

| Method | Sphere | Rosenbrock | Rastrigin | Ackley |
|---|---|---|---|---|
| Genetic algorithm | 0.0000062 | 6.5 | 5 | 0.021 |
| Evolution strategy | 2.5e-32 | 6.2 | 4 | 3.1e-15 |
| Differential evolution | 3.2e-20 | 3.8 | 27 | 1.6e-09 |
| Particle swarm | 1.1e-25 | 2.7 | 7.5 | 2.8e-12 |

- On the sphere and the Ackley function, the three relatives are better by far.
  Their steps get smaller by themselves, and the step of our GA does not.
- On the Rastrigin function with its many pits, the GA is as good as the others.
- So for real numbers, try a relative of the GA too.
  The strength of the GA is that the genome can be anything: a bag, a roster or a tour.

**Exercises** ([solutions](/examples/11_functions/ex11_solutions.md)):

1. In differential evolution, `rate` says how many genes of the child come from the step.
   Try 0.1 and 0.5 on all four functions.
   Why does a small rate help so much on one of them, and not on the Rosenbrock function?
2. In the particle swarm, `inertia` says how much of its speed a particle keeps.
   Try 0.4 and 1.0.
   Which one explores?
3. Could you use the three relatives for the bag of lesson 4.1, or for the tour of lesson 13.3?

Filename: `examples/pyevolve_ex11_7_relatives.py`

```python
{{< include ../../../../examples/pyevolve_ex11_7_relatives.py >}}
```
