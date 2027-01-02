import math
import weakref

from .. import Util
from random import randint as rand_randint, gauss as rand_gauss, uniform as rand_uniform


from .. import Consts
from .MutationRate import expected_mutations, mutation_unit
from ._blocks import _block_groups, _block_size, _gene_values, _group_of, _range_function


# 1D List

@mutation_unit("gene")
def G1DListMutatorSwap(genome, **args):
    """
        The mutator of G1DList, Swap Mutator

        ::: {.callout-note}
        this mutator is `Data Type Independent`
        :::
    """
    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = expected_mutations(args, listSize)

    if mutations < 1.0:
        mutations = 0
        for it in range(listSize):
            if Util.randomFlipCoin(args["pmut"]):
                Util.listSwapElement(genome, it, rand_randint(0, listSize - 1))
                mutations += 1
    else:
        for it in range(int(round(mutations))):
            Util.listSwapElement(genome, rand_randint(0, listSize - 1), rand_randint(0, listSize - 1))

    return int(mutations)


@mutation_unit("gene")
def G1DListMutatorIntegerRange(genome, **args):
    """ Simple integer range mutator for G1DList

    Accepts the *rangemin* and *rangemax* genome parameters, both optional.

    """

    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = expected_mutations(args, listSize)

    if mutations < 1.0:
        mutations = 0
        for it in range(listSize):
            if Util.randomFlipCoin(args["pmut"]):
                genome[it] = rand_randint(genome.getParam("rangemin", Consts.CDefRangeMin),
                                          genome.getParam("rangemax", Consts.CDefRangeMax))
                mutations += 1

    else:
        for it in range(int(round(mutations))):
            which_gene = rand_randint(0, listSize - 1)
            genome[which_gene] = rand_randint(genome.getParam("rangemin", Consts.CDefRangeMin),
                                              genome.getParam("rangemax", Consts.CDefRangeMax))

    return int(mutations)


@mutation_unit("gene")
def G1DListMutatorRealRange(genome, **args):
    """ Simple real range mutator for G1DList

    Accepts the *rangemin* and *rangemax* genome parameters, both optional.

    """

    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = expected_mutations(args, listSize)

    if mutations < 1.0:
        mutations = 0
        for it in range(listSize):
            if Util.randomFlipCoin(args["pmut"]):
                genome[it] = rand_uniform(genome.getParam("rangemin", Consts.CDefRangeMin),
                                          genome.getParam("rangemax", Consts.CDefRangeMax))
                mutations += 1

    else:
        for it in range(int(round(mutations))):
            which_gene = rand_randint(0, listSize - 1)
            genome[which_gene] = rand_uniform(genome.getParam("rangemin", Consts.CDefRangeMin),
                                              genome.getParam("rangemax", Consts.CDefRangeMax))

    return int(mutations)


@mutation_unit("gene")
def G1DListMutatorIntegerGaussianGradient(genome, **args):
    """ A gaussian mutator for G1DList of Integers

    Accepts the *rangemin* and *rangemax* genome parameters, both optional.
    The random distribution is set with mu=1.0 and std=0.0333

    Same as IntegerGaussian, except that this uses relative gradient rather than absolute gaussian.
    A value is randomly generated about gauss(mu=1, sigma=.0333) and multiplied by the gene to drift it up or down (depending on what side of 1 the random value falls on) and rounded to an integer

    """  # noqa: E501

    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = expected_mutations(args, listSize)

    mu = Consts.CDefGaussianGradientMU
    sigma = Consts.CDefGaussianGradientSIGMA

    if mutations < 1.0:
        mutations = 0
        for it in range(listSize):
            if Util.randomFlipCoin(args["pmut"]):
                final_value = round(genome[it] * abs(rand_gauss(mu, sigma)))

                final_value = min(final_value, genome.getParam("rangemax", Consts.CDefRangeMax))
                final_value = max(final_value, genome.getParam("rangemin", Consts.CDefRangeMin))

                genome[it] = final_value
                mutations += 1
    else:
        for it in range(int(round(mutations))):
            which_gene = rand_randint(0, listSize - 1)
            final_value = round(genome[which_gene] * abs(rand_gauss(mu, sigma)))

            final_value = min(final_value, genome.getParam("rangemax", Consts.CDefRangeMax))
            final_value = max(final_value, genome.getParam("rangemin", Consts.CDefRangeMin))

            genome[which_gene] = final_value

    return int(mutations)


@mutation_unit("gene")
def G1DListMutatorIntegerGaussian(genome, **args):
    """ A gaussian mutator for G1DList of Integers

    Accepts the *rangemin* and *rangemax* genome parameters, both optional.
    Also accepts the parameter *gauss_mu* and the *gauss_sigma* which respectively represents the mean and the std. dev. of the random distribution.
    The step is rounded to the nearest integer (until version 0.9 its fraction was cut off).

    """  # noqa: E501

    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = expected_mutations(args, listSize)

    mu = genome.getParam("gauss_mu")
    sigma = genome.getParam("gauss_sigma")

    if mu is None:
        mu = Consts.CDefG1DListMutIntMU

    if sigma is None:
        sigma = Consts.CDefG1DListMutIntSIGMA

    if mutations < 1.0:
        mutations = 0
        for it in range(listSize):
            if Util.randomFlipCoin(args["pmut"]):
                final_value = genome[it] + round(rand_gauss(mu, sigma))

                final_value = min(final_value, genome.getParam("rangemax", Consts.CDefRangeMax))
                final_value = max(final_value, genome.getParam("rangemin", Consts.CDefRangeMin))

                genome[it] = final_value
                mutations += 1
    else:
        for it in range(int(round(mutations))):
            which_gene = rand_randint(0, listSize - 1)
            final_value = genome[which_gene] + round(rand_gauss(mu, sigma))

            final_value = min(final_value, genome.getParam("rangemax", Consts.CDefRangeMax))
            final_value = max(final_value, genome.getParam("rangemin", Consts.CDefRangeMin))

            genome[which_gene] = final_value

    return int(mutations)


@mutation_unit("gene")
def G1DListMutatorRealGaussian(genome, **args):
    """ The mutator of G1DList, Gaussian Mutator

    Accepts the *rangemin* and *rangemax* genome parameters, both optional.
    Also accepts the parameter *gauss_mu* and the *gauss_sigma* which respectively represents the mean and the std. dev. of the random distribution.

    """  # noqa: E501

    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = expected_mutations(args, listSize)

    mu = genome.getParam("gauss_mu")
    sigma = genome.getParam("gauss_sigma")

    if mu is None:
        mu = Consts.CDefG1DListMutRealMU

    if sigma is None:
        sigma = Consts.CDefG1DListMutRealSIGMA

    if mutations < 1.0:
        mutations = 0
        for it in range(listSize):
            if Util.randomFlipCoin(args["pmut"]):
                final_value = genome[it] + rand_gauss(mu, sigma)

                final_value = min(final_value, genome.getParam("rangemax", Consts.CDefRangeMax))
                final_value = max(final_value, genome.getParam("rangemin", Consts.CDefRangeMin))

                genome[it] = final_value
                mutations += 1
    else:
        for it in range(int(round(mutations))):
            which_gene = rand_randint(0, listSize - 1)
            final_value = genome[which_gene] + rand_gauss(mu, sigma)

            final_value = min(final_value, genome.getParam("rangemax", Consts.CDefRangeMax))
            final_value = max(final_value, genome.getParam("rangemin", Consts.CDefRangeMin))

            genome[which_gene] = final_value

    return int(mutations)


@mutation_unit("gene")
def G1DListMutatorRealGaussianGradient(genome, **args):
    """ The mutator of G1DList, Gaussian Gradient Mutator

    Accepts the *rangemin* and *rangemax* genome parameters, both optional.
    The random distribution is set with mu=1.0 and std=0.0333

    The difference between this routine and the normal Gaussian Real is that the other function generates a gaussian value and adds it to the value.
    If the mu is 0, and the std is 1, a typical value could be 1.8 or -0.5.
    These small values are fine if your range is 0-10, but if your range is much larger, like 0-100,000, a relative gradient makes sense.

    This routine generates a gaussian value with mu=1.0 and std=0.0333 and then the gene is multiplied by this value.
    This will cause the gene to drift no matter how large it is.

    """  # noqa: E501

    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = expected_mutations(args, listSize)

    mu = Consts.CDefGaussianGradientMU
    sigma = Consts.CDefGaussianGradientSIGMA

    if mutations < 1.0:
        mutations = 0
        for it in range(listSize):
            if Util.randomFlipCoin(args["pmut"]):
                final_value = genome[it] * abs(rand_gauss(mu, sigma))

                final_value = min(final_value, genome.getParam("rangemax", Consts.CDefRangeMax))
                final_value = max(final_value, genome.getParam("rangemin", Consts.CDefRangeMin))

                genome[it] = final_value
                mutations += 1
    else:
        for it in range(int(round(mutations))):
            which_gene = rand_randint(0, listSize - 1)
            final_value = genome[which_gene] * abs(rand_gauss(mu, sigma))

            final_value = min(final_value, genome.getParam("rangemax", Consts.CDefRangeMax))
            final_value = max(final_value, genome.getParam("rangemin", Consts.CDefRangeMin))

            genome[which_gene] = final_value

    return int(mutations)


# The spread of each parent population, computed once per generation: population -> (generation, individuals, spread).
# Weak keys, so a finished population is not kept alive.
_spread_cache = weakref.WeakKeyDictionary()


def _population_spread(ga_engine):
    """ The mean Euclidean distance of the individuals of the engine's population to its best raw individual

    During `GSimpleGA.step()` the engine's population is still the parent population.
    The result is kept per population and generation, so the children of one generation share one value and the cost stays linear in the population size.
    The list of individuals is part of the key too, since `GPopulation.create()` replaces it when `evolve()` starts again.
    """  # noqa: E501
    population = ga_engine.getPopulation()
    generation = ga_engine.getCurrentGeneration()
    cached = _spread_cache.get(population)
    if cached is not None and cached[0] == generation and cached[1] is population.internalPop:
        return cached[2]
    best = population.bestRaw().genomeList
    spread = sum(math.dist(individual.genomeList, best) for individual in population) / len(population)
    _spread_cache[population] = (generation, population.internalPop, spread)
    return spread


@mutation_unit("genome")
def G1DListMutatorRealGaussianSpread(genome, **args):
    """ A gaussian mutator for G1DList of real values whose step follows the spread of the population

    The standard deviation is `sigma = clip(gauss_sigma_factor * spread, gauss_sigma_min, gauss_sigma_max)`, where `spread` is the mean Euclidean distance of the individuals of the parent population to its best individual by raw score (`GPopulation.bestRaw()`), also with scaling and when minimizing.
    So the steps are large while the population is spread out and small once it has converged.
    The spread is computed once per generation.

    Unlike `G1DListMutatorRealGaussian`, *pmut* is the probability **per genome**, not per gene: a mutated genome gets a Gaussian step with mean 0 on every gene, each gene its own step.
    The new values are clipped to *rangemin* and *rangemax*.

    Genome parameters, all optional:

    - *gauss_sigma_factor*: multiplies the spread (default `Consts.CDefG1DListMutRealSpreadSigmaFactor`, 1.0)
    - *gauss_sigma_min*: lower limit of sigma (default `Consts.CDefG1DListMutRealSpreadSigmaMin`, 0.001)
    - *gauss_sigma_max*: upper limit of sigma (default `Consts.CDefG1DListMutRealSpreadSigmaMax`, no limit)
    - *rangemin*, *rangemax*: limits of the genes (default `Consts.CDefRangeMin`, `Consts.CDefRangeMax`)

    It needs the engine (`ga_engine`, which `GSimpleGA` passes) and raises `ValueError` without it.

    ### Returns

    the number of changed genes: the genome's length, or 0 if it is not mutated

    ::: {.callout-note title="Added in version 0.9"}
    The *G1DListMutatorRealGaussianSpread* mutator.
    :::
    """  # noqa: E501
    if args["pmut"] <= 0.0 or not Util.randomFlipCoin(args["pmut"]):
        return 0
    ga_engine = args.get("ga_engine")
    if ga_engine is None:
        Util.raiseException("G1DListMutatorRealGaussianSpread needs the GA engine (ga_engine) "
                            "to measure the spread of the population", ValueError)

    sigma_min = genome.getParam("gauss_sigma_min", Consts.CDefG1DListMutRealSpreadSigmaMin)
    sigma_max = genome.getParam("gauss_sigma_max", Consts.CDefG1DListMutRealSpreadSigmaMax)
    sigma_factor = genome.getParam("gauss_sigma_factor", Consts.CDefG1DListMutRealSpreadSigmaFactor)
    sigma = min(sigma_max, max(sigma_min, sigma_factor * _population_spread(ga_engine)))

    low = genome.getParam("rangemin", Consts.CDefRangeMin)
    high = genome.getParam("rangemax", Consts.CDefRangeMax)
    for it in range(len(genome)):
        genome[it] = min(high, max(low, genome[it] + rand_gauss(0.0, sigma)))

    return len(genome)


@mutation_unit("part")
def G1DListMutatorRealGaussianBlock(genome, **args):
    """ A gaussian mutator for G1DList of real values that moves whole blocks of genes

    A block is a group of *block_size* neighbouring genes that describe one object, e.g. `x1, y1, x2, y2, ...` with *block_size* 2.
    Every gene of a chosen block gets its own Gaussian step, so an object moves in all its directions at once.

    *pmut* is the probability **per block**, and every block is chosen or not by its own coin flip, so the number of changed blocks varies and can be 0.
    `G1DListMutatorRealGaussian` differs: once `pmut * length` is at least 1, it always changes that (rounded) number of genes.

    Genome parameters, all optional; those marked with * are one number or a list with one value per gene of the block, e.g. `[0.03, 0.06]` for axes with different scales:

    - *block_size*: number of genes in a block (default `Consts.CDefG1DListBlockSize`, 1)
    - *gauss_mu*: mean of the steps (default `Consts.CDefG1DListMutRealMU`, 0)
    - *gauss_sigma* *: standard deviation of the steps (default `Consts.CDefG1DListMutRealSIGMA`, 1, far too large for genes from 0 to 1, so set it to fit the range)
    - *rangemin* *, *rangemax* *: limits of the genes (default `Consts.CDefRangeMin`, `Consts.CDefRangeMax`)
    - *range_mode*: what happens to a value outside the limits (default `Consts.CDefG1DListRangeMode`, `"clip"`): `"clip"` sets it to the limit, `"reflect"` mirrors it back inside, so blocks do not collect on the border

    It raises `ValueError` if *block_size* does not divide the genome length, a list has not *block_size* values or *range_mode* is unknown.

    ### Returns

    the number of changed blocks

    ::: {.callout-note title="Added in version 0.10"}
    The *G1DListMutatorRealGaussianBlock* mutator.
    :::
    """  # noqa: E501
    if args["pmut"] <= 0.0:
        return 0
    block_size = _block_size(genome)
    into_range = _range_function(genome)
    mu = genome.getParam("gauss_mu", Consts.CDefG1DListMutRealMU)
    sigmas = _gene_values("gauss_sigma", genome.getParam("gauss_sigma", Consts.CDefG1DListMutRealSIGMA), block_size)
    lows = _gene_values("rangemin", genome.getParam("rangemin", Consts.CDefRangeMin), block_size)
    highs = _gene_values("rangemax", genome.getParam("rangemax", Consts.CDefRangeMax), block_size)

    mutations = 0
    for start in range(0, len(genome), block_size):
        if Util.randomFlipCoin(args["pmut"]):
            for offset in range(block_size):
                it = start + offset
                genome[it] = into_range(genome[it] + rand_gauss(mu, sigmas[offset]), lows[offset], highs[offset])
            mutations += 1

    return mutations


@mutation_unit("genome", own_rate="block_range_rate")
def G1DListMutatorRealRangeBlock(genome, **args):
    """ A mutator for G1DList of real values that moves one block of genes to a random place

    A block is a group of *block_size* neighbouring genes that describe one object, e.g. `x1, y1, x2, y2, ...` with *block_size* 2.
    Every gene of one random block gets a new uniform value between *rangemin* and *rangemax*, which frees an object that is stuck in a useless place.

    It moves at most one block per call, with the probability *block_range_rate* **per genome**.
    Its own rate is useful when it is chained with another mutator, since all mutators of a genome get the same *pmut*:

    ```python
    genome.setParams(block_size=2, block_range_rate=0.1)
    genome.mutator.set(G1DListMutatorRealGaussianBlock)
    genome.mutator += G1DListMutatorRealRangeBlock
    ```

    Genome parameters, all optional; those marked with * are one number or a list with one value per gene of the block:

    - *block_size*: number of genes in a block (default `Consts.CDefG1DListBlockSize`, 1)
    - *block_range_rate*: probability per genome of moving a block (default: *pmut*); *pmut* 0 switches the mutator off, also when this rate is set
    - *rangemin* *, *rangemax* *: limits of the genes (default `Consts.CDefRangeMin`, `Consts.CDefRangeMax`)

    It raises `ValueError` if *block_size* does not divide the genome length or a list has not *block_size* values.

    ### Returns

    the number of changed blocks, 0 or 1

    ::: {.callout-note title="Added in version 0.10"}
    The *G1DListMutatorRealRangeBlock* mutator.
    :::
    """  # noqa: E501
    if args["pmut"] <= 0.0:
        return 0
    block_size = _block_size(genome)
    lows = _gene_values("rangemin", genome.getParam("rangemin", Consts.CDefRangeMin), block_size)
    highs = _gene_values("rangemax", genome.getParam("rangemax", Consts.CDefRangeMax), block_size)
    if not Util.randomFlipCoin(genome.getParam("block_range_rate", args["pmut"])):
        return 0

    start = block_size * rand_randint(0, len(genome) // block_size - 1)
    genome[start:start + block_size] = [rand_uniform(low, high) for low, high in zip(lows, highs)]
    return 1


@mutation_unit("genome", own_rate="block_swap_rate")
def G1DListMutatorSwapBlock(genome, **args):
    """ A mutator for G1DList that exchanges two blocks of genes inside the genome

    A block is a group of *block_size* neighbouring genes that describe one object, e.g. `x1, y1, x2, y2, ...` with *block_size* 2.

    *block_groups* is for genomes with several kinds of objects: the number of blocks of each kind, in genome order, e.g. `[75, 100]` for 75 sensors of one type and then 100 of another.
    Exchanging two blocks of one kind changes nothing in such a solution, so the two blocks always come from different groups: a random block, and a random one of all blocks outside its group.
    Without *block_groups*, any two different blocks are exchanged.

    It makes at most one exchange per call, with the probability *block_swap_rate* **per genome**, so it can be chained with other mutators at its own rate (see `G1DListMutatorRealRangeBlock`).

    Genome parameters, all optional:

    - *block_size*: number of genes in a block (default `Consts.CDefG1DListBlockSize`, 1)
    - *block_groups*: number of blocks of each kind (default: no kinds)
    - *block_swap_rate*: probability per genome of an exchange (default: *pmut*); *pmut* 0 switches the mutator off, also when this rate is set

    It raises `ValueError` if *block_size* does not divide the genome length or *block_groups* does not add up to the number of blocks.

    ::: {.callout-note}
    this mutator is `Data Type Independent`
    :::

    ### Returns

    the number of exchanges, 0 or 1; always 0 if there is only one block or one group

    ::: {.callout-note title="Added in version 0.10"}
    The *G1DListMutatorSwapBlock* mutator.
    :::
    """  # noqa: E501
    if args["pmut"] <= 0.0:
        return 0
    block_size = _block_size(genome)
    block_count = len(genome) // block_size
    groups = _block_groups(genome, block_count)
    if not Util.randomFlipCoin(genome.getParam("block_swap_rate", args["pmut"])):
        return 0

    one = rand_randint(0, block_count - 1)
    # the blocks that must not be the partner: the group of the first block, or only the block itself
    first, count = (one, 1) if groups is None else _group_of(one, groups)
    if count == block_count:
        return 0
    other = rand_randint(0, block_count - count - 1)
    if other >= first:
        other += count

    one, other = (slice(block * block_size, (block + 1) * block_size) for block in (one, other))
    genome[one], genome[other] = genome[other], genome[one]
    return 1


def _push_apart(index, places, radii, lows, highs):
    """Return the mean push `(x, y)` on one disc: from every disc that overlaps it and every border that it crosses."""
    x, y = places[index]
    radius = radii[index]
    push_x = push_y = 0.0
    pushes = 0
    for other, (other_x, other_y) in enumerate(places):
        delta_x, delta_y = x - other_x, y - other_y
        squared = delta_x * delta_x + delta_y * delta_y
        reach = radius + radii[other]
        # squared is 0 for the disc itself and for a disc at the same place, which gives no direction
        if 0.0 < squared < reach * reach:
            factor = reach / math.sqrt(squared) - 1.0
            push_x += factor * delta_x
            push_y += factor * delta_y
            pushes += 1
    if x - radius < lows[0]:
        push_x += lows[0] + radius - x
        pushes += 1
    if x + radius > highs[0]:
        push_x += highs[0] - radius - x
        pushes += 1
    if y - radius < lows[1]:
        push_y += lows[1] + radius - y
        pushes += 1
    if y + radius > highs[1]:
        push_y += highs[1] - radius - y
        pushes += 1
    return (push_x / pushes, push_y / pushes) if pushes else (0.0, 0.0)


def G1DListMutatorVirtualForceBlock(genome, **args):
    """ A local search for G1DList that pushes overlapping discs apart, without calling the evaluator

    A block is a group of *block_size* neighbouring genes that describe one object, and its first two genes are the coordinates of the object on a map, e.g. `x1, y1, x2, y2, ...` with *block_size* 2.
    Every object is a disc with a radius, e.g. a sensor and its range.

    One after the other, every disc is pushed by all discs that overlap it and by the borders of the map that it crosses.
    Each push alone would move it just far enough to only touch the other disc or the border; it moves by the mean of all pushes.
    This is one pass, not a search for the best place: it only knows the geometry, not your objective.

    It is the virtual force algorithm of Yoon and Kim (2013), [doi 10.1109/TCYB.2013.2250955](https://doi.org/10.1109/TCYB.2013.2250955), without attraction, which they apply to every child of a genetic algorithm that maximizes the area covered by sensors; it goes back to Zou and Chakrabarty.
    Chain it after the other mutators:

    ```python
    genome.setParams(block_size=2, block_groups=[10, 27], block_radii=[14, 8])
    genome.mutator.set(G1DListMutatorRealGaussianBlock)
    genome.mutator += G1DListMutatorVirtualForceBlock
    ```

    Genome parameters; those marked with * are one number or a list with one value per gene of the block:

    - *block_size*: number of genes in a block, at least 2 (required, since the default is 1)
    - *block_radii*: the radius of all discs, or a list with one radius per group of *block_groups* (required); smaller radii than the real ones allow some overlap
    - *block_groups*: number of blocks of each kind, in genome order (default: all blocks are of one kind)
    - *block_force_rate*: probability per genome (default `Consts.CDefG1DListBlockForceRate`, 1.0, every child); *pmut* 0 switches the mutator off, also when this rate is set
    - *rangemin* *, *rangemax* *: limits of the genes and borders of the map (default `Consts.CDefRangeMin`, `Consts.CDefRangeMax`)

    It raises `ValueError` if *block_radii* is missing or does not have one value per group, *block_size* is below 2 or does not divide the genome length, *block_groups* does not add up to the number of blocks or a list has not *block_size* values.

    The time grows with the square of the number of blocks.

    ### Returns

    the number of moved blocks

    ::: {.callout-note title="Added in version 0.10"}
    The *G1DListMutatorVirtualForceBlock* mutator.
    :::
    """  # noqa: E501
    if args["pmut"] <= 0.0:
        return 0
    block_size = _block_size(genome)
    if block_size < 2:
        Util.raiseException("G1DListMutatorVirtualForceBlock needs a block_size of at least 2: the first two genes of "
                            "a block are its coordinates", ValueError)
    block_count = len(genome) // block_size
    groups = _block_groups(genome, block_count) or [block_count]
    group_radii = genome.getParam("block_radii")
    if group_radii is None:
        Util.raiseException("G1DListMutatorVirtualForceBlock needs the genome parameter block_radii", ValueError)
    group_radii = _gene_values("block_radii", group_radii, len(groups), "the number of groups")
    lows = _gene_values("rangemin", genome.getParam("rangemin", Consts.CDefRangeMin), block_size)
    highs = _gene_values("rangemax", genome.getParam("rangemax", Consts.CDefRangeMax), block_size)
    if not Util.randomFlipCoin(genome.getParam("block_force_rate", Consts.CDefG1DListBlockForceRate)):
        return 0

    radii = [radius for count, radius in zip(groups, group_radii) for _ in range(count)]
    starts = range(0, len(genome), block_size)
    places = [(genome[start], genome[start + 1]) for start in starts]
    moved = 0
    for index, start in enumerate(starts):
        push = _push_apart(index, places, radii, lows, highs)
        if push != (0.0, 0.0):
            places[index] = tuple(min(high, max(low, place + step))
                                  for place, step, low, high in zip(places[index], push, lows, highs))
            genome[start:start + 2] = places[index]
            moved += 1
    return moved


@mutation_unit("gene")
def G1DListMutatorIntegerBinary(genome, **args):
    """ The mutator of G1DList, the binary mutator

    This mutator will random change the 0 and 1 elements of the 1D List.

    """
    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = expected_mutations(args, listSize)

    if mutations < 1.0:
        mutations = 0
        for it in range(listSize):
            if Util.randomFlipCoin(args["pmut"]):
                if genome[it] == 0:
                    genome[it] = 1
                elif genome[it] == 1:
                    genome[it] = 0

                mutations += 1
    else:
        for it in range(int(round(mutations))):
            which_gene = rand_randint(0, listSize - 1)
            if genome[which_gene] == 0:
                genome[which_gene] = 1
            elif genome[which_gene] == 1:
                genome[which_gene] = 0

    return int(mutations)


@mutation_unit("gene")
def G1DListMutatorAllele(genome, **args):
    """
        The mutator of G1DList, Allele Mutator

        To use this mutator, you must specify the *allele* genome parameter with the
        ### Parameters

        - `class`: `GAllele.GAlleles` instance.
    """
    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = expected_mutations(args, listSize)

    allele = genome.getParam("allele", None)
    if allele is None:
        Util.raiseException("to use the G1DListMutatorAllele, you must specify the 'allele' parameter", TypeError)

    if mutations < 1.0:
        mutations = 0
        for it in range(listSize):
            if Util.randomFlipCoin(args["pmut"]):
                new_val = allele[it].getRandomAllele()
                genome[it] = new_val
                mutations += 1
    else:
        for it in range(int(round(mutations))):
            which_gene = rand_randint(0, listSize - 1)
            new_val = allele[which_gene].getRandomAllele()
            genome[which_gene] = new_val

    return int(mutations)


@mutation_unit("gene")
def G1DListMutatorAlleleGaussian(genome, **arguments):
    """An allele-based mutator based on G1DListMutatorRealGaussian.

    Accepts the parameter *gauss_mu* and the *gauss_sigma* which respectively represents the mean and the std. dev. of the random distribution.
    """  # noqa: E501

    if arguments["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = expected_mutations(arguments, listSize)

    mu = genome.getParam("gauss_mu")
    sigma = genome.getParam("gauss_sigma")
    if mu is None:
        mu = Consts.CDefG1DListMutRealMU
    if sigma is None:
        sigma = Consts.CDefG1DListMutRealSIGMA

    allele = genome.getParam("allele", None)
    if allele is None:
        Util.raiseException("to use this mutator, you must specify the 'allele' parameter", TypeError)

    if mutations < 1.0:
        mutations = 0
        for it in range(listSize):
            if Util.randomFlipCoin(arguments["pmut"]):
                final_value = genome[it] + rand_gauss(mu, sigma)
                assert len(allele[it].beginEnd) == 1, "only single ranges are supported"
                rangemin, rangemax = allele[it].beginEnd[0]
                final_value = min(final_value, rangemax)
                final_value = max(final_value, rangemin)
                genome[it] = final_value
                mutations += 1
    else:
        for it in range(int(round(mutations))):
            which_gene = rand_randint(0, listSize - 1)
            final_value = genome[which_gene] + rand_gauss(mu, sigma)
            assert len(allele[which_gene].beginEnd) == 1, "only single ranges are supported"
            rangemin, rangemax = allele[which_gene].beginEnd[0]
            final_value = min(final_value, rangemax)
            final_value = max(final_value, rangemin)
            genome[which_gene] = final_value
    return int(mutations)
