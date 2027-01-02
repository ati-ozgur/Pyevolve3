---
title: "12.2: The thief in the warehouse"
order: 2
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex12_2_thief_in_the_warehouse.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

The thief in the warehouse: what should a GA do with solutions that break a rule?

**One gene means:** load this item into the van (1) or leave it (0).

**The idea.**
The thief of lesson 4.1 is back, now with a van and a warehouse of 100 items.
All items together weigh 5703 kg, and the van carries 1140 kg.
The weight limit is a *constraint*: a rule that every solution must keep.
There are four usual ways to treat a load that is too heavy:

| Way | What happens to a load that is too heavy |
|---|---|
| **score 0** | it is worth nothing |
| **penalty** | every kilo too much costs 5 points |
| **repair** | take the worst items out until it fits, and write the new load into the genome |
| **decoder** | load the chosen items one after the other, and skip those that do not fit |

![The best legal load with the four ways](/imgs/ex12_2_thief_in_the_warehouse.png)

**What to look for.**
The numbers are averages of 30 runs, in percent of the optimum.

| Way | First generation | Generation 50 | Generation 200 |
|---|---|---|---|
| score 0 | 0.00 | 0.00 | 0.00 |
| penalty | 0.00 | 93.65 | 97.13 |
| repair | 94.70 | 100.00 | 100.00 |
| decoder | 89.77 | 98.26 | 98.64 |
| greedy, without a GA | 99.22 | | |

- Random loads hold half of the items, and the van only a fifth of their weight: not one of 100,000 random loads fits.
  So with score 0 all individuals are equally bad, and the GA gets no direction at all.
- The penalty gives a direction: a load with 10 kg too much is better than one with 500 kg too much.
- Repair and decoder never make an illegal load.
  The repair is the best here, because it knows which items are bad.

**Two baselines.**

- The *greedy* rule takes the items with the most value per kilo first.
  It reaches 99.22% at once, more than three of our four GAs.
- *Dynamic programming* computes the optimum, 1660 points, in less than a second.

So nobody needs a GA for this problem, and we use it only because we can check the answer.
With more rules, e.g. several limits at once or items that are only useful together, the exact method becomes too slow, and the GA becomes interesting.

**Exercises** ([solutions](/examples/12_constraints/ex12_solutions.md)):

1. Try the penalties 1, 1.2, 2, 20 and 100 points per kilo.
   Why does the GA never find a legal load with a small penalty?
2. Start with fewer ones: every gene is 1 with a chance of 10% (`share=0.1`).
   Which ways does this help?
3. Sort the items by their value per kilo before the GA starts.
   What does this change for the decoder?

Filename: `examples/pyevolve_ex12_2_thief_in_the_warehouse.py`

```python
{{< include ../../../../examples/pyevolve_ex12_2_thief_in_the_warehouse.py >}}
```
