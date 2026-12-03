# MPX: maximal preservative crossover

Part of [Permutation crossovers](../permutation_crossovers.qmd), segment-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"MPX"` |
| function | `G1DListCrossoverMPX` |
| what a child keeps | a short segment (at most 9 cities) of one parent moved to the front, the rest in the other's order |
| random draws | 2 cut points |
| needs distances | no |
| time per call (two 3500-city parents) | 1.4 ms |

## How it works

Two cut points `c1 < c2` are drawn from 1 to n - 1, and the segment length `c2 - c1` is halved (rounded) until it is below 10.
The sister starts with mom's segment of that length from `c1`, moved to the front, followed by the other cities in dad's order.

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
| sister | `[3 4 5] 7 1 6 8 2` | 205 |
| brother | `[5 1 6] 2 3 4 7 8` | 269 |

The segment is at most 9 cities long, so on large tours a child is mostly the other parent's order.

## Reference

H. Mühlenbein, M. Gorges-Schleuter, O. Krämer, "Evolution algorithms in combinatorial optimization", Parallel Computing 7, 1988.
