---
title: "2.2: From random search to hill climbing"
order: 2
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex02_2_one_setting.html">Run in the browser</a></p>
```

From random search to hill climbing: one number decides between exploration and exploitation.

**The idea.**
Random search and hill climbing look like two different methods, but they are the two ends of one scale:

- **The step size:** hill climbing with very large steps can jump anywhere, so it is nearly a random search.
- **The time until a restart:** if hill climbing restarts after every single evaluation, it *is* random search.
  If it never restarts, it is the hill climbing of lesson 2.1.

So we can try everything between the two ends, on the same four landscapes and with 200 evaluations.

![The share of runs that reach the top](/imgs/ex02_2_one_setting.png)

**What to look for.**
How many of 1,000 runs reach the top?

| Step size | 1 | 10 | 100 | 1,000 | 10,000 |
|---|---|---|---|---|---|
| One hill | 4% | 16% | 98% | 70% | 26% |
| Many hills | 4% | 18% | 24% | 63% | 24% |
| Needle | 1% | 3% | 15% | 36% | 36% |
| Deceptive | 1% | 8% | 15% | 6% | 5% |

| Restart after | 1 | 10 | 50 | 100 | 200 |
|---|---|---|---|---|---|
| One hill | 26% | 40% | 76% | 86% | 98% |
| Many hills | 22% | 37% | 58% | 37% | 24% |
| Needle | 34% | 33% | 23% | 19% | 15% |
| Deceptive | 3% | 5% | 19% | 21% | 15% |

- With many hills, the best setting is in the middle: a step of 1,000, or a restart after 50 evaluations.
  A step of 1,000 is large enough to jump from one hill to the next one.
- Very small steps are bad everywhere, because 200 of them do not get far.
- The best number depends on the landscape, and we do not know the landscape of a real problem.
  So settings have to be tested, also for a GA (lesson 10.4).

A GA has such numbers too: the mutation rate and the step of the mutation (chapter 8), the pressure of the selection (chapter 6), and the size of the population (lesson 9.1).

**Exercises** ([solutions](/examples/02_before_the_ga/ex02_solutions.md)):

1. What does hill climbing do with a step size of 0?
   And why does our function `neighbour` not allow it?
2. Use two step sizes: 100 in most cases, and 3,000 in one of ten cases.
   On which landscapes is this better than every single step size?

Filename: `examples/pyevolve_ex02_2_one_setting.py`

```python
{{< include ../../../../examples/pyevolve_ex02_2_one_setting.py >}}
```
