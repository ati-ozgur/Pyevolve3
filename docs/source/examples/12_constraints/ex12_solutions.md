---
title: "Solutions of chapter 12"
order: 7
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex12_solutions.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

Solutions of the exercises of chapter 12, constraints.

**12.1, exercise 1: other crossovers.**

| Crossover | 16 queens: attacks left | Solved | 32 queens: attacks left | Solved |
|---|---|---|---|---|
| cycle (CX) | 0.27 | 22 of 30 | 0.20 | 24 of 30 |
| PMX | 0.50 | 16 of 30 | 2.03 | 1 of 30 |
| OX | 0.63 | 12 of 30 | 4.17 | 0 of 30 |
| none | 0.03 | 29 of 30 | 1.03 | 5 of 30 |

In a child of CX, every queen stands where it stood in one of the parents.
PMX moves some queens, and OX moves many: it keeps the *order* of the genes, which is good for tours but means nothing for queens.
With 16 queens, the GA without crossover is even the best one, and with 32 queens CX is.
So always test your GA without crossover too (lesson 8.3).

**12.1, exercise 2: 32 queens.**
Only the permutation with CX solves it often: 24 of 30 runs, with 0.20 attacks left on average.
One queen per column solves it in 2 runs (1.57 attacks left), and any square never (6.57).

**12.1, exercise 3: your own project.**
Examples: a permutation for "everything exactly once", a list of allowed values for each gene, or one gene per group for "choose one of these".

**12.2, exercise 1: how large is a good penalty?**

| Points per kilo | 1 | 1.2 | 2 | 5 | 20 | 100 |
|---|---|---|---|---|---|---|
| % of the optimum | 0.00 | 0.00 | 98.78 | 97.13 | 96.23 | 96.01 |

46 items are worth more than 1.2 points per kilo, and together they weigh 1890 kg.
So with a small penalty it pays to overload the van, and the best *score* belongs to an illegal load.
A very large penalty works nearly like score 0 near the limit: the GA may not use loads that are a little too heavy on its way to a better one.
So the best penalty is just large enough, and you have to test it.

**12.2, exercise 2: a better start.**
Now the first loads are light enough, and score 0 reaches 95.52%, the penalty 96.76%, the repair 100.00% and the decoder 98.71%.
It saves the way "score 0", and changes the others only a little.

**12.2, exercise 3: a sorted decoder.**
The decoder now reaches 100.00% in all runs.
It loads the good items first, so it contains the greedy rule: the genome with only ones *is* the greedy load, and the GA improves it.
Knowledge about the problem helps more than any setting of the GA.

**12.3, exercise 1: one cell of the table.**
Every post has exactly one person in a legal table.
If you delete a post from a cell, nobody stands there.
If you write a post into a free cell, two people stand there.
If you change a post into another one, both things happen.
So a legal table needs at least two changes at the same time, and a mutation of single cells cannot do this.

**12.3, exercise 2: a better mutation for the table.**
No: now the table reaches 7.67, and the list with *replace* 8.17.
So the table was not a bad genome, it had the wrong operators.
A genome and its operators belong together, and you have to choose both.

**12.3, exercise 3: a new rule.**
The greedy rule does not know the new rule, and its cost is now 32.47.
The GA reaches 7.29, and it finds the old optimum 7.27, without breaking the new rule, in 29 of 30 runs.
We changed only the cost, and no operator.
This is a strong side of a GA: the rules of real problems change often, and a special rule must be written again every time.

**12.5, exercise 1: what the greedy rule forgets.**

| Part of the cost | Leading | Religious | Public | Weekend | Duties | Points |
|---|---|---|---|---|---|---|
| greedy | 9.81 | 3.13 | 2.63 | 4.90 | 2.40 | 2.66 |
| best possible | 2.88 | 2.62 | 2.40 | 4.90 | 2.17 | 2.17 |

6.93 of the 8.41 points between both, that is 82%, come from the leading duties, which the rule does not see.
The rest is nearly perfect.

**12.5, exercise 2: without a greedy start.**
The cost is 19.98 instead of 19.66, but the difference is not significant (p = 0.33).
So the good start helps at most a little here: the moves are strong enough to repair random rosters.

**12.5, exercise 3: a third move for the GA.**
With 4,000 rosters we cannot say it: with *swap* the GA reaches 19.18, which is not significantly better than without it (p = 0.27), and it is as good as hill climbing (p = 0.81).
With 12,000 rosters the answer is no: with *swap* the GA reaches 18.33, which is not better than without it (p = 0.67), and hill climbing is still better (p = 0.0003).
Hill climbing spends all its rosters on one solution, and the GA spreads them over its population.
This landscape seems to have few bad traps, so exploitation wins.

**12.6, exercise 1: plain numbers.**
We get the most valuable bag, with 5050 euros and the noise 21.
One euro counts as much as one point of noise, and the values are in the thousands, so the noise does not matter.
Before you add two objectives, bring them to the same scale.

**12.6, exercise 2: more shares.**
No, it finds the same 8 bags.
The bags with the noise 8, 9 and 18 lie below the line: for every share, one of their neighbours on the line has a higher score.
The bags with the noise 2 and 3 lie exactly on the line.
For one single share (0.8633...) they are as good as their neighbours, but for no share they are better.

**12.6, exercise 3: the noise as a constraint.**
It finds 12 of the 13 bags, also those below the line.
With the limit 3, the GA misses the best bag (2500 euros) in all five runs and ends with 2350 euros: this is a mistake of the GA and not of the method.
This is the *epsilon-constraint method*: one objective stays, and the others become limits.
It is often easier to explain too: "at most 10 points of noise" means more to people than "a share of 0.55".

Filename: `examples/pyevolve_ex12_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex12_solutions.py >}}
```
