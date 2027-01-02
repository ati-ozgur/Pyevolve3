---
title: "10.4: Choosing parameters"
order: 4
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex10_4_choosing_parameters.html">Run in the browser</a></p>
```

Choosing parameters: how do we find good settings, and can they change during the run?

**The idea.**
A GA has many settings, and there are two ways to choose them:

- **Tuning:** try several settings before the real experiment, and keep the best one for the whole run.
- **Control:** change the settings while the GA runs, e.g. large steps first and small steps later.

We tune two settings *together* on the valleys of lesson 9.2: the number of individuals and the step size of the mutation.
Every pair gets 5,000 evaluations and the seeds 1 to 10.
This is a *grid search*.

![The average score of every pair of settings](/imgs/ex10_4_choosing_parameters.png)

**What to look for.**

- The best pair is 10 individuals and the step size 3.
- The settings depend on each other.
  With 200 individuals the step size 0.3 is the best one, and with 10 individuals it is a disaster (83.3).
  So tuning one setting after the other can miss the best pair.
- Small populations need a good step size.
  Large ones are never very good here, but also never very bad.

Then we control the step size: it shrinks from a first to a last value.
Such a schedule has settings too, so we tune it with the same seeds.

| 10 individuals | Seeds of the tuning | New seeds |
|---|---|---|
| tuned, step size 3 | 2.51 | 2.22 |
| steps from 30 to 3 | 2.40 | |
| steps from 30 to 0.1 | 4.29 | |
| steps from 10 to 1 | 1.05 | 1.66 |
| steps from 10 to 0.1 | 5.58 | |

- The best schedule is better than the best fixed step, but the bad schedules are worse.
  Control does not free you from tuning.
- The schedule looked better in the tuning (1.05) than it is (1.66).
  We chose it *because* it looked good with these seeds, and a part of that was luck.
  So always test the chosen setting with new seeds, and report only these results.

**Fair tuning.**
If you tune your own method and run the other one with its default settings, you compare your effort and not the methods.
Give both the same number of tuning runs, and write it into the article.

**More about control.**
Our schedule looks only at the time.
*Adaptive* control looks at the search itself, e.g. it makes larger steps when nothing improves.
In *self-adaptive* control, the settings are genes too, and they evolve.
The article of Dalkılıç, Özgür and Erdem (2026, <https://doi.org/10.1016/j.swevo.2026.102439>) controls the selection of a GA while it runs.

**Exercises** ([solutions](/examples/10_experiments/ex10_solutions.md)):

1. Tune with one seed only, and do this for each of the seeds 1 to 10.
   Compare the score that the tuning promises with the real one.
2. Tune on `bowl`, a landscape with one valley.
   What happens when you use this setting on the valleys?
3. Is the schedule significantly better than the fixed step size?
   Use the test of lesson 10.1 with the new seeds.

Filename: `examples/pyevolve_ex10_4_choosing_parameters.py`

```python
{{< include ../../../../examples/pyevolve_ex10_4_choosing_parameters.py >}}
```
