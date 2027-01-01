"""
    ## `Selectors` -- selection methods module

    This module have the *selection methods*, like roulette wheel, tournament, ranking, etc.
"""

import random
from .. import Consts

_RENAMED = {
    "GTournamentSelector": "SelectorRouletteTournament (the tournament selection of the books is SelectorTournament)",
    "GTournamentSelectorAlternative": "SelectorTournament",
}


def __getattr__(name):
    """Say the new name of a renamed selector; an ImportError, so that its text also reaches `from ... import ...`"""
    if name in _RENAMED:
        raise ImportError(f"{name} was renamed in version 0.10 to {_RENAMED[name]}")
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def GRankBestSelector(population, **args):
    """ The Best Selector - picks the best individual of the population every time (one of them at random when several share the best score).

    This is not rank selection in the usual sense (see ``SelectionRank.SelectorLinearRanking``, the default selector): both parents of every crossover are the same best individual, and a crossover of an individual with itself mostly returns it unchanged, so the GA behaves like an elitist mutation-only search.

    ::: {.callout-warning title="Changed in version 0.8 (backward incompatible)"}
    Renamed from `GRankSelector`, which is removed, and no longer the default selector (now `SelectionRank.SelectorLinearRanking`).
    :::
    """  # noqa: E501

    # Build or retrieve the cached list of indices that have the best value, once per population and generation;
    # the key also tells apart two GAs at the same generation
    cache_key = (args.get("popID"), id(population), len(population))
    if cache_key != GRankBestSelector.cacheKey:
        if population.sortType == Consts.sortType["scaled"]:
            best_val = population.bestFitness().fitness
            indices = [i for i in range(len(population)) if population[i].fitness == best_val]
        else:
            best_val = population.bestRaw().score
            indices = [i for i in range(len(population)) if population[i].score == best_val]

        GRankBestSelector.cacheKey = cache_key
        GRankBestSelector.cacheIndices = indices
    else:
        indices = GRankBestSelector.cacheIndices

    # If for some reason we found no best indices, fall back to uniform selection
    if not indices:
        return population[random.randint(0, len(population) - 1)]

    return population[random.choice(indices)]


GRankBestSelector.cacheKey = None
GRankBestSelector.cacheIndices = None


def GUniformSelector(population, **args):
    """
        The Uniform Selector
    """
    return population[random.randint(0, len(population) - 1)]


def SelectorRouletteTournament(population, **args):
    """
        The Roulette Tournament Selector: a tournament whose pool is drawn with the roulette wheel

        This is **not** the tournament selection of the books, which draws the pool at random: for that, use `SelectorTournament`.
        Here good individuals have an advantage twice, in the draw and in the tournament, so the selection pressure is higher.
        With the scores 30, 9, 8, ..., 1 and a pool of 2, it chooses the best individual in 64% of the cases, and `SelectorTournament` in 19%.

        It accepts the *tournamentPool* population parameter, the size of the pool.

        ::: {.callout-note title="Changed in version 0.6"}
        Changed the parameter `poolSize` to the `tournamentPool`, now the selector
        gets the pool size from the population.
        :::

        ::: {.callout-warning title="Changed in version 0.10 (backward incompatible)"}
        Renamed from `GTournamentSelector`.
        :::
    """  # noqa: E501

    choosen = None
    should_minimize = population.minimax == Consts.minimaxType["minimize"]
    minimax_operator = min if should_minimize else max

    poolSize = population.getParam("tournamentPool", Consts.CDefTournamentPoolSize)
    tournament_pool = [GRouletteWheel(population, **args) for i in range(poolSize)]

    if population.sortType == Consts.sortType["scaled"]:
        choosen = minimax_operator(tournament_pool, key=lambda ind: ind.fitness)
    else:
        choosen = minimax_operator(tournament_pool, key=lambda ind: ind.score)

    return choosen


def SelectorTournament(population, **args):
    """
        The Tournament Selector, as in the books: draw a pool of individuals at random, and the best of them wins

        An individual can be drawn twice (drawing with replacement).
        It accepts the *tournamentPool* population parameter, the size of the pool (default `Consts.CDefTournamentPoolSize`, 2): a larger pool gives a higher selection pressure.

        ::: {.callout-note title="Added in version 0.6"}
        The selector, as `GTournamentSelectorAlternative`.
        :::

        ::: {.callout-warning title="Changed in version 0.10 (backward incompatible)"}
        Renamed from `GTournamentSelectorAlternative`.
        :::
    """  # noqa: E501
    pool_size = population.getParam("tournamentPool", Consts.CDefTournamentPoolSize)
    len_pop = len(population)
    should_minimize = population.minimax == Consts.minimaxType["minimize"]
    minimax_operator = min if should_minimize else max
    tournament_pool = [population[random.randint(0, len_pop - 1)] for i in range(pool_size)]

    if population.sortType == Consts.sortType["scaled"]:
        choosen = minimax_operator(tournament_pool, key=lambda ind: ind.fitness)
    else:
        choosen = minimax_operator(tournament_pool, key=lambda ind: ind.score)

    return choosen


def GRouletteWheel(population, **args):
    """
        The Roulette Wheel selector
    """
    psum = None
    # one wheel per population and generation; the key also tells apart two GAs at the same generation
    cache_key = (args.get("popID"), id(population), len(population))
    if cache_key != GRouletteWheel.cacheKey:
        GRouletteWheel.cacheKey = cache_key
        psum = GRouletteWheel_PrepareWheel(population)
        GRouletteWheel.cacheWheel = psum
    else:
        psum = GRouletteWheel.cacheWheel

    cutoff = random.random()
    lower = 0
    upper = len(population) - 1
    while (upper >= lower):
        i = lower + ((upper - lower) // 2)
        if psum[i] > cutoff:
            upper = i - 1
        else:
            lower = i + 1

    lower = min(len(population) - 1, lower)
    lower = max(0, lower)

    return population.bestFitness(lower)


GRouletteWheel.cacheKey = None
GRouletteWheel.cacheWheel = None


def GRouletteWheel_PrepareWheel(population):
    """
        A preparation for Roulette Wheel selection: the cumulative selection probabilities of the sorted population

        The weight of an individual is its fitness (``scaled`` sort type) or raw score (``raw``), turned so that the
        better gets more:

        - all values ``>= 0``: the value when maximizing, ``max + min - value`` when minimizing
        - all values ``<= 0``: ``value - (max + min)`` when maximizing, ``-value`` when minimizing
        - values of both signs: ``value - min`` when maximizing, ``max - value`` when minimizing (the worst gets 0)
        - all values equal: the same weight for everyone

        ::: {.callout-warning title="Changed in version 0.8 (backward incompatible)"}
        With all values negative the wheel favoured the worst, and with values of both signs it was not built, so
        the second best was always picked.
        :::
    """

    len_pop = len(population)
    population.statistics()

    if population.sortType == Consts.sortType["scaled"]:
        value_max, value_min = population.stats["fitMax"], population.stats["fitMin"]

        def value(individual):
            return individual.fitness
    else:
        value_max, value_min = population.stats["rawMax"], population.stats["rawMin"]

        def value(individual):
            return individual.score

    if value_max == value_min:
        return [(index + 1) / float(len_pop) for index in range(len_pop)]

    population.sort()
    maximize = population.minimax == Consts.minimaxType["maximize"]
    values = [value(population[index]) for index in range(len_pop)]
    if value_min >= 0:
        weights = values if maximize else [-v + value_max + value_min for v in values]
    elif value_max <= 0:
        weights = [v - (value_max + value_min) for v in values] if maximize else [-v for v in values]
    else:
        weights = [v - value_min for v in values] if maximize else [value_max - v for v in values]

    psum = [weights[0]]
    for weight in weights[1:]:
        psum.append(weight + psum[-1])
    return [cumulative / float(psum[-1]) for cumulative in psum]
