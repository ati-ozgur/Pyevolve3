# PMX: partially mapped crossover

Part of [Permutation crossovers](../permutation_crossovers.qmd), segment-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"PMX"` |
| function | `G1DListCrossoverPMX` |
| what a child keeps | a segment of one parent in place, most other cities at the other's positions |
| random draws | 2 cut points |
| needs distances | no |
| time per call (two 3500-city parents) | 2.0 ms |

## How it works

Two cut points `c1 < c2` are drawn from 1 to n - 1.
The sister keeps **mom's** segment in place.
Every city of dad's segment that is not in mom's segment is placed by following the mapping between the two segments: it goes to the position of the city that mom has where dad has it, and if that is inside the segment too, the mapping is followed again.
The remaining positions get dad's city at that position.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

With cut points 3 and 6 (mom's segment `4 5 6`, dad's `1 6 8`):

| | tour | length |
|---|---|---:|
| sister | `3 7 8 [4 5 6] 2 1` | 237 |
| brother | `4 2 3 [1 6 8] 7 5` | 246 |

City 1 (dad, position 3) maps to mom's 4 there, and 4 is at dad's position 7, so 1 goes to position 7.
City 8 (position 5) maps to 6, which dad has at position 4 inside the segment, where mom has 5, which dad has at position 2: 8 goes to position 2.
PMX keeps the absolute positions of many cities of both parents.

## Reference

D. E. Goldberg, R. Lingle, "Alleles, loci, and the traveling salesman problem", ICGA 1985.
