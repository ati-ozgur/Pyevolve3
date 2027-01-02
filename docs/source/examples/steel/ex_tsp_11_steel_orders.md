---
title: "TSP 11: Steel orders"
order: 3
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex_tsp_11_steel_orders.html">Run in the browser</a></p>
```

Steel order sequencing: evolve orders instead of slabs

In the bundled steel datasets (`pyevolve/planning/data/steel/*.csv`) every order has 10 pieces, identified by the `piece_id` prefix (`"12_118"` is a piece of order `12`).
Its pieces are identical, so they cost nothing to cast one after another and stay together in a good sequence anyway.

Instead of a permutation of 800/2000 slabs, the GA evolves a permutation of the 80/200 **orders** (`pyevolve.planning.steel.SlabOrders` groups the slabs, `make_order_sequence_cost` scores an order permutation):

- each order keeps its pieces in file order; the cost inside an order is a constant computed once
- the evaluator adds the transition cost from the last piece of an order to the first piece of the next one, which is exact even when the pieces of an order differ
- the sequence is an open path, as in the previous example, and the best order sequence is expanded back to slabs

The search space shrinks from 800! (2000!) to 80! (200!) and every evaluation is 10x cheaper, so with the same GA settings the result is far better than sequencing slabs directly.

Filename: `examples/pyevolve_ex_tsp_11_steel_orders.py`

```python
{{< include ../../../../examples/pyevolve_ex_tsp_11_steel_orders.py >}}
```
