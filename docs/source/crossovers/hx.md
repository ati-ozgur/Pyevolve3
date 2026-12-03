# HX: half crossover

Part of [Permutation crossovers](../permutation_crossovers.qmd), segment-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"HX"` |
| function | `G1DListCrossoverHX` |
| what a child keeps | the first half of one parent, the rest in the other's order |
| random draws | none |
| needs distances | no |
| time per call (two 3500-city parents) | 114 ms |

## How it works

CutCrossfill with the cut always in the middle: the sister is the first half of mom followed by the other cities in dad's order.
HX draws no random numbers, so the same parents always give the same children.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

| | tour | length |
|---|---|---:|
| sister | `[1 2 3 4] 7 5 6 8` | 221 |
| brother | `[3 7 5 1] 2 4 6 8` | 274 |

HX checks membership in a list instead of a set, so a call takes time proportional to n squared (114 ms on 3500 cities).

## Reference

E. Osaba et al., "Analysis of the suitability of using blind crossover operators in genetic algorithms for solving routing problems", [IEEE 6608960](https://ieeexplore.ieee.org/abstract/document/6608960), 2013.
