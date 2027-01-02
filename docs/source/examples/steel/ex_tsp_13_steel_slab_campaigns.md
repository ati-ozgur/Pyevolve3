---
title: "TSP 13: Slab campaigns, coffin shape"
order: 5
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex_tsp_13_steel_slab_campaigns.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

Steel slab sequencing with rolling campaigns, the coffin shape and a warm-up counted in slabs

Same rules as `pyevolve_ex_tsp_12_steel_coffin_campaigns.py`, but the genome is a permutation of **slabs**, so the model can score split orders (a few slabs of an order in a campaign's warm-up and the rest later, or an order spread over two campaigns), although the operators below never split one.
The evaluator is `pyevolve.planning.steel.SlabCampaignModel`:

- **campaigns**: a new campaign starts when the next slab would push the campaign above `max_weight`; every campaign costs `roll_change_cost` and there is no transition penalty across a roll change
- **coffin shape**: the first `warmup_length` slabs of a campaign may widen (the warm-up ends early at the first narrowing step); after that every widening costs `coffin_violation_penalty` on top of its width penalty
- **transition penalties** come from the Kosiba, Wright & Cobbs (1992) tables in `pyevolve.planning.steel` (width, thickness, hardness)

Operators that keep orders mostly together, so the GA does not have to rediscover them:

- `make_sorted_initializator(unit="slab")`: whole orders as blocks; a share of the individuals sorted by carbon content (carbon contents in a random order) and descending width, the rest in a random order
- `make_order_crossover`: a permutation crossover applied to the parents' order sequences; children keep every order as one block
- `make_run_mutator`: ISM, the standard insertion mutation `G1DListMutatorInsertion`, applied to the runs of one order, so it moves one order between two others and never splits an order (the mutator of example 14)

With these operators no order is ever split; up to version 0.8 the example also used `make_block_move_mutator` and the single-slab insertion mutator, which split orders.

The example compares the library's 31 permutation crossovers (`CROSSOVERS`: PMX, OX, OX2, CX, CX1, POS, MPX, ERX, EPMX, GX, IGX, SCX, CutCrossfill, OX6, HX, SRX, PropMC, TPX, CSOX, CSRX, ICX, CX2, UPMX, PPX, UPPX, PBX, DPX, GSX, UHX, EAX, GPX2 from `pyevolve.planning.PERMUTATION_CROSSOVERS`) wrapped by `make_order_crossover`; the distance-aware ones (GX, IGX, SCX, CSOX, SRX, CSRX, DPX, UHX, EAX, GPX2) get the model's order-to-order `distance_matrix` (the transition penalties plus the expected cost of a carbon change when heats are scored).
The row `none` is a baseline without recombination (the children are copies of the parents): a crossover only helps if it beats `none`.
Every crossover runs once per seed in `SEEDS` and the table shows the mean and best campaign cost.

Two GA setups (`SETUPS`) are compared:

- **sorted start**: 20% sorted individuals, the GA's default selection (linear ranking, `SelectionRank.SelectorLinearRanking`), crossover rate 0.5
- **random start**: no sorted individuals, tournament selection (pool of 3), crossover rate 0.9; worse schedules, but a setup where the crossover shapes the result, so it measures the crossovers

The runs are independent, so they run in parallel processes (`run_parallel`, `WORKERS`; `1` = one after another); every run seeds its own random numbers, so the results do not depend on the number of workers.
Shorten `CROSSOVERS`, `SEEDS`, `SETUPS` or `GENERATIONS` for a quick run, or add the 2000-slab dataset to `DATASETS`.

The pieces of an order are identical in the bundled data, so the penalties are order-to-order matrices indexed through each slab's order; the model checks this.

Filename: `examples/pyevolve_ex_tsp_13_steel_slab_campaigns.py`

```python
{{< include ../../../../examples/pyevolve_ex_tsp_13_steel_slab_campaigns.py >}}
```
