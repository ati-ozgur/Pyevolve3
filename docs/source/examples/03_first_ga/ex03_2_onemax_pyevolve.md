---
title: "3.2: OneMax with Pyevolve"
order: 2
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex03_2_onemax_pyevolve.html">Run in the browser</a></p>
```

The same GA as in lesson 3.1, now with Pyevolve: OneMax with 50 bits.

**The idea.**
Every function of lesson 3.1 has its place in the library, and every number its setting:

| By hand | Pyevolve |
|---|---|
| the list of bits | `G1DBinaryString(50)` |
| `select` | `ga.selector.set(SelectorTournament)`, `tournamentPool` |
| `crossover`, `CROSSOVER_RATE` | `genome.crossover.set(G1DBinaryStringXSinglePoint)`, `ga.setCrossoverRate` |
| `mutate`, `MUTATION_RATE` | `genome.mutator.set(G1DBinaryStringMutatorFlip)`, `ga.setGeneMutationRate` |
| elitism | on by default, for one individual |
| stop at 50 ones | `RawScoreCriteria` with `bestrawscore` |

**Pyevolve and the books.**
`ga.setGeneMutationRate` gives every gene its own chance to mutate, as in lesson 3.1 and in most books.
Older programs use `ga.setMutationRate`, which stays only so that they give the same results: with many genes it means something else ([more](/mutation_rate.md)).

**What to look for.**
Both programs are the same algorithm, so over 30 seeds they need about the same number of generations:

    by hand   average 28.6, standard deviation 3.9, from 22 to 37
    Pyevolve  average 27.9, standard deviation 4.0, from 21 to 35

Single runs differ, because the two programs draw their random numbers in a different order.
So never compare two algorithms by one run each.

**Exercise** ([solution](/examples/03_first_ga/ex03_solutions.md)):

1. Try the mutation rates 0.001, 0.01 and 0.1.
   Which one is best, and what happens with 0.1?

Filename: `examples/pyevolve_ex03_2_onemax_pyevolve.py`

```python
{{< include ../../../../examples/pyevolve_ex03_2_onemax_pyevolve.py >}}
```
