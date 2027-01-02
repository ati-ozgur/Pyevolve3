---
title: "13.9: TSP, hybrid selection, distances"
order: 9
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex13_9_tsp_hybrid_selection.html">Run in the browser</a></p>
```

Hybrid selection: a GA that changes its selector during the run.

**The idea.**
Different selectors are good at different times of a run.
So this GA has several selectors, and a *controller* chooses one of them in every generation.
The controller calculates a number between 0 and 1: up to 0.7 it uses the balance selector of lesson 13.6, up to 0.8 a tournament, and above that a selection by rank.

`STRATEGY` says how the number is calculated:

- `deterministic`: it grows with the time, as in this example
- `entropy` and `fuzzy`: it depends on the diversity of the population
- `adaptive`, `qlearning` and `bandit`: it depends on the success of the last generations
- `selfadaptive`: it is the average of a number that every individual carries

In lesson 10.4, the first one is the simple schedule, and the others are adaptive or self-adaptive control.

**What to look for.**

- The instance is br17, with 17 cities and the optimum 39.
  The way from A to B can be longer than the way back, so it gives only distances and no map.
- The program runs 31 crossovers with 30 seeds each, and writes one file per run into the folder `experiments`.
- `GENERATION_COUNT` is only 3, so that you can try the program in a few seconds.
  For a real experiment, use about 1000.

Filename: `examples/pyevolve_ex13_9_tsp_hybrid_selection.py`

```python
{{< include ../../../../examples/pyevolve_ex13_9_tsp_hybrid_selection.py >}}
```
