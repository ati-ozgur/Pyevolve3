# EPMX: extended PMX

Part of [Permutation crossovers](../permutation_crossovers.qmd), segment-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"EPMX"` |
| function | `G1DListCrossoverEPMX` |
| what a child keeps | the start of one parent, the end of the other, repaired |
| random draws | 1 cut point |
| needs distances | no |
| time per call (two 3500-city parents) | 1.5 ms |

## How it works

One cut point `c` is drawn from 1 to n - 1.
The sister is mom's first `c` cities followed by dad's cities from `c` on.
Duplicates are repaired with a mapping: the cities of mom's prefix that dad's prefix lacks are paired, in order, with the cities of dad's prefix that mom's prefix lacks, and the suffix's duplicates are replaced by their partners.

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
| sister | `[1 2 3] 7 6 8 5 4` | 229 |
| brother | `[3 7 5] 4 2 6 1 8` | 273 |

Mom's prefix `1 2 3` has 1 and 2, which dad's prefix `3 7 5` lacks, and dad's prefix has 7 and 5, which mom's lacks, so 1 maps to 7 and 2 to 5: dad's suffix `1 6 8 2 4` becomes `7 6 8 5 4`.

## References

The extended PMX is from IEEE Xplore document 4666932 [@epmx_ieee4666932]; it is compared with other crossovers in @recentcrossovers.

::: {#refs}
:::
