---
title: "13.4: TSP, linear ranking selector"
order: 4
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex13_4_tsp_linear_ranking.html">Run in the browser</a></p>
```

The travelling salesman problem with random cities, and with a selector that we choose.

**What to look for.**

- A `problem_name` with the word "random" makes random cities instead of loading an instance, so no optimum is known.
- `selection_method` takes any selector, here `SelectorLinearRanking`.
  It looks only at the rank of an individual and not at its score (lesson 6.1).
- The program draws the tour into the folder `tsp_img`.

Replace the selector by `SelectorTournament` from `pyevolve.selections.Selectors`, and compare several seeds (`random_seed`), not only one run.

Filename: `examples/pyevolve_ex13_4_tsp_linear_ranking.py`

```python
{{< include ../../../../examples/pyevolve_ex13_4_tsp_linear_ranking.py >}}
```
