---
title: "Solutions of chapter 5"
order: 2
---

Solutions of the exercises of chapter 5, fitness.

**5.1, exercise 1: random boards.**
The GA makes 5,050 boards, and the best of 5,050 random boards has 1.4 attacks on average.
This is much better than the GA with the score "solved or not", which ends with 8.0: it does not even know which of its boards is the best one.
The GA with the good score ends with 0.2.
Only 92 of the 16,777,216 possible boards are solutions, so neither random boards nor the bad score will meet one in time.

**5.1, exercise 2: queens that nobody attacks.**
This is a good score too: it solves 17 of 30 runs, and the pairs solve 24.
With 200 seeds the two are closer, 126 and 140, so 30 runs are not enough to say which one is better (chapter 10).
What matters is that a board with fewer problems gets a better score.

**5.1, exercise 3: a permutation.**
Now both scores solve all 30 runs.
92 of only 40,320 permutations are solutions, so even "solved or not" meets one by luck.
It needs longer: its average board has less than 1 attack after 15 generations, and after 1 generation with the pairs.
With 20 queens luck is not enough any more: "solved or not" ends with 12.9 attacks, and the pairs with 2.5.
Neither of them solves it in 100 generations, but only the pairs come close.
So a good genome makes the problem smaller, and a good score shows the way.

**5.1, exercise 4: your own project.**
A good score gives partial credit: count the broken rules, the missing pieces or the distance to the goal.
Try it with two bad solutions by hand: if you can say which one is better, the score should say it too.

Filename: `examples/pyevolve_ex05_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex05_solutions.py >}}
```
