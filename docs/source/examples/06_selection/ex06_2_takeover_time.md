---
title: "6.2: Takeover time"
order: 2
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex06_2_takeover_time.html">Run in the browser</a></p>
```

Takeover time: how fast do copies of the best individual fill the whole population?

**One gene means:** the name of the individual.
The 100 individuals are the numbers 1 to 100, and the number is also the score.

**The idea.**
We switch off crossover and mutation, so nothing new can appear, and only selection works.
Elitism stays on, so the best one never gets lost.
After some generations everybody is a copy of number 100.
This number of generations is the *takeover time*, a measure of the selection pressure.

![Copies of the best one, and different individuals, average of 30 runs](/imgs/ex06_2_takeover_time.png)

**What to look for.**
Over 30 seeds:

    roulette         takeover in 16 of 30 runs, after 105.2 generations
    linear ranking   takeover in 30 of 30 runs, after  20.3 generations
    tournament of 2  takeover in 30 of 30 runs, after  10.0 generations
    tournament of 3  takeover in 30 of 30 runs, after   6.4 generations
    tournament of 5  takeover in 30 of 30 runs, after   4.6 generations

The right picture shows the other side: the *diversity*, here the number of different individuals.
After 5 generations a tournament of 5 has only 1 left, and linear ranking still has 21.
A GA needs different parents, because crossover can only mix what is there.
In a real GA, crossover and mutation bring new individuals, and the selection removes them again: the two must be in balance.

The roulette wheel starts fast and then gets slow: when only 99 and 100 are left, their slices are nearly the same (lesson 5.2).

**Exercises** ([solutions](/examples/06_selection/ex06_solutions.md)):

1. For a tournament of k and n individuals there is an estimate: (ln n + ln ln n) / ln k generations (Goldberg and Deb 1991).
   How good is it here?
2. Use 1,000 individuals instead of 100.
   Does the takeover need 10 times longer?
3. Switch off elitism.
   How often does the population lose its best individual?

Filename: `examples/pyevolve_ex06_2_takeover_time.py`

```python
{{< include ../../../../examples/pyevolve_ex06_2_takeover_time.py >}}
```
