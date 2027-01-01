---
title: "Solutions of chapter 12"
order: 6
---

Solutions of the exercises of chapter 12, constraints.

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
