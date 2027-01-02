---
title: "4.1: The thief in the shop"
order: 1
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex04_1_thief_in_the_shop.html">Run in the browser</a></p>
```

A thief is in a shop at night, and the bag holds only 20 kg: which of the 15 items should go into it?

**One gene means:** take this item (1) or leave it (0).
So the genome is a `G1DBinaryString` with one bit per item, and every genome is one possible bag.

**The idea.**
The score is the value of the bag, but a bag that is too heavy scores 0.
This is the *knapsack problem*: the same question appears when a company chooses projects for a budget, or loads a van.

**What to look for.**
There are 2^15 = 32,768 possible bags, few enough to try them all, so we know the best one: 5050 euros, and exactly 20 kg.
The GA looks at about 2,000 bags and finds it in 25 of 30 runs; the other runs end with 4900 or 4750 euros.
A GA gives you a good answer, but it does not promise the best one.

For a problem as small as this nobody needs a GA.
We use it because we can check the answer.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. Fill the bag without a GA: first always take the most valuable item that still fits, then the item with the most value per kilo.
   How good are these two simple rules?
2. What does the GA do if `score` forgets the limit?
   Think first, then try it.
3. How many bags are there with 30 items, and with 50?
   How long does it take to try them all, with a million bags per second?
4. Try the limits 10, 5 and 2 kg.
   Why does the GA get worse, although there are fewer bags to choose from?

Filename: `examples/pyevolve_ex04_1_thief_in_the_shop.py`

```python
{{< include ../../../../examples/pyevolve_ex04_1_thief_in_the_shop.py >}}
```
