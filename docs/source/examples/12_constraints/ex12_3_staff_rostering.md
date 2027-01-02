---
title: "12.3: Staff rostering"
order: 3
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex12_3_staff_rostering.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

Staff rostering: who stands guard on which day?

An institution has four buildings with a team of 10 people each, and two gates.
Every day in November needs 6 guards: one in each building, from its own team, and two at the gates, from any team.
That makes 180 duties for 40 people.
All names are invented.

**The rules.**

- *Hard* rules must hold: every post has one person, a building guard belongs to the building, and nobody has two posts on one day.
- *Soft* rules make a roster good: equal numbers of weekend duties, equal numbers of duties, and no duty on two days running.

The cost puts all rules together, and lower is better:

cost = 1000 x broken hard rules + 10 x spread of the weekend duties + 5 x spread of all duties + 2 x duties on two days running

The *spread* is the standard deviation: 0 means that all people have the same number.
180 duties cannot be shared equally by 40 people, so the best possible cost is not 0 but 7.27.

**Two genomes for the same problem.**

- **List:** one gene per post and day, and **one gene means** the person who stands there.
  The crossover takes whole days from the other parent, and the mutation gives a duty to another *allowed* person.
  So no operator ever breaks a hard rule.
- **Table:** one row per person and one column per day, and **one gene means** the post of this person on this day, or 0 for a free day.
  This looks natural, and the library has operators for it (`G2DList`).

Both start with the same legal random rosters, and use the same cost and 6,000 evaluations.

![Left: the cost with both genomes; right: a roster with the best possible cost](/imgs/ex12_3_staff_rostering.png)

**What to look for.**
The numbers are averages of 30 runs.

| Genome and operators | First generation | 2,000 rosters | 6,000 rosters | Runs with the optimum |
|---|---|---|---|---|
| table, uniform crossover | 52.66 | 52.65 | 52.56 | 0 of 30 |
| table, cut between days | 52.66 | 47.78 | 47.78 | 0 of 30 |
| list, replace | 52.66 | 13.14 | 8.17 | 0 of 30 |
| list, replace and balance | 52.66 | 7.73 | 7.27 | 30 of 30 |

- The table hardly improves: a single change of one cell always breaks a hard rule (exercise 1), and the crossover of cells does it too.
  The GA spends its time on rosters that are not allowed.
- The best GA has two moves: *replace* gives a duty to a random allowed person, and *balance* takes it from one of the busiest people and gives it to one of the least busy.
  Knowledge about the problem makes the difference, here it is in the operator.
- And now the surprise: a *greedy* rule, which gives every duty to the person with the fewest duties so far, finds the optimum at once.
  So this problem does not need a GA.
  Always try the simple rule first, and then read exercise 3 and lesson 12.5.

**Where this example comes from.**
It is a project of Atilla Özgür, Furkan Korkmaz and Kahraman Berkay, who wrote it together (Apache License 2.0).
An article about it is in preparation.

**Exercises** ([solutions](/examples/12_constraints/ex12_solutions.md)):

1. Take a legal table and change one cell.
   Why is at least one hard rule broken now, whatever you change?
2. Give the table a better mutation: take a person who works on a day, and give the post to an allowed person who is free on that day.
   Use it with the cut between days.
   Is the table still worse than the list with *replace*?
3. Add a rule: a duty two days after another one costs 2 points too.
   Compare the greedy rule and the best GA, and change nothing but the cost.

Filename: `examples/pyevolve_ex12_3_staff_rostering.py`

```python
{{< include ../../../../examples/pyevolve_ex12_3_staff_rostering.py >}}
```
