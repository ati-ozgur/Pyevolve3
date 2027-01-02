---
title: "11.1: Sphere function"
order: 1
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex11_1_sphere.html">Run in the browser</a></p>
```

The sphere function: the easiest landscape for real numbers.

**One gene means:** one variable of the function, a real number between -5.12 and 5.13.

**The problem.**
Find the numbers with the smallest sum of squares.
We know the answer: all numbers are 0.
That is why functions like this one are used to test an algorithm.

**What to look for.**

- There is only one hill (here a pit), so every step in the right direction helps: this is "one hill" of lesson 2.1.
- It is still a lot of work, because the genome has 140 genes.
  The best score falls from 1023 to 26 in the first 500 generations, and then only to 9.5 and 6.7.
- The mutation makes steps of the same size during the whole run.
  At the end they are too large for the last details (lesson 8.1).

Filename: `examples/pyevolve_ex11_1_sphere.py`

```python
{{< include ../../../../examples/pyevolve_ex11_1_sphere.py >}}
```
