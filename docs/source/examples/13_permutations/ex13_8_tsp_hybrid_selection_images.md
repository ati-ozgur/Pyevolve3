---
title: "13.8: TSP, hybrid selection, coordinates"
order: 8
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex13_8_tsp_hybrid_selection_images.html">Run in the browser</a></p>
```

Hybrid selection for the travelling salesman problem, with the coordinates of the cities.

This is the program of lesson 13.9 for eil51 (51 cities, optimum 426).
It also gives the coordinates to the GA, so with `save_images=True` it can draw the best tours.

**What to look for.**

- It runs 31 crossovers with 30 seeds each, and writes one file per run into the folder `experiments`.
- Every line of a file is the best length of one generation.
- `GENERATION_COUNT` is only 3, so that you can try the program in a few seconds.
  For a real experiment, use about 1000.

Filename: `examples/pyevolve_ex13_8_tsp_hybrid_selection_images.py`

```python
{{< include ../../../../examples/pyevolve_ex13_8_tsp_hybrid_selection_images.py >}}
```
