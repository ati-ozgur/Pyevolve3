---
title: "5.2: Why scaling"
order: 2
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex05_2_why_scaling.html">Run in the browser</a></p>
```

Why scaling: when all scores are close together, the roulette wheel hardly prefers the better ones.

**One gene means:** one bit, as in OneMax (lesson 3.1).

**The idea.**
The roulette wheel gives every individual a slice as large as its score.
With the scores 5, 4, 3, 2 and 1, the best one gets a third of the wheel.
Now everybody gets 1000 extra points.
The best one is still 4 points better than the worst one, but the five slices are nearly the same.

*Scaling* computes a new number from the score before the selection: the *fitness*.
The chance to be chosen, in percent:

| Scaling | 1005 | 1004 | 1003 | 1002 | 1001 |
|---|---|---|---|---|---|
| no scaling | 20.0 | 20.0 | 20.0 | 20.0 | 20.0 |
| linear | 24.0 | 22.0 | 20.0 | 18.0 | 16.0 |
| sigma truncation | 32.6 | 26.3 | 20.0 | 13.7 | 7.4 |
| rank | 30.9 | 21.9 | 17.9 | 15.5 | 13.8 |

- **Linear** scaling gives the best one 1.2 times the chance of an average one.
- **Sigma truncation** compares every score with the average, measured in standard deviations.
- **Rank** scaling uses only the place, first to last, and not the score.

The GA then solves OneMax with 50 bits and 1000 extra points, without elitism, so only the selection keeps good individuals.

![The average number of ones in 30 runs](/imgs/ex05_2_why_scaling.png)

**What to look for.**
Without scaling the GA learns nothing: it starts with 25.0 ones and ends with 25.1.
Linear scaling reaches 35.5, and sigma truncation and rank scaling reach 48.7 and 48.5.
The problem is not harder than before: only the selection cannot see the differences any more.

Pyevolve scales by default, with linear scaling, and `ga.setSortType(Consts.sortType["raw"])` switches it off.
Its default selector, linear ranking, uses only the order of the individuals, so you need to think about scaling when you choose the roulette wheel.

**Exercises** ([solutions](/examples/05_fitness/ex05_solutions.md)):

1. Give everybody 0 or 100 extra points instead of 1000.
   Which of the two curves, no scaling or linear, changes?
2. Use tournament selection without scaling.
   How much do the 1000 extra points hurt now?
3. Linear scaling is slow here, because the best one only gets 1.2 times the average (`Consts.CDefScaleLinearMultiplier`).
   Try 1.5 and 2.
   What happens to the chance of the worst one?
4. Your project has a large fixed cost that no solution can avoid.
   What does this do to the roulette wheel?

Filename: `examples/pyevolve_ex05_2_why_scaling.py`

```python
{{< include ../../../../examples/pyevolve_ex05_2_why_scaling.py >}}
```
