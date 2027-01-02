---
title: "11.2: Rosenbrock function"
order: 2
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex11_2_rosenbrock.html">Run in the browser</a></p>
```

The Rosenbrock function: a long, curved valley.

**One gene means:** one variable of the function, a real number between -1 and 1.1.

**The problem.**
The minimum is 0, and all variables are 1 there.
It is easy to find the valley, and hard to follow it, because neighbouring genes depend on each other: every gene should be the square of the one before.
This is *epistasis* (lesson 9.6).

**What to look for.**

- After 4,000 generations, the best score of this run is 12.7, still far from 0.
- Most genes are near 0 and not near 1: the GA is in the valley, at the wrong place.
  To move on, several genes must change together, and a mutation that changes one gene leaves the valley.

Filename: `examples/pyevolve_ex11_2_rosenbrock.py`

```python
{{< include ../../../../examples/pyevolve_ex11_2_rosenbrock.py >}}
```
