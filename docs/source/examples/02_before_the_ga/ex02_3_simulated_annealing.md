---
title: "2.3: Simulated annealing"
order: 3
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex02_3_simulated_annealing.html">Run in the browser</a></p>
```

Simulated annealing: a hill climber that sometimes takes a step in the wrong direction.

**The problem.**
Visit 52 places in Berlin (berlin52) on a short tour.
A neighbour of a tour is the same tour with one part turned around, and the shortest tour is 7542 long.

**The idea.**
Hill climbing never takes a worse solution, so it cannot leave a local optimum.
*Simulated annealing* takes it sometimes, with the chance exp(-d / T):

- *d* is how much worse the new tour is, so a small loss is more likely than a large one.
- *T* is the *temperature*.
  It is high at the start, and it falls during the run.

| Temperature | Chance to take a tour that is 100 longer |
|---|---|
| 300 (start) | 71.7% |
| 100 | 36.8% |
| 30 | 3.6% |
| 10 | 0.0% |

So the search explores first, and at the end it is a hill climber.
The name comes from metal: it gets hard without cracks if it cools slowly.

![One run of each method](/imgs/ex02_3_simulated_annealing.png)

**What to look for.**
30 runs with 30,000 evaluated tours each:

| Method | Average tour | Best tour | Runs with the optimum |
|---|---|---|---|
| hill climbing | 8298 | 8026 | 0 |
| simulated annealing | 7896 | 7542 | 3 |

- In the picture, hill climbing is fast, and then it is stuck after about 3,000 tours.
  Simulated annealing is much worse for a long time, and better at the end.
- It is no GA: there is only one solution, no population and no crossover.
  But it is a strong and simple method, so compare your GA with it.
- The GA of lesson 13.1 evaluates about as many tours, and its best crossover reaches 8280.
  A GA is not always the best choice, and lesson 13.11 shows how it becomes better.

The article of week 2 of the [course](/course.qmd) uses simulated annealing for a real problem: the duty roster of pharmacies.

**Exercises** ([solutions](/examples/02_before_the_ga/ex02_solutions.md)):

1. Keep the temperature constant, at 300, at 30 and at 3.
   Then cool from 100 to 10.
   Is cooling necessary?
2. Is hill climbing better if it makes ten short climbs with 3,000 tours each?

Filename: `examples/pyevolve_ex02_3_simulated_annealing.py`

```python
{{< include ../../../../examples/pyevolve_ex02_3_simulated_annealing.py >}}
```
