---
title: "TSP 5: All crossovers, many seeds"
order: 5
---

Run every permutation crossover on one TSPLIB instance, with one or many seeds.

One run of a GA says little, because the next seed can give another winner.
Every run is added to `experiments/results.csv`, which `pyevolve_graph --cd` can read to compare the crossovers.

The default is a short run, one seed on gr21 (optimum 2707); for a comparison use many seeds:

    python examples/pyevolve_ex_tsp_05_crossovers_many_seeds.py
    python examples/pyevolve_ex_tsp_05_crossovers_many_seeds.py --problem fri26 --seeds 31

Filename: `examples/pyevolve_ex_tsp_05_crossovers_many_seeds.py`

```python
{{< include ../../../../examples/pyevolve_ex_tsp_05_crossovers_many_seeds.py >}}
```
