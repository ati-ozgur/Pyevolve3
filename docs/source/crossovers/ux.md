# UX: uniform order-based crossover

Part of [Permutation crossovers](../permutation_crossovers.qmd), position-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"UX"` |
| function | `G1DListCrossoverUX` |
| what a child keeps | one parent where a random mask is 0, the rest in the other's order |
| random draws | a 0/1 mask |
| needs distances | no |
| time per call (two 3500-city parents) | 2.3 ms |

## How it works

A random 0/1 mask with one bit per position is drawn.
The sister keeps mom's cities where the mask is 0, and the positions where it is 1 are filled with the other cities in dad's order.
The brother uses the same mask with the parents swapped.
UX and [POS](pos.qmd#pos-and-ux-are-the-same-operator) are the same operator: POS with the opposite coins gives the same children, sister and brother swapped.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

With mask `0 1 1 0 1 0 0 1`:

| | tour | length |
|---|---|---:|
| sister | `1 [3 5] 4 [8] 6 7 [2]` | 219 |
| brother | `3 [4 5] 1 [6] 8 2 [7]` | 246 |

Mom keeps 1, 4, 6 and 7; the other cities in dad's order are `3 5 8 2`.

## References

The uniform crossover is from @syswerda1989; the order-based version for permutations is from @syswerda1991.

::: {#refs}
:::
