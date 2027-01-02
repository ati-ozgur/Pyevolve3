---
title: "4.7: One problem, three codings"
order: 7
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex04_7_three_codings.html">Run in the browser</a></p>
```

One problem, three codings: open a safe with five dials, each from 0 to 1023, whose secret number is 512.

**One gene means:** it depends on the coding.

| Coding | Genome | One gene |
|---|---|---|
| binary | 50 bits, 10 for each dial | one digit of the usual binary number |
| Gray | 50 bits, 10 for each dial | one digit of the Gray code |
| real | 5 real numbers | one dial |

**The idea.**
The score is how far all dials together are from the secret number, and the GA looks for 0.
The problem, the population and the selection are the same, and only the coding with its mutation changes.
From 511 to 512 is one small step for us, but not for the binary code:

| Number | Binary | Gray |
|---|---|---|
| 511 | 0111111111 | 0100000000 |
| 512 | 1000000000 | 1100000000 |

In binary all 10 bits must change at the same time; this is called a *Hamming cliff*.
In Gray code, neighbours always differ in exactly one bit.

![The average error of 30 runs in every generation](/imgs/ex04_7_three_codings.png)

**What to look for.**
Over 30 seeds:

    binary  solved in  2 of 30 runs, average error  2.6
    Gray    solved in 20 of 30 runs, average error  0.6
    real    solved in 28 of 30 runs, average error  0.1

All three come close quickly, but with the binary code nearly half of the dials stay at 511, one step before the answer.
So the same problem can be easy or hard, and the coding decides.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. Write 7 and 8 with four bits, in binary and in Gray code.
   How many bits change?
2. Try the secret numbers 1023 and 300.
   Is the binary code always the worst one?
3. Try mutation steps of 1, 3, 30 and 100 for the real genes.
   Is the real coding always the best one?
4. Which coding fits the genome of your own project, and what is a small step there?

Filename: `examples/pyevolve_ex04_7_three_codings.py`

```python
{{< include ../../../../examples/pyevolve_ex04_7_three_codings.py >}}
```
