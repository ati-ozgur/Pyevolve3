---
title: "13.10: CVRP, hybrid selection"
order: 10
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex13_10_cvrp_hybrid_selection.html">Run in the browser</a></p>
```

Vehicle routing (CVRP): several vans bring goods from one depot to all customers.

**One gene means:** the customer who comes next.

**The idea.**
Every customer orders some goods, and every van has a limit (its *capacity*).
The genome is one long tour through all customers.
The fitness function cuts it into routes: when the goods of the next customer do not fit any more, the van goes back to the depot, and a new route starts.
So this is a *decoder* (lesson 12.2), and no genome can overload a van.

The program uses the hybrid selection of lesson 13.9 on A-n33-k5: 32 customers, one depot and 5 vans, and the shortest known solution is 661 long.

**What to look for.**

- All permutation crossovers and mutations work without a change, because the genome is still a permutation.
- It runs 11 crossovers with 30 seeds each, and writes one file per run into the folder `experiments`.
- `GENERATION_COUNT` is only 3, so that you can try the program in a few seconds.
  For a real experiment, use about 1000.

Filename: `examples/pyevolve_ex13_10_cvrp_hybrid_selection.py`

```python
{{< include ../../../../examples/pyevolve_ex13_10_cvrp_hybrid_selection.py >}}
```
