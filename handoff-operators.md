# Handoff: block and region operators for `G1DList`

Written on 2026-12-31 for the Pyevolve3 repository, based on commit `676960a`.
Follow that repository's `CLAUDE.md`; where it differs from this file, `CLAUDE.md` wins.
Corrected on 2026-12-31 after a review against the code.

## Order of work

1. `G1DListCrossoverUniformBlock`, `G1DListMutatorRealGaussianBlock` and `range_mode` with `"reflect"`: done.
2. `G1DListMutatorRealRangeBlock` and `G1DListMutatorSwapBlock`: done.
   Example 25 (`examples/pyevolve_ex25_sensor_coverage.py`) compares them on a small map with two sensor types.
3. `G1DListCrossoverRegion`: done.
   The literature check showed that the operator is known, see its section.
4. Added after the literature check: `G1DListCrossoverMatchedBlock` (matching before any crossover) and `G1DListMutatorVirtualForceBlock` (local search), both from Yoon and Kim (2013): done.

What is left is the comparison on the real problem with 175 sensors, see the end of this file.

## Why

In many problems a group of genes describes one object: $(x, y)$ of a sensor on a map, $(x, y, z)$ in 3D, or $(x, y, r)$ of a circle.
The current `G1DList` operators change every gene separately, so they can take $x$ from one parent and $y$ from the other.
The new operators treat such a group, a **block**, as one unit.

The first use is sensor placement: 175 sensors, 350 genes `x1, y1, x2, y2, ...` from 0 to 1.
The first 75 sensors are of one type and the other 100 of another type.

## What to implement

| Priority | Operator | File | What it does |
|---|---|---|---|
| 1 | `G1DListCrossoverUniformBlock` | `CrossoverG1DList.py` | Exchanges whole blocks |
| 1 | `G1DListMutatorRealGaussianBlock` | `MutatorG1DList.py` | Moves a block a little |
| 2 | `G1DListMutatorRealRangeBlock` | `MutatorG1DList.py` | Moves a block to a random place |
| 2 | `G1DListMutatorSwapBlock` | `MutatorG1DList.py` | Exchanges two blocks inside one genome |
| 3 | `G1DListCrossoverRegion` | `CrossoverG1DList.py` | Exchanges the blocks on one side of a line on the map |

A mutator that belongs to the region crossover, e.g. one that shifts all blocks in a small area, is possible, but is not recommended yet.
The block mutators already work with the region crossover.

## Shared genome parameters

- `block_size`: number of genes in a block.
  Default 1 (a new constant in `Consts.py`), so that the block operators work on any genome and then treat every gene as its own block.
  Raise `ValueError` if it is below 1 or the genome length is not a multiple of it.
- `block_groups`: list with the number of blocks of each kind, in genome order, e.g. `[75, 100]`.
  Blocks of one group are interchangeable.
  Default `None`: no groups are declared, so the order of the blocks may matter.
  The swap mutator then exchanges any two blocks, and the region crossover treats all blocks as one group.
  Raise `ValueError` if the sum is not the number of blocks.
- `rangemin`, `rangemax`: one number, or a list with one value per gene of the block.
  The lists are needed when the genes have different limits, e.g. the radius in $(x, y, r)$.
  Only the block and region operators accept lists; the other `G1DList` operators and the initializers still need numbers.
  Raise `ValueError` if the length of a list is not `block_size`.
- `range_mode`: what happens to a value outside `rangemin` and `rangemax`.
  `"clip"` (default) sets it to the limit, like the current mutators.
  `"reflect"` mirrors it back inside, so blocks do not collect on the border.
  With limits 0 and 1, `-0.1`, `1.2`, `2.3` and `-1.4` become `0.1`, `0.8`, `0.3` and `0.6`.

Put the validation and the reflection in small helpers without random draws.

## The operators

### `G1DListCrossoverUniformBlock`

For each block, exchange it between the two children with probability `CDefG1DListCrossUniformProb` (0.5).
With `block_size` 1 and `count=2`, it must give the same children and the same random draws as `G1DListCrossoverUniform`.
With `count=1` the sister and the draws are the same, but the brother is `None`: `G1DListCrossoverUniform` ignores `count` and always returns both children.

### `G1DListMutatorRealGaussianBlock`

`pmut` is the probability **per block**.
Every gene of a chosen block gets its own Gaussian step.

- `gauss_mu` as in `G1DListMutatorRealGaussian`.
- `gauss_sigma`: one number, or a list with one value per gene of the block.
  The list is needed when the axes have different scales: on a 2000 × 1000 map with genes from 0 to 1, a sigma of 0.06 is 120 in $x$ but only 60 in $y$.
  Raise `ValueError` if the length of the list is not `block_size`.
  The default is `CDefG1DListMutRealSIGMA` (1), as in `G1DListMutatorRealGaussian`.
  That is far too large for genes from 0 to 1, so the docstring must say to set it.
- Returns the number of changed blocks.

`G1DListMutatorRealGaussian` changes a fixed number of genes, `round(pmut * length)`, once that is at least 1.
Use a real probability per block here, and say so in the docstring.

### `G1DListMutatorRealRangeBlock`

Gives every gene of a chosen block a new uniform value between `rangemin` and `rangemax`.
It frees blocks that are stuck in a useless place.

### `G1DListMutatorSwapBlock`

Exchanges two random blocks inside the genome, at most once per call.
With two or more `block_groups`, take the two blocks from **different** groups: exchanging two blocks of one group changes nothing in the solution.

### Rates of the last two mutators

Several mutators can be chained in the mutator slot, but all of them get the same `pmut`.
These two need another rate than the Gaussian one, so give each its own optional parameter, `block_range_rate` and `block_swap_rate`: the probability per genome of one such move.
Without it, use `pmut`.
`pmut=0` switches both mutators off, also when their own rate is set, like every other mutator.

### `G1DListCrossoverRegion`

The order of blocks inside a group has no meaning: block 5 of the mother and block 5 of the father can be in opposite corners of the map.
This crossover therefore exchanges blocks by their position, not by their index.
The first two genes of a block are its coordinates, so `block_size` must be at least 2.

1. Draw a random point $(p_x, p_y)$ in the range of the first two genes and a random angle $a$ from 0 to $2\pi$.
   The angle is the direction of the line's **normal**, not of the line itself.
2. For each group of $n$ blocks, collect the $n$ blocks of the mother and the $n$ blocks of the father.
3. The signed distance of a block to the line is $(x - p_x) \cos a + (y - p_y) \sin a$.
   Give every block a score: this distance for the mother's blocks, and minus this distance for the father's blocks.
4. The sister gets the $n$ blocks with the largest scores, and the brother gets the other $n$.
   Ties go to the block that comes first, the mother's blocks before the father's.
5. Inside a child, keep the collected order.

So the sister has the mother's blocks on one side and the father's on the other.
If the numbers do not fit, only blocks near the line are added or left out, and every group keeps its size.

**Worked example** (from the prototype): one group of 3 blocks, a line through (0.5, 0.5) with angle 0, so the line is vertical and the distance is $x - 0.5$.

```text
mother   (0.1, 0.5) (0.4, 0.5) (0.9, 0.5)
father   (0.2, 0.2) (0.6, 0.2) (0.8, 0.2)
sister   (0.4, 0.5) (0.9, 0.5) (0.2, 0.2)
brother  (0.1, 0.5) (0.6, 0.2) (0.8, 0.2)
```

Only two blocks are on the wanted sides, (0.9, 0.5) and (0.2, 0.2).
(0.4, 0.5) and (0.6, 0.2) are equally close to the line, so the mother's block fills the third place.

**It is not new** (literature check of 2026-12-31): it is the cut and splice crossover of Deaven and Ho (1995) in two dimensions, applied to each group.
Cite them, and Drezner et al. (2015) for locations on a map, and do not claim a new operator.

| Source | What it does | Difference from this operator |
|---|---|---|
| Deaven and Ho (1995), atomic clusters, [arXiv](https://arxiv.org/abs/mtrl-th/9506004) | A random plane through the center of mass cuts both parents; the child gets the atoms above it from one parent and below it from the other. If their number is wrong, the parents are moved by the same distance in opposite directions along the normal. | 3D, one child, one kind of atom, the plane goes through the center |
| Drezner, Brimberg, Mladenović and Salhi (2015), planar p-median, [doi](https://doi.org/10.1016/j.cor.2014.05.010) | A random angle, $v_i = x_i \cos\theta + y_i \sin\theta$; the child gets the $\lfloor p/2 \rfloor$ smallest $v_i$ of one parent and the $p - \lfloor p/2 \rfloor$ largest of the other. | One child, one kind of facility, always half of each parent, so no common line |
| `CutAndSplicePairing` of the Python package ASE | Cut and splice with a fixed number of atoms of every element. | One child; missing or surplus atoms are chosen at random, not by their distance to the plane |

Moving the parents by the same distance in opposite directions is the same as taking the $n$ largest scores of step 4, so the way to fix the numbers is that of Deaven and Ho too.
What was not found in the sources read: the second, complementary child together with one shift per group.
That is a detail of the implementation, not a new idea, and the search was not exhaustive.

**The other approach: match the blocks first.**
It solves the same problem, that block 5 of the mother and block 5 of the father can be in opposite corners, but keeps the crossover by index.

- Yoon and Kim (2013), doi [10.1109/TCYB.2013.2250955](https://doi.org/10.1109/TCYB.2013.2250955), rearrange the sensors of the second parent so that the sum of the Euclidean distances to the first parent is minimal ("normalization", MINDIST), and then cross over.
  Only sensors of one type change places, exactly the blocks of one group of `block_groups`.
  The matching is exact (Hungarian method, cubic in the number of sensors of a type).
- Seo et al. (2008), doi [10.1093/ietcom/e91-b.11.3534](https://doi.org/10.1093/ietcom/e91-b.11.3534), pair the nearest sensors of both parents with stable marriage and recombine the pairs.

Results of Yoon and Kim on 15 instances (3 sensor types, about 20 to 130 sensors, map 100 x 100, 30 runs each):

- The matching raised the coverage by 0.25 to 1.86 percentage points against the same GA without it, more with more sensors (0.72 to 1.86 for the largest instances); p was below 0.01 on 14 of the 15 instances.
- Stable marriage was as good as the exact matching on small instances, but on the instance with the most sensors it was worse than no matching at all (78.6% against 80.7%; exact 82.6%).
  So an approximate matching is not a safe replacement.
- A local search on every child (virtual forces) added 0.3 to 4.5 points more.
- Their crossover is BLX-0.5, which mixes the coordinates of both parents, with a Gaussian mutation; they did not test a uniform crossover.
  A crossover that mixes coordinates needs the matching more than one that copies whole blocks, so the gain may be smaller for `G1DListCrossoverUniformBlock` and larger for `G1DListCrossoverRealArithmetic` and SBX.

The matching should therefore work before any crossover, not only the block crossover, and it is the baseline that the region crossover has to beat.

## Tests

- Crossovers: `count=1` returns `None` as the second child, the parents stay unchanged, and the children's scores are reset.
- Every crossover: both children together have exactly the blocks of both parents, in every group.
- Region crossover: two equal parents give children with the same blocks as the parents, and the worked example above.
- Mutators: the other genes of the genome stay unchanged, values stay in the range in both modes, and `pmut=0` changes nothing.
- Swap: with two groups, the two blocks always come from different groups; without groups, any two blocks can be exchanged.
- `pmut=0` changes nothing also when `block_range_rate` or `block_swap_rate` is set.
- `ValueError` for a wrong `block_size`, wrong `block_groups` and lists of a wrong length.
- `tests/test_crossovers_parents.py` finds crossovers by their name and calls them on a genome of 5 genes without parameters.
  The block crossover works there because of the default `block_size` 1, but the region crossover needs its own genome in that test.
  It also checks the number of crossovers (14): 15 with the block crossover, 16 with the region crossover.

Import the random functions at module level, so that the tests can patch them.
Use only the standard library.
Add the operators to `docs/source/whatsnew.md`.

## What the prototypes showed

Sensor placement with 75 + 100 sensors, population 80, 1200 generations, 3 seeds each.
The objective is the coverage in percent minus penalties; higher is better.

| Crossover | Mutation | Objective, mean (range) |
|---|---|---|
| Uniform (current) | Gaussian, 3 genes per child (current) | 39.7 (38.9–40.3) |
| Uniform block | Gaussian, 3 genes per child | 38.2 (35.5–40.4) |
| Uniform | Gaussian, 1 gene per child | 47.9 (46.9–48.6) |
| Uniform | Gaussian block, reflect | 48.0 (47.6–48.4) |
| Uniform block | Gaussian block, clip | 48.1 (46.8–48.9) |
| Uniform block | Gaussian block, reflect | 48.1 (47.3–49.3) |
| Region | Gaussian block, reflect | 47.8 (47.1–48.9) |
| Region | Gaussian block, reflect + range block + swap block | 49.4 (48.9–49.9) |

The Gaussian block mutation had `pmut` 0.008, about 1.4 blocks per child, and the two others a rate of 0.1 per genome.

The sigma of these runs was not written down here; add it before repeating them.

- **The large gain comes from the mutation, not from the crossover, but the reason is not known.**
  The block mutator changes about 2.8 genes per child, almost as many as the current one with 3, so it is not weaker in genes.
  It moves fewer sensors, about 1.4 instead of 3, and it leaves about 25% of the children without a mutation, while the current one always makes 3 changes.
  Either can explain the gain.
- The current Gaussian mutator with 1 gene per child is as good as the block mutator.
- The block and region crossovers alone showed no clear gain.
- The full set of operators was the best, but only by about 1.4 points, and it is not known which part helped.
- Three seeds are too few for a claim.
- A greedy placement without a GA reaches 55.8, so all of these are still worse.
  For sensor placement, greedy solutions in the initial population or a local search may help more than new operators.

**The missing comparison** was uniform block crossover with all three block mutators against the region crossover with the same three.
On the small map of example 25 (37 sensors of two types, 20 seeds, tuned rates) there is no difference: 96.54% and 96.53%.
There, only the virtual forces help: 97.73% against 96.68% with the uniform block crossover, and 97.85% with the region crossover.

**Greedy start** (the greedy placement as one individual of the initial population, example 25): on the small map with 400 generations it changes nothing for the uniform block crossover with the Gaussian block mutator, and costs 0.4 to 0.5 points with the virtual forces.
With only 100 generations it adds 2.1 points to the first setup.
Over ten maps it improves the average rank of both setups tested (8.05 to 4.05 and 2.40 to 1.70), not significantly.

Still open: the same comparison on the real problem with 75 + 100 sensors, with at least 10 seeds and a tuned mutation rate for every setup.
Start with the virtual forces; they do not know the penalties of the objective, so try smaller `block_radii` and rates too.
Try the greedy start as well: there, greedy (55.8) is far better than the GA (49.4).
