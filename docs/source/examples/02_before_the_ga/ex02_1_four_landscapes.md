---
title: "2.1: Four landscapes"
order: 1
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex02_1_four_landscapes.html">Run in the browser</a></p>
```

Random search, hill climbing and restarts: which search is the best one?

**The problem.**
You stand somewhere on a line with 10,000 places, and you look for the highest one.
It is foggy, so you see the height of a place only when you look at it, and you may look at 200 places.

Every optimization problem is like this: a place is a solution, its height is the *fitness*, and looking at it is an *evaluation*.

**The idea.**

- **Random search** looks at 200 random places.
  It only *explores*: it learns nothing from what it has seen.
- **Hill climbing** starts at a random place, looks at a neighbour, and goes there if it is not lower.
  It only *exploits*: it improves what it has.
- **Hill climbing with restarts** starts again from a new random place after 50 evaluations, and the best result counts.

We try them on four landscapes, like the ones in Figure 6 of Luke's *Essentials of Metaheuristics*:

![The four landscapes](/imgs/ex02_1_four_landscapes.png)

**What to look for.**
How many of 1,000 runs reach the top (a height of at least 99.9)?

| Search | One hill | Many hills | Needle | Deceptive |
|---|---|---|---|---|
| random search | 26% | 22% | 34% | 3% |
| hill climbing | 98% | 24% | 15% | 15% |
| hill climbing with restarts | 76% | 58% | 23% | 19% |

- *One hill:* every step up is a step to the top, so hill climbing is nearly perfect.
- *Many hills:* hill climbing stops on the first small hill, a *local optimum*.
  Restarts give it more chances.
- *Needle:* the flat land gives no information, so nothing is clearly better than random search.
- *Deceptive:* most of the land leads up to the wrong end.
  Hill climbing finds the top only if it starts on the right side.

So no search is the best one for all problems.
A good search needs exploration and exploitation, and a GA has both: a population that looks at many places, and a selection that prefers the good ones.

**Exercises** ([solutions](/examples/02_before_the_ga/ex02_solutions.md)):

1. Give hill climbing and the restarts 2,000 evaluations instead of 200.
   Which of them uses the additional time better?
2. Random search is best on the needle.
   How likely is it to find the needle with 200 evaluations?
   Calculate it: 21 of the 10,000 places are high.
3. Think of a problem of your own.
   What is a place, what is a neighbour, and which landscape do you expect?

Filename: `examples/pyevolve_ex02_1_four_landscapes.py`

```python
{{< include ../../../../examples/pyevolve_ex02_1_four_landscapes.py >}}
```
