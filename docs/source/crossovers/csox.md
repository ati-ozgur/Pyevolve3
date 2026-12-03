# CSOX: complete sub-tour order crossover

Part of [Permutation crossovers](../permutation_crossovers.qmd), combined family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"CSOX"` |
| function | `G1DListCrossoverCSOX` |
| what a child keeps | the two shortest of six OX children |
| random draws | 2 cut points |
| needs distances | yes |
| time per call (two 3500-city parents) | 6.0 ms |

## How it works

Two numbers `r1 <= r2` are drawn from 1 to n - 2; they split the tour into three sub-tours, positions `0..r1-1`, `r1..r2` and `r2+1..n-1`.
For each sub-tour two OX children are made (mom's sub-tour kept and the rest in dad's order, and the other way round), six children in all.
The two shortest tours are returned, so CSOX needs the distances.
Returning the two shortest of the six is this implementation's choice; the paper only says that one operation yields six solutions.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

With `r1 = 2`, `r2 = 5`:

| | tour | length |
|---|---|---:|
| sister | `1 8 3 4 5 6 2 7` | 203 |
| brother | `1 2 5 6 8 4 3 7` | 218 |

## Reference

T. Toathom, P. Champrasert, "The complete sub-tour order crossover for traveling salesman problem solving", ITC-CSCC 2022, [IEEE 9895081](https://ieeexplore.ieee.org/abstract/document/9895081).
