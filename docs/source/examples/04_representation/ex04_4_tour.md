---
title: "4.4: A tour of ten cities"
order: 4
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex04_4_tour.html">Run in the browser</a></p>
```

A pilot visits ten Turkish cities and flies back to the first one: in which order is the round trip shortest?

**One gene means:** the next city to visit.
The genome is a `G1DList` with the numbers 0 to 9, each exactly once: a *permutation*.
This is the *travelling salesman problem* (TSP).

**The idea.**
The score is the length of the round trip, and the GA looks for the lowest one.
Here the *order* of the genes carries the meaning.
So the operators must never lose a city or visit it twice: the mutation turns a part of the trip around, and the crossover `G1DListCrossoverOX` is made for permutations.

![Left: the cities in alphabetical order. Right: the best tour](/imgs/ex04_4_tour.png)

**What to look for.**
There are 181,440 different tours, so we can try them all: the best one has 3073 km.
The GA finds it in 28 of 30 runs, after about 2,000 tours; the other two runs end with a tour that is less than 2% longer.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. How many different genomes describe the same round trip?
   Write a function that gives the same answer for all of them.
2. How many tours are there with 15 cities, and with 20?
   How long does it take to try them all, with a million tours per second?
3. Always fly to the nearest city that is still missing.
   How good is this simple rule, and does the first city matter?
4. Cut two random tours at the same place and exchange their ends, like the crossover of OneMax.
   How often is the child still a valid tour?

Filename: `examples/pyevolve_ex04_4_tour.py`

```python
{{< include ../../../../examples/pyevolve_ex04_4_tour.py >}}
```
