---
title: "12.6: Several objectives"
order: 6
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex12_6_several_objectives.html">Run in the browser</a></p>
```

Several objectives: what if we want two things at the same time?

**One gene means:** take this item (1) or leave it (0), as in lesson 4.1.

**The idea.**
The thief of lesson 4.1 may carry 20 kg and wants a valuable bag, but now also a quiet one.
Every item makes some noise, and the quietest bag is not the most valuable one.
A GA needs one score, so we add both objectives:

score = (1 - share) x value / 5050 + share x (1 - noise / 58)

- The value is divided by 5050, the best possible value, and the noise by 58, the noise of all items together.
  Without this, the larger numbers would decide alone (exercise 1).
- The *share* says how important the noise is, from 0 (not at all) to 1 (only the noise counts).

This is the *weighted sum*.
It gives one answer for one share, so we run the GA for 21 shares.

![Every grey dot is a bag that is light enough](/imgs/ex12_6_several_objectives.png)

**What to look for.**

| Share of the noise | Value in euros | Noise |
|---|---|---|
| 0.00 | 5050 | 21 |
| 0.35 | 4850 | 16 |
| 0.40 | 4700 | 13 |
| 0.55 | 4400 | 10 |
| 0.70 | 3450 | 5 |
| 0.85 | 3050 | 4 |
| 0.90 | 1400 | 1 |
| 0.95 | 450 | 0 |

- There is no best bag any more.
  The orange dots are the *Pareto front*: for each of them, no other bag is at least as good in both objectives and better in one.
- Choosing one of them is the decision of a person, and the GA only shows what is possible.
  Here 650 euros less make the bag more than twice as quiet (from 21 to 10).
- The shares are hard to guess: between 0 and 0.30 nothing changes, and between 0.85 and 0.90 we lose more than half of the value.
- The front has 13 bags, and the weighted sum finds only 8.
  The bags with the noise 8, 9 and 18 lie below the blue line, and no share can find them (exercise 2).

The cost of the staff rostering (lessons 12.3 and 12.5) is a weighted sum too: of fair weekends, fair totals and days of rest.

**There are also GAs for several objectives.**
NSGA-II is the best known one: it keeps a whole Pareto front in its population, so one run is enough.
Pyevolve does not have it, and this course does not cover it.

**Exercises** ([solutions](/examples/12_constraints/ex12_solutions.md)):

1. Use the plain numbers: score = value - noise.
   Which bag do you get, and why?
2. Use 1,001 shares instead of 21, and try all 32,768 bags instead of a GA.
   Does the weighted sum find more of the 13 bags?
3. Use only the value as the score, and make the noise a constraint: a bag that is louder than a limit scores 0.
   Run the GA for every limit from 0 to 21.
   How many of the 13 bags does it find?

Filename: `examples/pyevolve_ex12_6_several_objectives.py`

```python
{{< include ../../../../examples/pyevolve_ex12_6_several_objectives.py >}}
```
