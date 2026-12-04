# CutCrossfill: cut and crossfill

Part of [Permutation crossovers](../permutation_crossovers.qmd), segment-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"CutCrossfill"` |
| function | `G1DListCrossoverCutCrossfill` |
| what a child keeps | the start of one parent, the rest in the other's order |
| random draws | 1 cut point |
| needs distances | no |
| time per call (two 3500-city parents) | 1.4 ms |

## How it works

One cut point `c` is drawn from 1 to n - 1.
The sister is mom's first `c` cities followed by the other cities in dad's order.

This is the original order crossover: Davis (1985) called it MODIFIED-CROSSOVER and used it for bin packing and graph coloring, where the start of a list decodes to a partial solution worth keeping.
The two-point [OX](ox.md) came later.
The code reproduces Davis's example: `3 1 2 6 4 5` cut after its second city and crossed with `4 1 6 5 2 3` gives `3 1 4 6 5 2`.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

With cut point 3:

| | tour | length |
|---|---|---:|
| sister | `[1 2 3] 7 5 6 8 4` | 251 |
| brother | `[3 7 5] 1 2 4 6 8` | 274 |

## Reference

L. Davis, "Applying adaptive algorithms to epistatic domains", IJCAI 1985, pages 162-164, [PDF](https://www.ijcai.org/Proceedings/85-1/Papers/029.pdf).
