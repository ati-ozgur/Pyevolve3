# OX6

Part of [Permutation crossovers](../permutation_crossovers.qmd), segment-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"OX6"` |
| function | `G1DListCrossoverOX6` |
| what a child keeps | a segment of one parent in place, the rest in the other's order |
| random draws | 2 cut points |
| needs distances | no |
| time per call (two 3500-city parents) | 8.4 ms |

## How it works

A variant of OX: cut points `c1 < c2` are drawn from 0 to n - 1, the sister keeps **mom's** segment `c1..c2-1` in place, and the other cities fill the free positions from left to right in dad's order (not starting after the segment).

This is the non-wrapping order crossover (NWOX) of Cicirello (2006), and the version of OX that Gen and Cheng and Wikipedia ("OX1") describe.
Unlike [OX](ox.md) it does not wrap around, so every pair of cities in a child keeps the precedence (which comes first) it has in one of the parents.
The code reproduces the NWOX example of Cicirello (2023): parents `0 1 2 3 4 5 6 7` and `1 2 0 5 6 7 4 3` with the segment at positions 2 to 4 give `1 0 2 3 4 5 6 7` and `1 2 0 5 6 3 4 7`.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

With cut points 2 and 5 (mom's segment `3 4 5`):

| | tour | length |
|---|---|---:|
| sister | `7 1 [3 4 5] 6 8 2` | 195 |
| brother | `2 3 [5 1 6] 4 7 8` | 277 |

Dad without 3, 4 and 5 is `7 1 6 8 2`: its first two cities go before the segment, the rest after it.

## References

- V. A. Cicirello, "Non-wrapping order crossover: an order preserving crossover operator that respects absolute position", GECCO 2006, pages 1125-1131.
- V. A. Cicirello, "A survey and analysis of evolutionary operators for permutations", ECTA 2023, pages 288-299, [arXiv 2311.14595](https://arxiv.org/abs/2311.14595).
- [Solving travelling salesman problem using genetic algorithm based on heuristic crossover and mutation operator](https://www.impactjournals.us/index.php/download/archives/--1391174555-4.%20Eng-Solving%20Travelling%20Salesman-Kanchan%20Rani.pdf), IMPACT journals, 2014.
