"""Permutation mutators for G1DList: the six mutation operators of Larrañaga et al. (1999) for the TSP.

Each mutator flips one coin with probability ``pmut`` for the whole genome and, if it comes up, makes one move, so it returns 0 or 1 mutations.
They only move cities, so the genome stays a permutation (they work on any G1DList).
``pyevolve.planning.PERMUTATION_MUTATORS`` maps their short names to them:

- ``"EM"``, `G1DListMutatorExchange`: exchange mutation, swaps two cities.
- ``"ISM"``, `G1DListMutatorInsertion`: insertion mutation, moves one city.
- ``"DM"``, `G1DListMutatorDisplacement`: displacement mutation, moves a segment.
- ``"SIM"``, `G1DListMutatorSimpleInversion`: simple inversion mutation, reverses a segment in place.
- ``"IVM"``, `G1DListMutatorInversion`: inversion mutation, moves a segment and reverses it.
- ``"SM"``, `G1DListMutatorScramble`: scramble mutation, shuffles a segment.

To mock their random draws, patch ``pyevolve.perturbations.permutation.mutation.rand_randint`` (and ``rand_shuffle``).
"""  # noqa: E501
from ... import Util
from random import randint as rand_randint
from random import shuffle as rand_shuffle
from ...representations.G1DList import G1DList
from ..MutationRate import mutation_unit


@mutation_unit("genome")
def G1DListMutatorExchange(genome: G1DList, **args):
    """
        The mutator of G1DList, Exchange Mutation (EM): swaps the cities at two different positions.

        ::: {.callout-note}
        this mutator is `Data Type Independent`
        :::
    """

    mutations = 0
    pmut = args["pmut"]
    if pmut <= 0.0:
        return mutations
    if not Util.randomFlipCoin(pmut):
        return mutations

    listSize = len(genome)

    to_remove = rand_randint(0, listSize - 1)
    while True:
        to_insert = rand_randint(0, listSize - 1)
        if to_remove != to_insert:
            break

    Util.listSwapElement(genome.genomeList, to_insert, to_remove)
    mutations = mutations + 1

    return mutations


@mutation_unit("genome")
def G1DListMutatorSimpleInversion(genome, **args):
    """
        The mutator of G1DList, Simple Inversion Mutation (SIM): reverses the segment between two cut points.

        ::: {.callout-note}
        this mutator is `Data Type Independent`
        :::
    """

    mutations = 0
    pmut = args["pmut"]
    if pmut <= 0.0:
        return mutations
    if not Util.randomFlipCoin(pmut):
        return mutations

    cuts = [rand_randint(0, len(genome)), rand_randint(0, len(genome))]

    if cuts[0] > cuts[1]:
        Util.listSwapElement(cuts, 0, 1)

    if (cuts[1] - cuts[0]) <= 0:
        cuts[1] = rand_randint(cuts[0], len(genome))

    part = genome[cuts[0]:cuts[1]]
    if len(part) == 0:
        return mutations

    part.reverse()
    genome[cuts[0]:cuts[1]] = part
    mutations += 1

    return mutations


@mutation_unit("genome")
def G1DListMutatorScramble(genome, **args):
    """
        The mutator of G1DList, Scramble Mutation (SM): shuffles the segment between two cut points.

        ::: {.callout-note}
        this mutator is `Data Type Independent`
        :::
    """

    mutations = 0
    pmut = args["pmut"]
    if pmut <= 0.0:
        return mutations
    if not Util.randomFlipCoin(pmut):
        return mutations

    cuts = [rand_randint(0, len(genome)), rand_randint(0, len(genome))]

    if cuts[0] > cuts[1]:
        Util.listSwapElement(cuts, 0, 1)

    if (cuts[1] - cuts[0]) <= 0:
        cuts[1] = rand_randint(cuts[0], len(genome))

    part = genome[cuts[0]:cuts[1]]
    if len(part) == 0:
        return mutations

    rand_shuffle(part)
    genome[cuts[0]:cuts[1]] = part
    mutations += 1

    return mutations


@mutation_unit("genome")
def G1DListMutatorDisplacement(genome, **args):
    """
        The mutator of G1DList, Displacement Mutation (DM): moves a segment to a random position.

        ::: {.callout-note}
        this mutator is `Data Type Independent`
        :::
    """

    mutations = 0
    pmut = args["pmut"]
    if pmut <= 0.0:
        return mutations
    if not Util.randomFlipCoin(pmut):
        return mutations

    cuts = [rand_randint(0, len(genome)), rand_randint(0, len(genome))]

    if cuts[0] > cuts[1]:
        Util.listSwapElement(cuts, 0, 1)

    if (cuts[1] - cuts[0]) <= 0:
        cuts[1] = rand_randint(cuts[0], len(genome))

    part = genome[cuts[0]:cuts[1]]

    del genome.genomeList[cuts[0]:cuts[1]]

    cut = rand_randint(0, len(genome))
    genome.genomeList[cut:cut] = part
    mutations += 1

    return mutations


@mutation_unit("genome")
def G1DListMutatorInversion(genome, **args):
    """
        The mutator of G1DList, Inversion Mutation (IVM): moves a segment to a random position and reverses it.

        ::: {.callout-note}
        this mutator is `Data Type Independent`
        :::
    """

    mutations = 0
    pmut = args["pmut"]
    if pmut <= 0.0:
        return mutations
    if not Util.randomFlipCoin(pmut):
        return mutations

    cuts = [rand_randint(0, len(genome)), rand_randint(0, len(genome))]

    if cuts[0] > cuts[1]:
        Util.listSwapElement(cuts, 0, 1)

    if (cuts[1] - cuts[0]) <= 0:
        cuts[1] = rand_randint(cuts[0], len(genome))

    part = genome[cuts[0]:cuts[1]]

    del genome.genomeList[cuts[0]:cuts[1]]

    cut = rand_randint(0, len(genome))
    part.reverse()
    genome.genomeList[cut:cut] = part
    mutations += 1

    return mutations


@mutation_unit("genome")
def G1DListMutatorInsertion(genome, **args):
    """
        The mutator of G1DList, Insertion Mutation (ISM): moves one city to another position.

        ::: {.callout-note}
        this mutator is `Data Type Independent`
        :::
    """
    mutations = 0
    pmut = args["pmut"]
    if pmut <= 0.0:
        return mutations
    if not Util.randomFlipCoin(pmut):
        return mutations

    listSize = len(genome)

    to_remove = rand_randint(0, listSize - 1)
    while True:
        to_insert = rand_randint(0, listSize - 1)
        if to_remove != to_insert:
            break

    val = genome.genomeList.pop(to_remove)
    genome.genomeList.insert(to_insert, val)
    mutations = mutations + 1

    return mutations
