---
title: "Solutions of chapter 4"
order: 9
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex04_solutions.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

Solutions of the exercises of chapter 4, representation.

**4.1, exercise 1: two simple rules.**
Most valuable first gives 3450 euros: the heavy carpet takes more than half of the bag.
Most value per kilo first gives 4600 euros, but it leaves 3.5 kg empty.
The best bag has 5050 euros: it leaves the telephone and takes the vase, and is then exactly full.
The second rule is quick and quite good, so a GA should always be compared with such a rule.

**4.1, exercise 2: without the limit.**
The thief takes everything, 74.5 kg.
The GA does exactly what the score says, not what you meant, so look at the solutions and not only at the scores.

**4.1, exercise 3: more items.**
Every new item doubles the number of bags.
15 items take 0.03 seconds, 30 items 18 minutes, and 50 items about 36 years.

**4.1, exercise 4: a smaller bag.**
With 20 kg, 7% of all bags fit; with 2 kg, only 0.03%.
Then nearly all bags of the first population score 0, and selection cannot tell a bag that is a little too heavy from one that is much too heavy.
The GA finds the best bag in 25, 27, 10 and 3 of 30 runs for 20, 10, 5 and 2 kg.
Chapter 12 shows better ways to treat a bag that is too heavy.

**4.2, exercises 1 and 2: the score and the mutation must fit.**
Average of 5 runs, which stop after 1,000 generations:

| Score | Mutation | Solved | Wrong letters at the end |
|---|---|---|---|
| distance (number) | small step (number) | 5 of 5, after 413 generations | 0 |
| distance (number) | random letter (symbol) | 0 of 5 | 21 |
| right or wrong (symbol) | small step (number) | 0 of 5 | 21 |
| right or wrong (symbol) | random letter (symbol) | 5 of 5, after 824 generations | 0 |

With the distance, a letter that is nearly right needs a small step, and a random letter is nearly always worse.
With right or wrong, a small step from a wrong letter usually gives another wrong letter with the same score, so the GA does not see the way.
The first pair is faster because the distance also says how wrong a letter is.

**4.2, exercise 3: number or symbol?**
A temperature and the number of trucks are numbers: 21 is close to 22, so small steps make sense.
A colour, a nurse and a city are symbols: nurse 3 is not "nearly" nurse 4, so use a random new value.

**4.3, exercise 1: the population.**
The GA finds the hole in 13 of 30 runs with 20 points, in 23 with 80 and in all 30 with 160.
More points at the start mean that one of them is more likely to lie near the hole, but every generation also costs more measurements.

**4.3, exercise 2: no mutation.**
Crossover only combines the east of one point with the north of another.
So the GA can reach only the crossings of the coordinates in the first population, and it stops near the deepest point: the average depth in the hole is 76 m instead of 88 m.

**4.3, exercise 3: the step.**
With steps of 0.05 km the GA finds the hole in 17 of 30 runs, and with 5 km in 24.
Large steps can jump from the basin into the hole.


**4.4, exercise 1: one trip, many genomes.**
20 genomes describe the same trip: it can start in each of the 10 cities, and go in both directions.
See `same_tour`.
Such a representation is *redundant*: two parents can be the same trip and look completely different.

**4.4, exercise 2: more cities.**
15 cities have about 44 billion tours, which take 12 hours.
20 cities have about 6 * 10^16 tours, which take about 1,900 years.

**4.4, exercise 3: the nearest city first.**
The result depends on the first city: from Kayseri or Samsun the rule finds the best tour, and from İzmir it needs 3775 km, 23% more.
So try every first city, and use the best result as the baseline for your GA.

**4.4, exercise 4: a normal crossover.**
Only 3% of the children are valid; the others visit one city twice and miss another.
Chapter 13 shows crossovers that always give valid tours.

**4.5, exercise 1: one dimension.**
It makes no difference, 47 generations in both cases: every pixel counts for itself, and the uniform crossover does not care about neighbours.
The 2D genome is easier to read, and it allows crossovers that cut along rows or columns.

**4.5, exercise 2: one cut.**
The GA needs about 99 instead of 47 generations.
One cut gives only 11 ways to combine two pictures, while the uniform crossover mixes all pixels freely.
This is good here because no pixel depends on another one; chapter 7 shows a problem where it is not.

**4.5, exercise 3: symmetry.**
Every run draws another symmetric pattern, because very many pictures have the best score.
Nobody gave the GA a picture to copy: the score only says what is good, not what the answer is.
Real problems are like this.


**4.6, exercise 1: the most expensive part first.**
This PC has only 49 points: the best processor takes more than half of the money, and then the small graphics card slows down every game.
With the graphics card first it has 84 points, still less than the 90 points of the GA.
The genes depend on each other, so choosing them one after the other does not work.

**4.6, exercise 2: other budgets.**
400 euros is the most difficult: the GA finds the best PC in 14 of 30 runs, and sometimes no PC that it can pay at all.
Only 25 of the 4,800 PCs are cheap enough, so nearly all scores are 0, as with the small bag of the thief.

**4.6, exercise 3: swapping genes.**
Nearly every swap puts a part in the wrong place, e.g. a disk where the processor should be.
Such a genome has no meaning: the operators must know what a gene means.


**4.7, exercise 1: 7 and 8.**
In binary 0111 and 1000: all four bits change.
In Gray code 0100 and 1100: one bit changes.

**4.7, exercise 2: other secret numbers.**

| Secret number | Binary | Gray | Real |
|---|---|---|---|
| 512 | 2 of 30 | 20 of 30 | 28 of 30 |
| 1023 | 24 of 30 | 13 of 30 | 29 of 30 |
| 300 | 2 of 30 | 16 of 30 | 27 of 30 |

1023 is 1111111111 in binary, so this is nearly OneMax and easy for the binary code, even easier than for Gray code.
A test problem whose answer is 0 or the largest number can make a bad coding look good.

**4.7, exercise 3: the step.**
The GA solves 1, 25, 28, 5 and 0 of 30 runs with steps of 1, 3, 10, 30 and 100.
Small steps do not get there in 100 generations, and large steps jump over the answer.
So the real coding is the best one only with a good step: a coding always comes with its mutation.

**4.8, exercise 1: a price for every feature.**
Only 13.3 features are left instead of 21.6, and the accuracy on the test data is the same: 99.06% and 99.04%.
So many of the 21.6 features do no harm and no good, and the GA keeps them by chance.
A small price removes them, and a smaller model is faster and easier to explain.

**4.8, exercise 2: little validation data.**
The validation result looks better (99.83%), but the test result is worse: 98.33%.
This is even less than equal votes with all features (98.46%).
With 100 connections, one right answer more counts a whole percent, so the GA finds genomes that fit exactly these connections.
More validation data makes the score honest, but every evaluation takes longer.

**4.8, exercise 3: your own data.**
It loses the honest answer.
The test data has then helped to choose the model, so its result is too good, like the validation result here.
Nobody can tell you any more how the model works on new data.

Filename: `examples/pyevolve_ex04_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex04_solutions.py >}}
```
