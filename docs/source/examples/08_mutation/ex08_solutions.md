---
title: "Solutions of chapter 8"
order: 2
---

Solutions of the exercises of chapter 8, mutation.

**8.1, exercise 1: too fast and too slow.**
With 10%, the steps are too small before the goal is near: the distance stays at 22.03 after generation 100.
With 1%, the steps are still large at the end, and the distance is 1.10 (4%: 0.01).
The right speed depends on the number of generations, so it is one more setting to choose.

**8.1, exercise 2: many valleys.**
The medium steps are the best (9.13), and the shrinking steps end at 16.35.
The deepest valley has the score 0, and the next valley is 5 away.
Small steps cannot jump over the hill between two valleys, so they stay where they are (128.48).
The shrinking steps could jump at the start, but after generation 100 they are too small and nearly nothing changes any more (17.64 and 16.35).
So the best step size depends on the landscape, and on this one it pays to go on exploring.

**8.1, exercise 3: integer steps.**
With the default settings the average is 2.03 and not 0, so the mutation pushes every gene upwards.
With an average of 0 and a step size of 1, nothing changes in 68.1% of the cases: the step is a real number, and its fraction is cut off.
So set `gauss_mu=0`, and a step size clearly larger than 1.

Filename: `examples/pyevolve_ex08_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex08_solutions.py >}}
```
