---
title: "3.3: Step callback"
order: 3
---

Look into a running GA: the engine calls your own function, the step callback, in every generation.

**The idea.**
The callback gets the engine, and so the population, the best individual and the statistics.
Use it to print, to store or to plot what happens.
When it returns `True`, the evolution stops.

**What to look for.**
Every 100 generations the callback prints the statistics: the scores (`raw...`), and the values after scaling (`fit...`), which the selection uses.

**Exercises** ([solutions](/examples/03_first_ga/ex03_solutions.md)):

1. Stop the run from the callback as soon as all genes are 0.
2. Store the best and the average score of every generation, and plot both as curves.

Filename: `examples/pyevolve_ex03_3_step_callback.py`

```python
{{< include ../../../../examples/pyevolve_ex03_3_step_callback.py >}}
```
