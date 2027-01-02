---
title: "13.1: Why do tours break?"
order: 1
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex13_1_why_tours_break.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

Why do tours break, and what can a crossover do about it?

**One gene means:** the city that comes next, so the genome is a tour and holds every city exactly once (lesson 4.4).

**The problem.**
One-point crossover takes the first part from mom and the rest from dad.
For a tour, this is nearly always wrong: some cities come twice, and others are missing.

| Cities | Legal children | Missing cities on average |
|---|---|---|
| 4 | 22.36% | 0.8 |
| 6 | 10.13% | 1.2 |
| 8 | 5.64% | 1.5 |
| 10 | 2.95% | 1.8 |
| 52 | 0.07% | 8.8 |

**The crossovers.**
The simplest answer is a *repair*: replace every second copy by a missing city.
The *permutation crossovers* never make a broken tour, and they differ in what the child keeps from its parents:

| Crossover | What it keeps |
|---|---|
| one-point with repair | the first part of mom, and as many places of dad as possible |
| PMX | a part of one parent, and as many places of the other one as possible |
| CX | the place of every city, from mom or dad |
| OX | a part of one parent, and the *order* of the other one |
| ERX | the *neighbours* of every city |

A *step* of a tour is a pair of neighbours, and the length of a tour is the length of its steps.
So for a tour it matters who is next to whom, and not who is at place 7.

![The best tour on berlin52 with five crossovers](/imgs/ex13_1_why_tours_break.png)

**What to look for.**
First we make 1,000 children of two good (greedy) tours, and then we run the GA 30 times.

| Crossover | Steps of the child that a parent has | Child longer than its best parent | Tour after 300 generations |
|---|---|---|---|
| one-point with repair | 88% | 20% | 8727 |
| PMX | 89% | 25% | 8674 |
| CX | 66% | 75% | 13438 |
| OX | 94% | 14% | 8884 |
| ERX | 97% | 8% | 8280 |

- ERX keeps the most steps, and it gives the best tours.
- CX keeps every city at its place and breaks many steps, so it is by far the worst here.
  But it was the best one for 32 queens in lesson 12.1, where the place is what matters.
  So ask first what your genes mean, and then choose the crossover.
- The simple repair is as good as PMX and OX here.
  A famous name does not make an operator better, so test it.

Pyevolve has 31 permutation crossovers: see the [overview](/permutation_crossovers.qmd), and lesson 10.3 for a comparison of all of them.

**Exercises** ([solutions](/examples/13_permutations/ex13_solutions.md)):

1. Mom is 0 1 2 3 4 5, dad is 3 5 1 0 2 4, and the cut is in the middle.
   Write down the child, and repair it.
2. For 4 cities, 22% of the children are legal.
   Calculate this number.
3. *Random keys*: give every city a real number, and visit the cities in the order of their numbers.
   Now every genome is a legal tour, and the usual crossovers work.
   Is this GA better?

Filename: `examples/pyevolve_ex13_1_why_tours_break.py`

```python
{{< include ../../../../examples/pyevolve_ex13_1_why_tours_break.py >}}
```
