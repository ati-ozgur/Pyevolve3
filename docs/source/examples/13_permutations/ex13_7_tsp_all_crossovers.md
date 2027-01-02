---
title: "13.7: TSP, all crossovers, many seeds"
order: 7
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex13_7_tsp_all_crossovers.html">Run in the browser</a></p>
```

Run every permutation crossover on one TSPLIB instance, with one or many seeds.

One run of a GA says little, because the next seed can give another winner.
Every run is added to `experiments/results.csv`, which `pyevolve_graph --cd` can read to compare the crossovers.

The default is a short run, one seed on gr21 (optimum 2707); for a comparison use many seeds:

    python examples/pyevolve_ex13_7_tsp_all_crossovers.py
    python examples/pyevolve_ex13_7_tsp_all_crossovers.py --problem fri26 --seeds 31

Filename: `examples/pyevolve_ex13_7_tsp_all_crossovers.py`

```python
{{< include ../../../../examples/pyevolve_ex13_7_tsp_all_crossovers.py >}}
```
