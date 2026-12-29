import math
import weakref

from .. import Util
from random import randint as rand_randint, gauss as rand_gauss, uniform as rand_uniform


from .. import Consts


# 1D List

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
    mutations = args["pmut"] * listSize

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


def G1DListMutatorIntegerRange(genome, **args):
    """ Simple integer range mutator for G1DList

    Accepts the *rangemin* and *rangemax* genome parameters, both optional.

    """

    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = args["pmut"] * listSize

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


def G1DListMutatorRealRange(genome, **args):
    """ Simple real range mutator for G1DList

    Accepts the *rangemin* and *rangemax* genome parameters, both optional.

    """

    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = args["pmut"] * (listSize)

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


def G1DListMutatorIntegerGaussianGradient(genome, **args):
    """ A gaussian mutator for G1DList of Integers

    Accepts the *rangemin* and *rangemax* genome parameters, both optional.
    The random distribution is set with mu=1.0 and std=0.0333

    Same as IntegerGaussian, except that this uses relative gradient rather than absolute gaussian.
    A value is randomly generated about gauss(mu=1, sigma=.0333) and multiplied by the gene to drift it up or down (depending on what side of 1 the random value falls on) and cast to integer

    """  # noqa: E501

    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = args["pmut"] * (listSize)

    mu = Consts.CDefGaussianGradientMU
    sigma = Consts.CDefGaussianGradientSIGMA

    if mutations < 1.0:
        mutations = 0
        for it in range(listSize):
            if Util.randomFlipCoin(args["pmut"]):
                final_value = int(genome[it] * abs(rand_gauss(mu, sigma)))

                final_value = min(final_value, genome.getParam("rangemax", Consts.CDefRangeMax))
                final_value = max(final_value, genome.getParam("rangemin", Consts.CDefRangeMin))

                genome[it] = final_value
                mutations += 1
    else:
        for it in range(int(round(mutations))):
            which_gene = rand_randint(0, listSize - 1)
            final_value = int(genome[which_gene] * abs(rand_gauss(mu, sigma)))

            final_value = min(final_value, genome.getParam("rangemax", Consts.CDefRangeMax))
            final_value = max(final_value, genome.getParam("rangemin", Consts.CDefRangeMin))

            genome[which_gene] = final_value

    return int(mutations)


def G1DListMutatorIntegerGaussian(genome, **args):
    """ A gaussian mutator for G1DList of Integers

    Accepts the *rangemin* and *rangemax* genome parameters, both optional.
    Also accepts the parameter *gauss_mu* and the *gauss_sigma* which respectively represents the mean and the std. dev. of the random distribution.

    """  # noqa: E501

    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = args["pmut"] * (listSize)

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
                final_value = genome[it] + int(rand_gauss(mu, sigma))

                final_value = min(final_value, genome.getParam("rangemax", Consts.CDefRangeMax))
                final_value = max(final_value, genome.getParam("rangemin", Consts.CDefRangeMin))

                genome[it] = final_value
                mutations += 1
    else:
        for it in range(int(round(mutations))):
            which_gene = rand_randint(0, listSize - 1)
            final_value = genome[which_gene] + int(rand_gauss(mu, sigma))

            final_value = min(final_value, genome.getParam("rangemax", Consts.CDefRangeMax))
            final_value = max(final_value, genome.getParam("rangemin", Consts.CDefRangeMin))

            genome[which_gene] = final_value

    return int(mutations)


def G1DListMutatorRealGaussian(genome, **args):
    """ The mutator of G1DList, Gaussian Mutator

    Accepts the *rangemin* and *rangemax* genome parameters, both optional.
    Also accepts the parameter *gauss_mu* and the *gauss_sigma* which respectively represents the mean and the std. dev. of the random distribution.

    """  # noqa: E501

    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = args["pmut"] * (listSize)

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
    mutations = args["pmut"] * (listSize)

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

def G1DListMutatorIntegerBinary(genome, **args):
    """ The mutator of G1DList, the binary mutator

    This mutator will random change the 0 and 1 elements of the 1D List.

    """
    if args["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = args["pmut"] * (listSize)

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
    mutations = args["pmut"] * listSize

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


def G1DListMutatorAlleleGaussian(genome, **arguments):
    """An allele-based mutator based on G1DListMutatorRealGaussian.

    Accepts the parameter *gauss_mu* and the *gauss_sigma* which respectively represents the mean and the std. dev. of the random distribution.
    """  # noqa: E501

    if arguments["pmut"] <= 0.0:
        return 0
    listSize = len(genome)
    mutations = arguments["pmut"] * listSize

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
