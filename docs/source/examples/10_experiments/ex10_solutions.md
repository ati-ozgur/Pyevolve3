---
title: "Solutions of chapter 10"
order: 5
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex10_solutions.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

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

**10.4, exercise 1: tuning with one seed.**
On average, the tuning promises 1.79, and with new seeds the chosen settings give 2.81.
With seed 6 it promises even 0.32.
The more settings you try and the fewer seeds you use, the more the winner is only the luckiest one.

**10.4, exercise 2: tuning on another problem.**
On the bowl, the best pair is 10 individuals and the step size 1, with the score 0.0008.
On the valleys, the same pair gives 105.9, because steps of this size do not reach the next valley.
The pair from the valleys is good enough on both (0.0026 on the bowl).
So tune on problems that are like the ones you want to solve, and take more than one.

**10.4, exercise 3: fixed or shrinking steps?**
No: p = 0.13 and A12 = 0.62, so the difference is small, and 30 runs do not show it.
The honest sentence in an article is: "the schedule had a better mean, but the difference was not significant".

Filename: `examples/pyevolve_ex10_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex10_solutions.py >}}
```
