---
title: "4.3: The deepest point of the lake"
order: 3
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex04_3_deepest_point.html">Run in the browser</a></p>
```

A boat with a sonar looks for the deepest point of a lake of 10 km x 10 km.

**One gene means:** one coordinate, a real number in km.
The genome is a `G1DList` of two genes, east and north, so every genome is one point on the lake.

**The idea.**
The score is the depth at this point.
A mutation moves a point a little to the east, west, north or south.
The lake has a trap: a wide basin of 60 m, and far away from it a narrow hole of 92 m.

![The population in the generations 0, 5 and 20: the run above finds the narrow hole, the run below ends in the wide basin](/imgs/ex04_3_deepest_point.png)

**What to look for.**
At first the points are everywhere (*exploration*), and then they move together (*exploitation*).
The GA finds the deep hole in 18 of 30 runs.
In the other runs the points gather in the wide basin too early, and a small step cannot leave it.
The basin is a *local optimum*.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. Try populations of 20, 80 and 160 points.
   How often does the GA find the hole?
2. Switch the mutation off.
   Which points can the GA still reach with crossover alone?
3. Try steps of 0.05 km and of 5 km.
   Which one finds the hole more often?

Filename: `examples/pyevolve_ex04_3_deepest_point.py`

```python
{{< include ../../../../examples/pyevolve_ex04_3_deepest_point.py >}}
```
