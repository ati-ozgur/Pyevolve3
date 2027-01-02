---
title: "11.4: Ackley function"
order: 4
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex11_4_ackley.html">Run in the browser</a></p>
```

The Ackley function: nearly flat outside, with a deep hole in the middle.

**One gene means:** one variable of the function, a real number between -8 and 8.

**The problem.**
The minimum is 0, and all variables are 0 there.
Far away from it, the function is nearly flat and has many small pits, so it gives little information.

**What to look for.**

- With only 5 genes, the GA finds the hole: the best score is 0.0033.
- The run ends before the 1,000 generations are over, because `RawScoreCriteria` stops when the score, rounded to two decimals, is 0.00.

Filename: `examples/pyevolve_ex11_4_ackley.py`

```python
{{< include ../../../../examples/pyevolve_ex11_4_ackley.py >}}
```
