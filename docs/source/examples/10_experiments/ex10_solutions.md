---
title: "Solutions of chapter 10"
order: 4
---

Solutions of the exercises of chapter 10, fair experiments.

**10.1, exercise 1: a method against itself.**
The p-value is 0.73, and the means are 8884 and 8871.
There is no difference, and the test does not find one.
But with the limit 0.05, about one of 20 such tests finds a difference by luck: in exercise 2 we count between 3.9% and 4.4%.

**10.1, exercise 2: how many runs?**
We draw 1,000 times from 100 runs of each method, and count how often p is at most 0.05:

| Runs of each method | OX against ERX (large difference) | OX against PMX (small difference) | OX against itself |
|---|---|---|---|
| 3 | 0.0% | 0.0% | 0.0% |
| 5 | 38.4% | 5.1% | 4.3% |
| 10 | 80.5% | 11.2% | 3.9% |
| 30 | 100.0% | 24.9% | 4.4% |

With 3 runs, the test can never find anything: its smallest p-value is 0.1.
30 runs are enough for a large difference, but not for a small one.

**10.1, exercise 3: more runs.**
The p-value of this single pair falls from 0.099 to 0.023 and 0.0082, and A12 stays at 0.38, 0.38 and 0.39.
So PMX is probably a little better than OX here, and 30 runs were too few to show it.
But if you test again after every new run and stop as soon as p is below 0.05, you stop at a lucky moment, and you will find differences that do not exist.
Fix the number of runs first.

**10.1, exercise 4: your own plan.**
A good plan names everything before the first run, and it also says what result would show that your idea does *not* work.

Filename: `examples/pyevolve_ex10_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex10_solutions.py >}}
```
