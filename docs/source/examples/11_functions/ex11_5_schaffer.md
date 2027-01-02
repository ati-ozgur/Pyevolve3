---
title: "11.5: Schaffer F6 function"
order: 5
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex11_5_schaffer.html">Run in the browser</a></p>
```

The Schaffer F6 function: rings around the best point.

**One gene means:** x or y, a real number between -100 and 100.

**The problem.**
The minimum is 0 at x = 0 and y = 0.
Around it are rings like waves in water, and every ring is a local optimum.
The ring next to the best point is nearly as good as the point itself (0.0097), so it is a trap.

**What to look for.**

- There are only two genes, and still it takes 3,146 generations.
- The GA uses roulette wheel selection (lesson 6.1), and it stops when the score is 0.0000.

Filename: `examples/pyevolve_ex11_5_schaffer.py`

```python
{{< include ../../../../examples/pyevolve_ex11_5_schaffer.py >}}
```
