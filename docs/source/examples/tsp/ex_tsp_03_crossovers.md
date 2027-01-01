---
title: "TSP 3: PMX, IGX and Greedy crossover"
order: 3
---

Solve the same random cities with three permutation crossovers: PMX, IGX and Greedy (GX).

Everything else is equal: the cities, the displacement mutator and the seed.
PMX only looks at the two parents, while IGX and Greedy also use the distances between the cities.

Run all three, or only some of them:

    python examples/pyevolve_ex_tsp_03_crossovers.py
    python examples/pyevolve_ex_tsp_03_crossovers.py PMX IGX

Filename: `examples/pyevolve_ex_tsp_03_crossovers.py`

```python
{{< include ../../../../examples/pyevolve_ex_tsp_03_crossovers.py >}}
```
