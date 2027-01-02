---
title: "11.3: Rastrigin function"
order: 3
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex11_3_rastrigin.html">Run in the browser</a></p>
```

The Rastrigin function: a large pit with many small pits in it.

**One gene means:** one variable of the function, a real number between -5.2 and 5.3.

**The problem.**
The minimum is 0, and all variables are 0 there.
But near every whole number there is a small pit, a local optimum: this is "many hills" of lesson 2.1, with 20 genes.

**What to look for.**

- The best score of this run is 4.39, and the run never reaches 0.
- Look at the genes: 17 of them are near 0, and three are near 1 or -1.
  They sit in the pit next to the right one, and each of them costs about 1.
  A small step makes them worse, so only a large step can help.
- The GA stops early if the score is 0.00 (`RawScoreCriteria`, with `bestrawscore` and `rounddecimal`), which does not happen here.

Filename: `examples/pyevolve_ex11_3_rastrigin.py`

```python
{{< include ../../../../examples/pyevolve_ex11_3_rastrigin.py >}}
```
