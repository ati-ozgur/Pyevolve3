---
title: "TSP 9: Steel slabs as a TSP"
order: 1
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex_tsp_09_steel_slabs.html">Run in the browser</a></p>
```

Steel slab sequencing as a TSP

The bundled steel datasets (`pyevolve/planning/data/steel/*.csv`, 800 and 2000 slabs) are converted into TSPLIB files with `pyevolve.planning.steel` and the slab order is then optimized by the GA.
Each slab is a city; the distance from slab `a` to slab `b` is the cost of processing `b` right after `a`.

Two transition costs are compared:

- `simple`: weighted width/thickness/carbon content differences (a symmetric `TSP`)
- `widening`: the same, but moving to a wider slab costs 3x as much as moving to a narrower one (an `ATSP`)

The `.tsp` files are written to `./steel_tsp` in the current working directory (the 2000-slab `ATSP` file is about 17 MB) and read back with the TSPLIB parser.
The GA minimizes the length of the closed tour, the same objective as the other TSP examples.

Filename: `examples/pyevolve_ex_tsp_09_steel_slabs.py`

```python
{{< include ../../../../examples/pyevolve_ex_tsp_09_steel_slabs.py >}}
```
