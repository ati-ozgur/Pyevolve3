---
title: "4.5: The smiley"
order: 5
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex04_5_smiley.html">Run in the browser</a></p>
```

A GA draws a smiley: it starts with random black and white pixels.

**One gene means:** one pixel, black (1) or white (0).
The genome is a `G2DBinaryString` of 12 x 12 pixels, so it has the same shape as the picture.

**The idea.**
The score is the number of right pixels.
This is OneMax in two dimensions, and we know the answer, but you can *see* how a population gets better.

![The best picture in five generations](/imgs/ex04_5_smiley.png)

**What to look for.**
The first best picture already has 87 of 144 pixels right, because half of all random pixels are right anyway.
After 20 generations you can guess the face, and after 46 it is finished.
The crossover `G2DBinaryStringXUniform` takes every pixel from one of the two parents.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. Use a `G1DBinaryString` of 144 bits instead, row after row.
   Does the GA need more generations?
2. Replace the crossover by `G2DBinaryStringXSingleHPoint`, which cuts both pictures at one row and exchanges the lower parts.
   What changes?
3. Write a score that does not know the smiley: it only counts how many pixels are the same as their mirror image on the other side.
   What does the GA draw now?
4. Draw your own picture in `PICTURE`.

Filename: `examples/pyevolve_ex04_5_smiley.py`

```python
{{< include ../../../../examples/pyevolve_ex04_5_smiley.py >}}
```
