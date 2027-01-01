---
title: "Solutions of chapter 7"
order: 2
---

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

Filename: `examples/pyevolve_ex07_solutions.py`

```python
{{< include ../../../../examples/pyevolve_ex07_solutions.py >}}
```
