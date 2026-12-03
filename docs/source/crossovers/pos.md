# POS: position-based crossover

Part of [Permutation crossovers](../permutation_crossovers.qmd), position-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"POS"` |
| function | `G1DListCrossoverPOS` |
| what a child keeps | random positions of one parent, the rest in the other's order |
| random draws | random positions |
| needs distances | no |
| time per call (two 3500-city parents) | 6.2 ms |

## How it works

A number `k` is drawn from 1 to n - 1, then `k` different positions from 1 to n - 1 (position 0 is never chosen).
The sister gets **dad's** cities at those positions, and the other positions are filled in mom's order.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

With positions 2, 4 and 6 (dad has 5, 6 and 2 there):

| | tour | length |
|---|---|---:|
| sister | `1 3 [5] 4 [6] 7 [2] 8` | 234 |
| brother | `1 6 [3] 8 [5] 2 [7] 4` | 305 |

## Reference

G. Syswerda, "Schedule optimization using genetic algorithms", Handbook of Genetic Algorithms, 1991.
