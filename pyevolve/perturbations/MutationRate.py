"""What the mutation rate of a mutator means, and the helper that the mutators share.

`GSimpleGA` has more than one way to set how much it mutates:

- `GSimpleGA.setMutationRate` (the default) is a mix: while the rate times the number of genes is below 1, every gene gets its own chance; from 1 on, every child gets that (rounded) number of mutations at random places.
- `GSimpleGA.setGeneMutationRate` gives every gene its own chance, whatever the rate and the length of the genome are, as in most books.
- `GSimpleGA.setGenomeMutationCount` gives every child the same number of mutations at random places.

A mutator says with `mutation_unit` what its *pmut* belongs to, so that `GSimpleGA` can refuse a setting that does not fit.
"""  # noqa: E501

from .. import Util

UNITS = ("gene", "part", "genome")


def mutation_unit(unit, own_rate=None):
    """Return a decorator that notes what the *pmut* of a mutator belongs to.

    ### Parameters

    - `unit`: `"gene"` for a mutator that takes its number of mutations from `expected_mutations`, `"part"` for one that gives every block or branch its own chance, `"genome"` for one that makes at most one move per genome with the probability *pmut*
    - `own_rate`: the genome parameter that replaces *pmut* in this mutator, if there is one

    Your own mutators need it only for `GSimpleGA.setGenomeMutationCount`; without it, *pmut* should be the chance of a gene.
    """  # noqa: E501
    if unit not in UNITS:
        Util.raiseException(f"the unit must be one of {UNITS}, got {unit!r}", ValueError)

    def note(mutator):
        mutator.mutation_unit = unit
        mutator.own_mutation_rate = own_rate
        return mutator

    return note


def expected_mutations(args, genes):
    """Return the number of mutations for a genome, or a number below 1 if every gene gets its own chance.

    ### Parameters

    - `args`: the arguments of the mutator: *pmut*, and *per_gene* (from `GSimpleGA.setGeneMutationRate`) or *mutation_count* (from `GSimpleGA.setGenomeMutationCount`)
    - `genes`: the number of genes
    """  # noqa: E501
    if args.get("mutation_count") is not None:
        return args["mutation_count"]
    if args.get("per_gene"):
        return 0
    return args["pmut"] * genes


def check_gene_rate(genome):
    """Raise a `ValueError` if a mutator of the genome uses its rate for the whole genome, not for every gene."""
    for mutator in genome.mutator:
        if getattr(mutator, "mutation_unit", None) != "genome":
            continue
        own_rate = mutator.own_mutation_rate
        if own_rate is None or genome.getParam(own_rate) is None:
            hint = f" (or set its own rate, the genome parameter {own_rate})" if own_rate else ""
            Util.raiseException(
                f"{mutator.__name__} makes at most one move per genome, so it has no rate per gene: "
                f"use setMutationRate{hint}", ValueError)


def check_mutation_count(genome):
    """Raise a `ValueError` if a mutator of the genome cannot make a given number of mutations."""
    for mutator in genome.mutator:
        if getattr(mutator, "mutation_unit", None) != "gene":
            name = getattr(mutator, "__name__", repr(mutator))
            Util.raiseException(
                f"{name} cannot make a given number of mutations: use setMutationRate "
                "(your own mutator can, with expected_mutations and mutation_unit('gene'))", ValueError)
