# OX2: order-based crossover

Part of [Permutation crossovers](../permutation_crossovers.qmd), position-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"OX2"` |
| function | `G1DListCrossoverOX2` |
| what a child keeps | one parent, with the cities at random positions of the other put in that one's order |
| random draws | random positions |
| needs distances | no |
| time per call (two 3500-city parents) | 4.5 ms |

## How it works

The positions are drawn as for POS.
The sister starts as a copy of **dad**; the cities that mom has at the chosen positions are then rearranged, at the places they occupy in dad, into the order they have in mom.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

With positions 2, 4 and 6 (mom has 3, 5 and 7 there):

| | tour | length |
|---|---|---:|
| sister | `[3 5 7] 1 6 8 2 4` | 235 |
| brother | `1 [5] 3 4 [6 2] 7 8` | 262 |

Dad has 3, 7 and 5 at positions 0, 1 and 2; they are put in mom's order `3 5 7`.
For the brother, mom has dad's 5, 6 and 2 at positions 4, 5 and 1, and they are put in dad's order.

## Reference

G. Syswerda, "Schedule optimization using genetic algorithms", Handbook of Genetic Algorithms, 1991.
