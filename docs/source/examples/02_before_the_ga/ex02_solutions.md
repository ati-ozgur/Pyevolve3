---
title: "Solutions of chapter 2"
order: 4
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex02_solutions.html">Run in the browser</a></p>
```

Solutions of the exercises of chapter 2, random search, hill climbing and simulated annealing.

**2.1, exercise 1: more time.**

| Evaluations | Search | One hill | Many hills | Needle | Deceptive |
|---|---|---|---|---|---|
| 200 | hill climbing | 98% | 24% | 15% | 15% |
| 200 | with restarts | 76% | 58% | 23% | 19% |
| 2,000 | hill climbing | 100% | 22% | 59% | 18% |
| 2,000 | with restarts | 100% | 100% | 92% | 89% |

Hill climbing that is stuck on a small hill stays there, and more time does not help.
The restarts use the time for new chances.
Only on the needle does the long climb get better too, because on flat land it just walks around.

**2.1, exercise 2: the needle.**
One look misses with the chance 1 - 21/10000 = 0.9979, and 200 looks all miss with 0.9979^200 = 0.66.
So the chance to find it is 34%, as in the table.

**2.1, exercise 3: your own problem.**
For a shopping bag, a place is a bag, and a neighbour is the bag with one thing more or less.
Most real problems have many hills, and a few of them have parts that are deceptive.

**2.2, exercise 1: no step at all.**
It would look at the same place 200 times, and learn nothing.
`neighbour` draws again until the place is another one, so with a step size of 0 it would never end.

**2.2, exercise 2: two step sizes.**

| Landscape | Step 100 | Step 1,000 | Two step sizes |
|---|---|---|---|
| One hill | 98% | 70% | 100% |
| Many hills | 24% | 63% | 95% |
| Needle | 15% | 36% | 27% |
| Deceptive | 15% | 6% | 20% |

It is better on all landscapes but the needle, where only exploration counts.
The small steps climb, and the large ones jump to another hill.
A GA does something similar: mutation makes the small steps, and crossover can make the large ones.

**2.3, exercise 1: constant temperatures.**

| Temperature | Average tour |
|---|---|
| from 300 to 3 | 7896 |
| always 300 | 15124 |
| always 30 | 7821 |
| always 3 | 8184 |
| from 100 to 10 | 7772 |

If it is always hot, the search never settles down, and if it is always cold, it is nearly hill climbing.
A constant temperature of 30 is as good as our cooling.
But we had to find this number first, and a wrong one is very bad.
With cooling, the search comes through the good temperatures in any case, and with a better start and end it wins.

**2.3, exercise 2: ten short climbs.**
No: the best of ten short climbs is 8362 on average, and one long climb gives 8298.
Good tours are hard to find from a random start, so here it is better to leave a local optimum slowly than to forget everything.

Filename: `examples/pyevolve_ex02_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex02_solutions.py >}}
```
