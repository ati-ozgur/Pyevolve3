---
title: "9.6: Why does a GA work?"
order: 6
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex09_6_why_a_ga_works.html">Run in the browser</a></p>
```

Why does a GA work?
Count patterns of bits, and compare them with the schema theorem.

**The idea.**
A *schema* is a pattern with free places: `11**********` fits to every individual that starts with two ones.
One individual fits to many schemata, so a GA tests many patterns at the same time.
John Holland's *schema theorem* (1975) says how a schema grows from one generation to the next:

- Selection gives it more copies if its individuals are better than the average.
- Crossover can cut it, and a long schema is cut more often than a short one.
- Mutation can change one of its fixed places.

We count three schemata in a GA with 200 individuals, roulette wheel selection and one-point crossover.
Every individual has 1 point, and 1 more for each of the two good schemata.

![How many individuals fit to every schema](/imgs/ex09_6_why_a_ga_works.png)

**What to look for.**
The numbers are averages of 100 runs, in percent of the individuals.

| Schema | First generation | Next one, at least (theorem) | Next one, counted | At the end |
|---|---|---|---|---|
| short, good: `11**********` | 25.3 | 34.0 | 38.0 | 97.0 |
| long, good: `**1********1` | 25.3 | 6.8 | 35.0 | 96.8 |
| bad: `00**********` | 24.6 | 18.3 | 19.9 | 0.0 |

- Both good schemata give the same points, but the short one grows faster, because crossover cuts it less often.
- Short and good patterns are called *building blocks*: crossover puts them together to better individuals.
  Lesson 7.2 shows the same with neighbours and scattered bits.

**What the theorem does not say.**

- It is only a lower limit, and for the long schema a very careful one: a cut does no harm if the other parent fits too.
- It looks only one generation ahead, because the averages change all the time.
- It does not prove that a GA finds the optimum: on a deceptive problem, the good short patterns lead to the wrong place.

**No free lunch.**
Wolpert and Macready (1997) proved that all search methods are equally good on average over *all* possible problems.
So no GA is the best for everything: it is good when its genome and its operators fit to the problem (exercise 2).

**Exercises** ([solutions](/examples/09_population/ex09_solutions.md)):

1. Switch crossover off.
   Does the long schema still grow more slowly?
2. Take all landscapes with 5 places and the heights 0 to 3: there are 4 x 4 x 4 x 4 x 4 = 1024.
   Compare two searches with 3 evaluations each: one visits the places from left to right, and one goes always next to the best place so far.
   Which one is better on average, and which one on the smooth landscapes?

Filename: `examples/pyevolve_ex09_6_why_a_ga_works.py`

```python
{{< include ../../../../examples/pyevolve_ex09_6_why_a_ga_works.py >}}
```
