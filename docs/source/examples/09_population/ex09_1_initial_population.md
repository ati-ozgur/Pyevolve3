---
title: "9.1: Initial population"
order: 1
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex09_1_initial_population.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

The initial population: does a good start help?

**The idea.**
Usually the first population is random.
But often a simple rule gives a good solution at once, and the GA can start from it.
For a tour through cities, the *greedy* rule goes always to the nearest city that is not visited yet.

We look for a short tour through the 52 places of berlin52 (optimum 7542) with 100 individuals, and compare four starts:

- **random:** 100 random tours
- **one greedy tour:** the greedy tour from city 1, and 99 random tours
- **52 greedy tours:** one from every city, and 48 random tours
- **100 copies:** only copies of the same greedy tour

`ga.getPopulation().setInitialPopulation(individuals)` gives individuals to the first population, and the initializator makes the rest.

![The best tour with four starts](/imgs/ex09_1_initial_population.png)

**What to look for.**
The numbers are averages of 30 runs.

| Start | First generation | Generation 50 | Generation 300 |
|---|---|---|---|
| random | 25516 | 14571 | 8886 |
| one greedy tour | 8980 | 8691 | 7983 |
| 52 greedy tours | 8181 | 8019 | 7696 |
| 100 copies | 8980 | 8437 | 8051 |

- A good start saves many generations: after 300 generations, the random start is only as good as one greedy tour at the beginning.
- Many *different* good tours are the best start, because crossover can combine them.
- Copies exploit without exploring: they are fast for 50 generations, and then slower than one greedy tour with random ones.

In an article, compare your GA also with the greedy rule alone.
Otherwise nobody can see what the GA adds.

**Exercises** ([solutions](/examples/09_population/ex09_solutions.md)):

1. Give every start 1,200 generations.
   Does the random start catch up?
2. Start with one greedy tour, and count in every generation how many tours share more than half of their steps with it.
   When does it own the population?
3. Which simple rule gives a first solution for your own project?

Filename: `examples/pyevolve_ex09_1_initial_population.py`

```python
{{< include ../../../../examples/pyevolve_ex09_1_initial_population.py >}}
```
