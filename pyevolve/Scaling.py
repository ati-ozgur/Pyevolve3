"""
    ## `Scaling` -- scaling schemes module

    This module have the *scaling schemes* like Linear scaling, etc.
"""

import math
import logging

# The lowest score SaturatedScaling scales as it is. e^(-score) overflows below about -709.78, and fitness values
# near the float limit overflow when summed (population average, roulette wheel); at -690 the fitness is about
# -1e299, which leaves room for sums over populations of up to about 1e8 individuals.
SATURATED_MIN_SCORE = -690.0


def LinearScaling(pop):
    """ Linear Scaling scheme

    .. warning :: Linear Scaling is only for positive raw scores

    """
    from . import Consts, Util
    logging.debug("Running linear scaling.")
    pop.statistics()
    c = Consts.CDefScaleLinearMultiplier
    a = b = delta = 0.0

    pop_rawAve = pop.stats["rawAve"]
    pop_rawMax = pop.stats["rawMax"]
    pop_rawMin = pop.stats["rawMin"]

    if pop_rawAve == pop_rawMax:
        a = 1.0
        b = 0.0
    elif pop_rawMin > (c * pop_rawAve - pop_rawMax) / (c - 1.0):
        # Goldberg's test: the worst keeps a non-negative fitness when the best gets c times the average
        delta = pop_rawMax - pop_rawAve
        a = (c - 1.0) * pop_rawAve / delta
        b = pop_rawAve * (pop_rawMax - (c * pop_rawAve)) / delta
    else:
        delta = pop_rawAve - pop_rawMin
        a = pop_rawAve / delta
        b = -pop_rawMin * pop_rawAve / delta

    for i in range(len(pop)):
        f = pop[i].score
        if f < 0.0:
            Util.raiseException("Score %r is negative, linear scaling not supported !" % (f,), ValueError)
        f = f * a + b
        if f < 0:
            f = 0.0
        pop[i].fitness = f


def SigmaTruncScaling(pop):
    """
        Sigma Truncation scaling scheme, allows negative scores
    """
    from . import Consts
    logging.debug("Running sigma truncation scaling.")
    pop.statistics()
    c = Consts.CDefScaleSigmaTruncMultiplier
    pop_rawAve = pop.stats["rawAve"]
    pop_rawDev = pop.stats["rawDev"]
    for i in range(len(pop)):
        f = pop[i].score - pop_rawAve
        f += c * pop_rawDev
        if f < 0:
            f = 0.0
        pop[i].fitness = f


def PowerLawScaling(pop):
    """ Power Law scaling scheme

    .. warning :: Power Law Scaling is only for positive raw scores

    """
    from . import Consts
    from . import Util
    logging.debug("Running power law scaling.")
    k = Consts.CDefScalePowerLawFactor
    for i in range(len(pop)):
        f = pop[i].score
        if f < 0.0:
            Util.raiseException("Score %r is negative, power law scaling not supported !" % (f,), ValueError)
        f = math.pow(f, k)
        pop[i].fitness = f


def BoltzmannScaling(pop):
    """ Boltzmann scaling scheme.
     You can specify the **boltz_temperature** to the population parameters, this parameter will set the start temperature.
     You can specify the **boltz_factor** and the **boltz_min** parameters, the **boltz_factor** is the value that the temperature will be subtracted and the **boltz_min** is the mininum temperature of the scaling scheme.
     The temperature falls every time the population is scaled (about once per generation; the populations of all generations share their parameters).

    .. versionadded: 0.6
       The `BoltzmannScaling` function.

    ::: {.callout-warning title="Changed in version 0.8 (backward incompatible)"}
    The temperature really falls now; before, the lowered temperature was stored under another name (`boltzTemperature`), so every generation used the start temperature minus one **boltz_factor**.
    :::
    """  # noqa: E501
    from . import Consts
    boltz_temperature = pop.getParam("boltz_temperature", Consts.CDefScaleBoltzStart)
    boltz_factor = pop.getParam("boltz_factor", Consts.CDefScaleBoltzFactor)
    boltz_min = pop.getParam("boltz_min", Consts.CDefScaleBoltzMinTemp)

    boltz_temperature -= boltz_factor
    boltz_temperature = max(boltz_temperature, boltz_min)
    pop.setParams(boltz_temperature=boltz_temperature)

    boltz_e = []
    avg = 0.0
    # exp((score - max) / T) / mean(...) is the same fitness as with exp(score / T), but cannot overflow
    max_score = max(pop[i].score for i in range(len(pop)))

    for i in range(len(pop)):
        val = math.exp((pop[i].score - max_score) / boltz_temperature)
        boltz_e.append(val)
        avg += val

    avg /= len(pop)

    for i in range(len(pop)):
        pop[i].fitness = boltz_e[i] / avg


def ExponentialScaling(pop):
    """ Exponential Scaling Scheme.
     The fitness will be the same as (e^score).

    .. versionadded: 0.6
       The `ExponentialScaling` function.
    """
    for i in range(len(pop)):
        score = pop[i].score
        pop[i].fitness = math.exp(score)


def SaturatedScaling(pop):
    """ Saturated Scaling Scheme.
     The fitness will be the same as 1.0-(e^(-score)): it rises with the score and saturates at 1, so differences between large scores shrink.

    .. versionadded: 0.6
       The `SaturatedScaling` function.

    ::: {.callout-warning title="Changed in version 0.8 (backward incompatible)"}
    It computed 1.0-(e^score), which falls as the score rises and is negative for every positive score.
    :::

    Scores below -690 (`SATURATED_MIN_SCORE`) are scaled as -690, so they all get the same, very negative, fitness of about -1e299: e^(-score) overflows below about -709.78, and sums of fitness values near the float limit (population average, roulette wheel) overflow too.
    """  # noqa: E501
    for i in range(len(pop)):
        score = max(pop[i].score, SATURATED_MIN_SCORE)
        pop[i].fitness = -math.expm1(-score)  # 1 - e^(-score), exact also for scores near 0



def RankScaling(pop):
    """ Rank Scaling Scheme.
     The fitness will be calculated according to rank.

    .. versionadded: 0.7
       The `RankScaling` function.
    """
    from . import Consts

    # rank by raw score; not with pop.sort(), which scales a population of the "scaled" sort type again
    pop.internalPop.sort(key=lambda individual: individual.score,
                         reverse=pop.minimax == Consts.minimaxType["maximize"])

    for i in range(len(pop)):
        n = i + 1
        fitness = 1 / math.sqrt(n)
        logging.debug(f"index: {i}, fitness: {fitness}")
        pop[i].fitness = fitness
