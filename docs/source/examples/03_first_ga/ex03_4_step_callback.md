---
title: "3.4: Step callback"
order: 4
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex03_4_step_callback.html">Run in the browser</a></p>
```

Look into a running GA: the engine calls your own function, the step callback, in every generation.

**The idea.**
The callback gets the engine, and so the population, the best individual and the statistics.
Use it to print, to store or to plot what happens.
When it returns `True`, the evolution stops.
The GA is the one of lesson 3.2, so only the callback is new.

**What to look for.**
Every 5 generations the callback prints the best string, and you can watch the zeros disappear.

**Exercises** ([solutions](/examples/03_first_ga/ex03_solutions.md)):

1. Remove the stopping rule with `ga.terminationCriteria.clear()`, and stop the run from the callback as soon as all bits are 1.
2. Store the best and the average score of every generation, and plot both as curves.

Filename: `examples/pyevolve_ex03_4_step_callback.py`

```python
{{< include ../../../../examples/pyevolve_ex03_4_step_callback.py >}}
```
