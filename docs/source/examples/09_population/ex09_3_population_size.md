---
title: "9.3: Population size or generations?"
order: 3
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex09_3_population_size.html">Run in the browser</a></p>
```

Population size or generations: how should a GA spend its evaluations?

**The idea.**
In real projects, the evaluation of an individual often costs the most time.
So the fair question is not "how many individuals?", but "how do I spend 6,000 evaluations?".
We can use 10 individuals for 600 generations, 1,000 individuals for 6 generations, or something between them.

We compare seven sizes on two problems with 40 bits, in 30 runs:

- **OneMax:** the more ones, the better.
- **traps:** 10 groups of 4 bits that only pay off together (lesson 7.2).

![The result of every population size](/imgs/ex09_3_population_size.png)

**What to look for.**

| Score in % of the optimum | 10 | 20 | 50 | 100 | 200 | 500 | 1000 |
|---|---|---|---|---|---|---|---|
| OneMax | 100.0 | 100.0 | 100.0 | 100.0 | 99.9 | 94.0 | 85.3 |
| traps | 85.8 | 86.7 | 91.7 | 93.2 | 92.5 | 84.2 | 76.5 |

- A small population exploits: it has many generations, but it sees only a few different individuals.
  For an easy problem this is enough.
- A large population explores, but it has too few generations to use what it finds.
- The traps need the middle: enough different individuals to contain the good groups, and enough generations to collect them.

**Exercises** ([solutions](/examples/09_population/ex09_solutions.md)):

1. Use 2,000 evaluations, and then 30,000 for the traps.
   Where is the best size now?
2. Switch mutation off (rate 0).
   Which sizes suffer?
3. How long does one evaluation take in your own project, and how many can you afford?

Filename: `examples/pyevolve_ex09_3_population_size.py`

```python
{{< include ../../../../examples/pyevolve_ex09_3_population_size.py >}}
```
