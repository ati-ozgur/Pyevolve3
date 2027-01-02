---
title: "TSP 10: Steel slabs without a TSP file"
order: 2
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex_tsp_10_steel_slabs_direct.html">Run in the browser</a></p>
```

Steel slab sequencing without a TSP file

Same datasets as the previous example (`pyevolve/planning/data/steel/*.csv`), but no `.tsp` file and no distance matrix: the GA evolves a permutation of the slabs and the evaluator (`pyevolve.planning.steel.make_slab_sequence_cost`) computes the transition cost directly from the slab rows.

- the sequence is an **open path** (no cost from the last slab back to the first), as on a caster
- memory is O(n) instead of O(n²), and any `cost(from_slab, to_slab)` function can be plugged in
- only matrix-free crossovers can be used (OX, PMX, Edge, Cycle, POS, ...); the distance-aware ones (Greedy, IGX, SCX, CSOX, SRX, CSRX) need `distance_matrix_list` on the genome

Both bundled transition costs are run: `simple` (symmetric) and `widening` (moving to a wider slab costs 3x).

Filename: `examples/pyevolve_ex_tsp_10_steel_slabs_direct.py`

```python
{{< include ../../../../examples/pyevolve_ex_tsp_10_steel_slabs_direct.py >}}
```
