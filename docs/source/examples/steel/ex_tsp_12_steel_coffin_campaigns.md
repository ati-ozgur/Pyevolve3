---
title: "TSP 12: Order campaigns, coffin shape"
order: 4
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex_tsp_12_steel_coffin_campaigns.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

Steel order sequencing with rolling campaigns and the coffin shape

Builds on the order-level example (`pyevolve_ex_tsp_11_steel_orders.py`): the GA evolves a permutation of orders, but the evaluator (`pyevolve.planning.steel.OrderCampaignModel`) walks the sequence with **state**, which a TSP edge cost cannot express:

- **campaigns**: the sequence is cut greedily into rolling campaigns (rounds between roll changes); a new campaign starts when the next order would push the campaign above `max_weight`, and every campaign costs `roll_change_cost`; there is no transition penalty across a roll change
- **coffin shape**: within a campaign the widths may rise during the warm-up, which is at most the first `warmup_length` **slabs** (default 5; `None` = unlimited) and ends early at the first narrowing step; after it the campaign is in its body and must only get narrower; each widening in the body costs `coffin_violation_penalty` on top of its width penalty
- **transition penalties** inside a campaign come from the Kosiba, Wright & Cobbs (1992) tables in `pyevolve.planning.steel`: width (looked up in both directions, the coffin rule takes care of widening), thickness and hardness

The rules are a `CampaignRules` object.
The campaign GA starts from `make_sorted_initializator`: a `SORTED_SHARE` of the individuals are sorted by carbon content (carbon contents in a random order) and descending width inside one carbon content, a coffin-friendly start; the rest are random.
For comparison, the same GA is also run on the plain order-level objective (combined penalty, no campaigns, no coffin rule) and its best sequence is scored by the campaign rules: it ignores the coffin and pays for it.
The pieces of an order are identical in the bundled data, so an order is represented by its first piece and its total weight; the model checks this.

Filename: `examples/pyevolve_ex_tsp_12_steel_coffin_campaigns.py`

```python
{{< include ../../../../examples/pyevolve_ex_tsp_12_steel_coffin_campaigns.py >}}
```
