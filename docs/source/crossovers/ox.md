# OX: order crossover

Part of [Permutation crossovers](../permutation_crossovers.qmd), segment-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"OX"` |
| function | `G1DListCrossoverOX` |
| what a child keeps | a segment of one parent in place, the rest in the other's cyclic order |
| random draws | 2 cut points |
| needs distances | no |
| time per call (two 3500-city parents) | 1.3 ms |

## How it works

Two cut points `c1 < c2` are drawn from 1 to n - 1.
The sister gets **dad's** segment `c1..c2-1` in place (in this implementation the sister holds dad's segment, the brother mom's).
The other cities are taken from mom, starting after the second cut point and wrapping around, and they fill the free positions in the same way: from the second cut point to the end, then from the start.
The brother is the same with the parents swapped.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

With cut points 3 and 6 (dad's segment `1 6 8`):

| | tour | length |
|---|---|---:|
| sister | `3 4 5 [1 6 8] 7 2` | 227 |
| brother | `7 1 8 [4 5 6] 2 3` | 226 |

Mom read from position 6 and wrapping around is `7 8 1 2 3 4 5 6`; without 1, 6 and 8 it is `7 2 3 4 5`, which fills positions 6, 7, 0, 1, 2.
OX keeps the relative (cyclic) order of one parent and a block of the other, so it suits problems where the order of the cities matters more than their positions.

## Reference

L. Davis, "Applying adaptive algorithms to epistatic domains", IJCAI 1985.
