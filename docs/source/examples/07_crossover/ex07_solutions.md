---
title: "Solutions of chapter 7"
order: 4
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex07_solutions.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

Solutions of the exercises of chapter 7, crossover.

**7.1, exercise 1: one-point by hand.**
Gene 1 and gene 2 are separated only by the first of the 11 cuts, so they stay together in 10 of 11 cases, 91%.
Gene 1 and gene k are separated by k - 1 cuts, so the chance to stay together is (12 - k) / 11.
For gene 12 this is 0: every cut separates the two ends.

**7.1, exercise 2: copies.**
One-point crossover never makes a copy, two-point crossover in 9.1% of the cases and uniform crossover in 0.1%.
The two cuts of two-point crossover are at the same place in 1 of 11 cases, and then there is no middle part.
Uniform crossover needs 12 equal coins for a copy.

**7.1, exercise 3: two-point crossover of a book.**
Gene 1 and gene 12 now stay together in 84.6% of the cases instead of 100%: if one cut is before gene 1, the crossover has only one real cut.
So this version is a mix of one-point and two-point crossover.
8.2% of the children are copies.
The difference is small, but write in your article which version you used.

**7.1, exercise 4: another coin.**
Now 1.2 genes of a child come from dad on average, and 28.3% of the children are copies of mom.
The chance that no coin says "dad" is 0.9 to the power of 12, which is 28.2%.
A small chance makes small changes, like a mutation that takes its new genes from another individual.

**7.2, exercise 1: why it is a trap.**
With a 0 in front, the other 3 bits give 1.500 points on average, and with a 1 in front only 1.125.
So for every single bit 0 looks better, although the best group has only ones.
Selection looks at the whole score, and it pushes the population towards 0000.
Such a problem is called *deceptive*.

**7.2, exercise 2: bits that do not depend on each other.**
Now uniform crossover is the fastest: it has 7.5 solved groups after 7 generations, and one-point and two-point crossover after 9.
Without crossover it takes 27 generations.
Nothing can be broken here, so mixing more is better.

**7.2, exercise 3: the population size.**
One-point crossover solves 5.0, 6.2 and 8.0 groups with 50, 100 and 400 individuals.
A large first population contains more solved groups, and the crossover only has to collect them.
Uniform crossover solves 2.8, 2.8 and 2.0 groups: more individuals do not help an operator that breaks what they have found.

**7.3, exercise 1: near or far children.**
With 2, the children lie far from their parents, and the GA also reaches the goal outside: the distance is 0.5 instead of 47.4.
With 50, they stay so close that SBX is no better than uniform crossover (54.8 and 51.8).
For a goal inside, all three values end at 0.3.
So the distribution index can matter more than the name of the crossover.

**7.3, exercise 2: line recombination.**
Now 34% of the children are outside, but the distance to the goal outside is still 109.1.
It can only walk along the line through both parents, and this line seldom points to the goal.

**7.3, exercise 3: SBX that crosses every gene.**
Now 75% of the children are outside instead of 43%, and the distance to the goal outside is 36.9 instead of 47.4.
For the goal inside, both end at 0.3.
So "we used SBX" does not say enough in an article: write also the chance per gene and the distribution index.

Filename: `examples/pyevolve_ex07_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex07_solutions.py >}}
```
