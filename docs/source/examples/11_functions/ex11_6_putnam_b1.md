---
title: "11.6: Putnam B1 problem"
order: 6
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex11_6_putnam_b1.html">Run in the browser</a></p>
```

A problem of the Putnam competition, solved by a GA and by thinking.

**One gene means:** the number x, so the genome has only one gene.

**The problem.**
Find the smallest value for x > 0 of

$$
\frac{(x + 1/x)^6 - (x^6 + 1/x^6) - 2}{(x + 1/x)^3 + (x^3 + 1/x^3)}
$$

The [video](https://youtu.be/TZnXbOhRVws) shows the solution.

**What to look for.**

- The GA finds the smallest value, 6, near x = 1.
- With a few steps of algebra, the fraction is 3 (x + 1/x), and its minimum is 6 at x = 1.
  The GA gives a number, and only the algebra gives a proof.
- "x > 0" is important: for negative numbers the function falls without end.
  The GA knows it only from `rangemin=0.01`.
  Without it, a GA finds a "better" score that is no answer to the question, so check first if your genome allows something that the problem does not.
- One gene cannot be cut, so the crossover is switched off.

Filename: `examples/pyevolve_ex11_6_putnam_b1.py`

```python
{{< include ../../../../examples/pyevolve_ex11_6_putnam_b1.py >}}
```
