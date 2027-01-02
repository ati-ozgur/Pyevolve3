---
title: "Solutions of chapter 6"
order: 4
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex06_solutions.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

Solutions of the exercises of chapter 6, selection.

**6.1, exercise 1: another best score.**
Only the roulette wheel changes: the best one gets 18.0% with the score 9.5 and 95.5% with the score 1000.
Linear ranking (15.2%) and the tournaments (19.0% and 41.5%) stay exactly the same, because the best one is still the best one.
So with the roulette wheel, one very good individual can take over the population at once.

**6.1, exercise 2: a tournament of 3.**
The best one wins whenever it is in the pool.
It is missing with a chance of 0.9 x 0.9 x 0.9 = 72.9%, so it wins 27.1% of the tournaments.
The worst one wins only if it is drawn three times: 0.1 x 0.1 x 0.1 = 0.1%.

**6.1, exercise 3: always the best.**
The best one is chosen 100% of the time, so both parents are the same individual.
Crossover of two equal parents gives the same child again, so only mutation can find something new.
This is hill climbing with a population, and lesson 6.3 shows how it does.

**6.1, exercise 4: the other tournament.**
`SelectorRouletteTournament` fills its pool with the roulette wheel, so good individuals have an advantage twice.
With a pool of 2, the best one is chosen 63.6% of the time instead of 19.0%.
Books mean the other one, `SelectorTournament`, which fills the pool at random.
Write in your article which one you used.

**6.2, exercise 1: the estimate.**
It gives 8.8, 5.6 and 3.8 generations for tournaments of 2, 3 and 5, and we count 10.0, 6.4 and 4.6.
It is about one generation too short, but it shows the right trend: twice the pressure is not half the time.

**6.2, exercise 2: a large population.**
No: a tournament of 2 needs 13.5 generations instead of 10.0, and a tournament of 5 needs 6.1 instead of 4.6.
The copies multiply in every generation, so the time grows only with the logarithm of the population size.
A larger population therefore does not protect you for long against too much pressure.

**6.2, exercise 3: without elitism.**
In the first generations there are only a few copies of the best one, and sometimes nobody chooses them.
Linear ranking loses the best one in 12 of 30 runs, a tournament of 2 in 3, a tournament of 3 in 1 and a tournament of 5 in none.
Weak selection needs elitism more than strong selection does.

**6.3, exercise 1: a short run.**
For 50 generations, the tournament of 5 is the best one (12969, and 14098 for a tournament of 3).
After 500 generations the tournament of 3 is a little better (9050 and 9235).
Little time needs more exploitation, and much time allows more exploration.

**6.3, exercise 2: more mutation.**
Now strong selection is no problem any more: a tournament of 20 ends with 8252, as good as a tournament of 3 with 8274, and it is the fastest one.
Even "always the best" ends with 8450 instead of 11652.
Weak selection does not improve: linear ranking ends with 15034, and with 14738 before.
Mutation explores and selection exploits, so the best pressure depends on the mutation rate.
Never tune one of them alone.

**6.3, exercise 3: one run each.**
A single run can be lucky.
The 30 runs of the tournament of 3 end between 8504 and 9723, and those of the tournament of 5 between 8337 and 10514.
So one run each can show any of the two as the better one.
Use many seeds and a statistical test (chapter 10).

Filename: `examples/pyevolve_ex06_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex06_solutions.py >}}
```
