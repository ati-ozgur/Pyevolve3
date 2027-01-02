---
title: "9.5: Stop without improvement"
order: 5
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex09_5_no_improvement.html">Run in the browser</a></p>
```

Stop the GA when the best tour no longer improves: `GSimpleGA.NoImprovementCriteria` on berlin52.

The criterion stops a run when its best raw score has not improved for *noimprovement_generations* generations, here called the patience; `setGenerations` remains the upper limit:

    ga.setGenerations(1200)
    ga.setParams(noimprovement_generations=100)
    ga.terminationCriteria.set(GSimpleGA.NoImprovementCriteria)

The example solves the TSPLIB instance berlin52 (optimum 7542) with 100 tours, at most 1200 generations, several patiences and two selectors.
All runs of a selector use the same seed, so a stopped run is the beginning of the full run, and the last column shows what the full run still finds after the stop:

    selector    patience  stopped at  last improvement  tour length  full run finds
    ranking           50         314               264        16711    17.2% shorter
    ranking          100         364               264        16711    17.2% shorter
    ranking          200        1200              1116        13837     0.0% shorter
    ranking          300        1200              1116        13837     0.0% shorter
    ranking         none        1200              1116        13837     0.0% shorter
    tournament        50         509               459         8539     1.3% shorter
    tournament       100         559               459         8539     1.3% shorter
    tournament       200         845               645         8442     0.2% shorter
    tournament       300        1187               887         8425     0.0% shorter
    tournament      none        1200               887         8425     0.0% shorter

**Advice: choose the patience carefully.**
With linear ranking (the default selector) and a patience of 100, the rule stopped as intended, but the longer run still found a tour about 17% shorter.
Even 100 generations without improvement did not mean the search was finished.

- The loss depends on the seed and on the GA: over the seeds 1-10 with a patience of 100, the full run found tours 0.6% to 18.3% shorter with linear ranking (10.9% on average), but only 0% to 3.9% shorter with the tournament (0.6% on average).
- Test a few patiences, e.g. 100, 200 and 300, with several seeds on your own problem, and compare them with full runs before you fix one.
- A GA that is still improving at the generation limit, like the one with linear ranking here, needs more generations or a stronger selection, not an earlier stop.
- A stop does not mean that the optimum was found: the best tour of the table is still 12% longer than the optimum.

Filename: `examples/pyevolve_ex09_5_no_improvement.py`

```python
{{< include ../../../../examples/pyevolve_ex09_5_no_improvement.py >}}
```
