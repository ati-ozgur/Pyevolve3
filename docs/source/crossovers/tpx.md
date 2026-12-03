# TPX: two-point crossover for permutations

Part of [Permutation crossovers](../permutation_crossovers.qmd), segment-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"TPX"` |
| function | `G1DListCrossoverTPX` |
| what a child keeps | one parent outside a segment, the segment in the other's order |
| random draws | 2 cut points |
| needs distances | no |
| time per call (two 3500-city parents) | 0.3 ms |

## How it works

Two cut points `c1 < c2` are drawn from 0 to n - 1.
The sister keeps mom's cities outside the segment in place, and the cities of mom's segment are put in the order they have in dad.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

With cut points 2 and 6 (mom's segment `3 4 5 6`):

| | tour | length |
|---|---|---:|
| sister | `1 2 [3 5 6 4] 7 8` | 234 |
| brother | `3 7 [1 5 6 8] 2 4` | 237 |

Dad visits 3, 4, 5 and 6 in the order `3 5 6 4`.
TPX changes a child less than most crossovers: only the segment is reordered.
It is also the fastest crossover here.

## Reference

T. Murata, H. Ishibuchi, H. Tanaka, "Genetic algorithms for flowshop scheduling problems", Computers & Industrial Engineering 30(4), 1996.
