---
title: "12.5: A year of rosters"
order: 5
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex12_5_a_year_of_rosters.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

A year of rosters: what if the problem is larger and has more rules?

**One gene means:** the person who stands at this post on this day, as in lesson 12.3.
Now there are 365 days, so the genome has 2,190 genes.

**The new rules.**

- *Hard:* nobody works during the leave (20 days for everybody), or on the day after a duty.
  At least one of the four building guards has 10 or more years of service.
- *Soft:* the duties on weekends, public holidays and religious holidays are shared equally, and so are all duties and their points.
  A public holiday gives 2 points and a religious one 3.
- Every day has a *lead guard*, and only people with 10 or more years of service can lead.
  The leading duties are shared equally too.

The cost is a weighted sum again, and the best possible cost is 17.13.

**The methods.**

- **Greedy:** every duty goes to the person with the smallest load so far.
  It forgets the leading duties, because they depend on all four guards of the day.
- **Hill climbing:** starts with one greedy roster, makes a small change, and keeps it if the cost is not worse.
  The changes are *replace*, *balance* and *swap*, which exchanges the people of two days.
- **GA:** a fifth of the first population is greedy, and the mutation uses *replace* and *balance*.
  The crossover takes a block of days from the other parent, and *repairs* the two days at the cuts, because somebody could work on two days running there.

Hill climbing and the GA may make 4,000 rosters each.
No method ever makes a roster that breaks a hard rule.

![The cost of 30 runs; random rosters are far above the picture](/imgs/ex12_5_a_year_of_rosters.png)

**What to look for.**

| Method | Mean | Best | Worst |
|---|---|---|---|
| random | 120.01 | 105.04 | 139.94 |
| greedy | 25.54 | 21.31 | 29.40 |
| hill climbing | 19.00 | 17.13 | 21.91 |
| GA | 19.66 | 17.40 | 22.52 |

- In lesson 12.3 the greedy rule was perfect, and now it is not any more.
- The GA is much better than greedy, but not better than the simple hill climbing.
  Hill climbing even has the better average, but this difference can be luck (p = 0.234, A12 = 0.59, lesson 10.1).
- **These settings are small, so that the program is fast.**
  For better and more realistic results, set `POPULATION = 40` and `GENERATIONS = 300`, which makes 12,000 rosters in each run.
  Then hill climbing reaches 17.55 on average and the GA 18.21, and the difference is significant (p = 0.001, A12 = 0.74).
  So the number of evaluations can change your conclusion, and an article must report it.
- This result is not a mistake of the example, and it is an important one.
  A GA is not always the best method, so compare it with a simple local search that uses the same changes and the same number of evaluations.
  If you publish only the comparison with greedy, your readers learn less than you know.
- The project has the same order in its own 30 runs with other seeds: 17.95 for hill climbing and 18.50 for the GA.
  There the difference was not significant (p = 0.071, corrected for several tests).

The program needs about half a minute on a computer with 12 cores, and longer on a laptop; the larger settings need about three times as long.

**Where this example comes from.**
It is a project of Atilla Özgür, Furkan Korkmaz and Kahraman Berkay, who wrote it together (Apache License 2.0).
An article about it is in preparation.
The holidays are the real ones of 2027 in Türkiye, and all people and leaves are invented.

**Exercises** ([solutions](/examples/12_constraints/ex12_solutions.md)):

1. Which part of its cost does the greedy rule lose, compared with the best possible roster?
   Print the six parts of the cost.
2. Start the GA without greedy rosters.
   How much does the good start help?
3. Hill climbing has the change *swap*, and the GA does not.
   Is this the reason for the difference?

Filename: `examples/pyevolve_ex12_5_a_year_of_rosters.py`

```python
{{< include ../../../../examples/pyevolve_ex12_5_a_year_of_rosters.py >}}
```
