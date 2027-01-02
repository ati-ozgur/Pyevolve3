---
title: "4.2: Text matching"
order: 2
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex04_2_text_matching.html">Run in the browser</a></p>
```

A GA writes a sentence: it starts with random letters and ends with "Just living is not enough, said the butterfly".

**One gene means:** one letter, stored as its character code, e.g. 97 for a and 98 for b. So the genome is a `G1DList` of integers, with one gene for each of the 45 letters.

**The idea.**
This is OneMax again, but every gene has 91 possible values instead of 2.
The score is the distance to the right letters, and a mutation moves a letter by a small step, e.g. from a to c. Both treat a letter as a *number*.

**What to look for.**
The sentence appears slowly out of the noise, and after a while the wrong letters are neighbours of the right ones, e.g. "bttterfly" instead of "butterfly".
A monkey that types at random would need about 10^88 attempts: this is the [infinite monkey theorem](https://en.wikipedia.org/wiki/Infinite_monkey_theorem).
The GA needs about 330 generations, because it keeps what is already good.

As in OneMax, we know the answer, so nobody needs a GA here.
The lesson is about the meaning of an integer gene.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. Write another score that treats a letter as a *symbol*: it only counts the wrong letters.
   Does the GA still find the sentence?
2. Now replace the mutator by `G1DListMutatorIntegerRange`, which puts in a random letter.
   Try it with both scores.
   Which pairs of score and mutator work, and why?
3. Are these genes numbers or symbols: a temperature, a colour, the nurse of a shift, the number of trucks, a city?
   What does one gene mean in your own project?

The first version of this example was kindly contributed by Jelle Feringa.

Filename: `examples/pyevolve_ex04_2_text_matching.py`

```python
{{< include ../../../../examples/pyevolve_ex04_2_text_matching.py >}}
```
