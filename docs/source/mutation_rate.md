# What does the mutation rate mean?

"The mutation rate is 2%" can mean different things.
`GSimpleGA` has three settings, and the last one that you call counts:

| Setting | Meaning |
|---|---|
| `ga.setMutationRate(0.02)` | the default: a mix of the two others, see below |
| `ga.setGeneMutationRate(0.02)` | every gene is mutated with a chance of 2%, as in most books |
| `ga.setGenomeMutationCount(1)` | every child gets exactly 1 mutation, at a random place |

## The default is a mix

Most mutators multiply the rate by the number of genes first:

- **Below 1**, every gene gets its own chance, so some children do not change.
- **From 1 on**, every child gets that number of mutations, rounded, at random places.

So the same setting changes its meaning when the rate or the genome gets a little larger, without a warning.
This comes from the original Pyevolve, and the C++ library GAlib does the same.
It stays the default, so that older experiments give the same results.

Here are 40,000 children for each rate, with 50 bits and the flip mutator:

| Rate | Rate x genes | Mix: changed bits | Mix: unchanged children | Per gene: changed bits | Per gene: unchanged children |
|---|---|---|---|---|---|
| 0.01 | 0.5 | 0.50 | 60.5% | 0.49 | 60.9% |
| 0.019 | 0.95 | 0.95 | 38.2% | 0.95 | 38.5% |
| 0.02 | 1 | 1.00 | **0%** | 1.00 | 36.5% |
| 0.03 | 1.5 | **1.96** | 2.0% | 1.51 | 21.6% |
| 0.05 | 2.5 | **1.96** | 2.1% | 2.51 | 7.7% |

- At 0.02, which is 1 divided by the number of genes, the mix changes every child, while the chance per gene leaves about a third of them as they are.
  Luke's book *Essentials of Metaheuristics* names exactly this rate as a common choice.
- The rates 0.03 and 0.05 do the same in the mix, because 1.5 and 2.5 are both rounded to 2.
- 2% of the children do not change in the mix at 0.03, because the same bit was flipped twice.

## Which one should I use?

- **New experiments:** `setGeneMutationRate`, because readers of your article expect this meaning; the lessons of the course use it too.
- **Repeating older experiments:** `setMutationRate`.
- **A fixed number of changes:** `setGenomeMutationCount`.

In the article, write which one you used, for example:

- "Each gene was mutated with probability 0.02."
- "Each child received one mutation at a random position."
- For `setMutationRate` with a rate of at least 1 divided by the number of genes: "Each child received round(p x n) mutations at random positions", where n is the number of genes.

## Not every mutator fits every setting

| Mutators | `setMutationRate` | `setGeneMutationRate` | `setGenomeMutationCount` |
|---|---|---|---|
| Flip, swap, range, Gaussian, allele, and the tree mutators with one change per node | the mix | yes | yes |
| `G1DListMutatorRealGaussianBlock` and `GTreeGPMutatorSubtree` | chance per block or branch | the same chance | error |
| [Permutation mutators](permutation_mutations.qmd), `G1DListMutatorRealGaussianSpread` and the steel mutators | chance that a child is mutated | error | error |
| `G1DListMutatorRealRangeBlock` and `G1DListMutatorSwapBlock` | chance that a child is mutated | only with their own rate | error |

An error is a `ValueError` in the first generation, so no experiment runs with a setting that has no effect.

Three details:

- **Swap mutators:** the chance per gene is the chance that a gene *starts* a swap, and one swap moves two genes.
  So more genes change than the rate says.
- **Tree mutators:** they flip one coin for every node, but then change a *random* node.
- **Several mutators in one slot:** each of them gets the same setting, so with `setGenomeMutationCount(1)` two mutators make two mutations.

## Your own mutator

With `setGeneMutationRate` your mutator gets the rate as `args["pmut"]`, as before.
If it calls one of our mutators, pass all arguments on with `**args`, or the setting gets lost.
For `setGenomeMutationCount` it must ask `expected_mutations` for the number:

```python
from random import randrange

from pyevolve.Util import randomFlipCoin
from pyevolve.perturbations.MutationRate import expected_mutations, mutation_unit


@mutation_unit("gene")
def add_one(genome, **args):
    number = expected_mutations(args, len(genome))
    if number < 1:  # every gene gets its own chance
        places = [place for place in range(len(genome)) if randomFlipCoin(args["pmut"])]
    else:
        places = [randrange(len(genome)) for _ in range(round(number))]
    for place in places:
        genome[place] += 1
    return len(places)
```
