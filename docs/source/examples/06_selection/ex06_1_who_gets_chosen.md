---
title: "6.1: Who gets chosen?"
order: 1
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex06_1_who_gets_chosen.html">Run in the browser</a></p>
```

Who gets chosen: ask each selector 10,000 times, and count how often it chooses each individual.

**The idea.**
Selection decides who becomes a parent.
We take one population of 10 individuals, without any evolution, and only look at the choices.
One individual is much better than the others: the scores are 30, 9, 8, 7, 6, 5, 4, 3, 2 and 1.

- **Roulette wheel:** every individual gets a slice as large as its score.
- **Linear ranking:** only the place counts, and the chance falls in equal steps from the first to the last.
- **Tournament of k:** draw k individuals at random, and the best of them wins.

![How often each individual is chosen](/imgs/ex06_1_who_gets_chosen.png)

**What to look for.**
The blue bars are counted and the orange points are computed, and they agree.

| Chosen | Best one | Second one | Worst one |
|---|---|---|---|
| roulette | 40.0% | 12.0% | 1.3% |
| linear ranking | 15.0% | 13.9% | 5.0% |
| tournament of 2 | 19.0% | 17.0% | 1.0% |
| tournament of 5 | 41.0% | 26.3% | 0.001% |

A selector that prefers the best ones strongly has a high *selection pressure*: it exploits more and explores less.
The roulette wheel sees that 30 is much more than 9, and the others only see that it is the first.
The size of the tournament is the simplest way to set the pressure.

**Exercises** ([solutions](/examples/06_selection/ex06_solutions.md)):

1. Change the best score from 30 to 9.5, and then to 1000.
   Which selectors notice it?
2. Compute by hand how often a tournament of 3 chooses the best one and the worst one.
   Then count it.
3. `GRankBestSelector` always chooses the best one.
   What does crossover do then?
4. Pyevolve has a second tournament, `SelectorRouletteTournament`.
   Count its choices with a pool of 2: what is different?

Filename: `examples/pyevolve_ex06_1_who_gets_chosen.py`

```python
{{< include ../../../../examples/pyevolve_ex06_1_who_gets_chosen.py >}}
```
