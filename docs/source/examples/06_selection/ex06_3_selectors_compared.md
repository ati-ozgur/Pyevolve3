---
title: "6.3: Selectors compared"
order: 3
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex06_3_selectors_compared.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

Selectors compared: the same GA with seven selectors, from weak to strong, on a tour of 52 places in Berlin.

**One gene means:** the next place to visit, as in the tour of ten cities (lesson 4.4).
The problem is `berlin52` from TSPLIB, a well-known collection, and its shortest tour has the length 7542.
Order crossover (OX) and the inversion of a part keep every tour valid; the chapter about permutations explains them.

**The idea.**
Lesson 6.2 showed that strong selection makes everybody the same.
Does this matter when crossover and mutation bring new tours?
Each selector gets 30 runs with 80 tours and 500 generations.

![The shortest tour and the number of different tours, average of 30 runs](/imgs/ex06_3_selectors_compared.png)

**What to look for.**

| Selector | Length after 50 generations | after 100 | after 500 | Different tours after 100 |
|---|---|---|---|---|
| roulette | 22226 | 20856 | 17464 | 79 |
| linear ranking | 19734 | 18222 | 14738 | 79 |
| tournament of 2 | 16926 | 14493 | 10723 | 79 |
| tournament of 3 | 14098 | 11366 | **9050** | 47 |
| tournament of 5 | **12969** | **11330** | 9235 | 15 |
| tournament of 20 | 14045 | 12435 | 9925 | 5 |
| always the best | 20550 | 17836 | 11652 | 3 |

- **Too little pressure** (roulette, linear ranking): the population stays diverse, but it hardly uses what it has found.
- **Too much pressure** (tournament of 20, always the best): soon all tours are nearly the same, and crossover has nothing to mix.
- **The best results are in the middle**, with a tournament of 3 or 5.

The roulette wheel is the weakest one, because the lengths of the tours are close together (lesson 5.2).
Nobody reaches 7542 here: the chapter about permutations shows better crossovers.

**Exercises** ([solutions](/examples/06_selection/ex06_solutions.md)):

1. You only have time for 50 generations.
   Which selector do you take, and is it the best one for 500 generations too?
2. Use 10 times more mutation (0.2 instead of 0.02).
   Is too much pressure still a problem?
3. Your article compares two selectors with one run each.
   What is wrong with this?

Filename: `examples/pyevolve_ex06_3_selectors_compared.py`

```python
{{< include ../../../../examples/pyevolve_ex06_3_selectors_compared.py >}}
```
