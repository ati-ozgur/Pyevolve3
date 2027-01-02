from __future__ import annotations

import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # type hints only: Consts imports this module and GPopulation imports Consts
    from ..GPopulation import GPopulation

# the first weights of SelectorExplorationExploitationBalance, as in its article
EEBS_EXPLOITATION_WEIGHT = 0.2
EEBS_EXPLORATION_WEIGHT = 0.8

_RENAMED = {
    "SelectorFitnessProportional": (
        "SelectorRankProportional (the fitness proportional selection of the books is Selectors.GRouletteWheel)"
    ),
}


def __getattr__(name):
    """Say the new name of a renamed selector; an ImportError, so that its text also reaches `from ... import ...`"""
    if name in _RENAMED:
        raise ImportError(f"{name} was renamed in version 0.10 to {_RENAMED[name]}")
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def _rank_counts(population):
    """``len(population)`` for the individuals tied with the best raw score, then one less for every next one."""
    count = len(population)
    counts = [0] * count
    best_score = population.bestRaw().score
    for index in range(len(population)):
        if population[index].score != best_score:
            count -= 1
        counts[index] = count
    return counts


def _select_by_rank_weights(selector, population, args, weights_from_counts, settings=()):
    """Sort the population, compute (or reuse) the selector's weights from ``_rank_counts`` and pick one individual.

    The weights are cached on the selector once per population and generation; the key also tells apart two GAs at the same generation.
    ``settings`` holds the selector's parameters, so a change of them also computes the weights again.
    """  # noqa: E501
    if not population.sorted:
        population.sort()
    pop_size = len(population)
    cache_key = (args.get("popID"), id(population), pop_size, *settings)
    if cache_key != selector.cacheKey:
        selector.cacheKey = cache_key
        selector.probabilityWeights = weights_from_counts(_rank_counts(population), pop_size)
    selected = random.choices(list(range(pop_size)), weights=selector.probabilityWeights)[0]
    return population[selected]


def SelectorRankProportional(population: GPopulation, **args):
    """
        The Rank Proportional Selector: a roulette wheel with the ranks

        With n individuals the best one has the weight n, the next one n - 1, and the worst one 1.
        Individuals that share the best score all have the weight n.
        So the fitness values do not matter, only their order.
        This is linear ranking with nearly the highest pressure, and the results are close to those of `SelectorNewTournament`.

        ::: {.callout-warning title="Changed in version 0.10 (backward incompatible)"}
        Renamed from `SelectorFitnessProportional`, with the same results.
        In books, fitness proportional selection is the roulette wheel with the fitness values: `Selectors.GRouletteWheel`.
        :::
    """  # noqa: E501

    def weights(counts, pop_size):
        total = sum(counts)
        return [count / total for count in counts]

    return _select_by_rank_weights(SelectorRankProportional, population, args, weights)


SelectorRankProportional.probabilityWeights = None
SelectorRankProportional.cacheKey = None


def _linear_ranking_weights(population, selection_pressure):
    """Selection probability of every individual of a population sorted best first.

    Linear ranking (Eiben and Smith, Introduction to Evolutionary Computing, 2nd ed., p. 82): rank ``mu - 1`` for the best down to ``0`` for the worst of ``mu`` individuals, ``P(rank) = (2 - s) / mu + 2 * rank * (s - 1) / (mu * (mu - 1))``.
    Individuals with equal raw scores share the average of their ranks.
    """  # noqa: E501
    size = len(population)
    if size < 2:
        return [1.0] * size
    weights = [0.0] * size
    start = 0
    while start < size:
        end = start
        while end + 1 < size and population[end + 1].score == population[start].score:
            end += 1
        rank = size - 1 - (start + end) / 2.0
        weight = (2 - selection_pressure) / size + 2 * rank * (selection_pressure - 1) / (size * (size - 1))
        for index in range(start, end + 1):
            weights[index] = weight
        start = end + 1
    return weights


def SelectorLinearRanking(population: GPopulation, **args):
    """
        The Linear Ranking Selector, the default selector of ``GSimpleGA``

        Picks an individual with a probability that falls linearly with its rank, from ``s / mu`` for the best to ``(2 - s) / mu`` for the worst of ``mu`` individuals; individuals with equal raw scores share the average of their ranks.
        The selection pressure ``s`` comes from the population parameter *linearRankingPressure* (``1 <= s <= 2``), default ``Consts.CDefLinearRankingPressure = 1.5``; ``s = 1`` picks uniformly, ``s = 2`` never picks the worst.
        The linear ranking selection of the R package GA (``ga_lrSelection`` with ``q`` and ``r``) is the same selection with ``s = q * mu``; its defaults ``q = 2 / mu``, ``r = 2 / (mu * (mu - 1))`` are ``s = 2``.

        Example:
        ```pycon
        >>> ga.getPopulation().setParams(linearRankingPressure=2.0)
        ```

        See more information in the [LRS Selection Operator](https://eprints.ukh.ac.id/id/eprint/201/1/2015_Book_IntroductionToEvolutionaryComp.pdf)
        page:82
    """  # noqa: E501
    from .. import Consts  # here, not at the top: Consts imports this module

    selection_pressure = population.getParam("linearRankingPressure", Consts.CDefLinearRankingPressure)
    if not 1.0 <= selection_pressure <= 2.0:
        raise ValueError(f"linearRankingPressure must be between 1 and 2, got {selection_pressure!r}")

    popSize = len(population)

    if not population.sorted:
        population.sort()

    # one computation per population, generation and pressure; the key also tells apart two GAs at the same generation
    cache_key = (args.get("popID"), id(population), popSize, selection_pressure)
    if cache_key != SelectorLinearRanking.cacheKey:
        SelectorLinearRanking.cacheKey = cache_key
        SelectorLinearRanking.probabilityWeights = _linear_ranking_weights(population, selection_pressure)
    prob_weights = SelectorLinearRanking.probabilityWeights

    selected = random.choices(range(popSize), weights=prob_weights)[0]

    return population[selected]


SelectorLinearRanking.probabilityWeights = None
SelectorLinearRanking.cacheKey = None


def SelectorExponentialRanking(population: GPopulation, **args):
    """
        The Exponential Ranking Selector

        Picks the individual of rank ``i`` (``i = 0`` for the best of ``mu`` individuals) with the probability ``(c - 1) / (c^mu - 1) * c^i``, so every step down in rank multiplies the probability by the base ``c``.
        Individuals tied with the best raw score share the best rank.
        The base comes from the population parameter *exponentialRankingBase* (``0 < c < 1``), default ``Consts.CDefExponentialRankingBase = 0.99``; a smaller base gives a higher selection pressure.
        The nonlinear ranking selection of the R package GA (``ga_nlrSelection`` with ``q``, default ``0.25``) is the same selection with ``c = 1 - q``.

        Example:
        ```pycon
        >>> ga.getPopulation().setParams(exponentialRankingBase=0.75)
        ```

        See more information in the [ERS Selection Operator](https://tik-old.ee.ethz.ch/file/6c0e384dceb283cd4301339a895b72b8/TIK-Report11.pdf)
    """  # noqa: E501
    from .. import Consts  # here, not at the top: Consts imports this module

    c = population.getParam("exponentialRankingBase", Consts.CDefExponentialRankingBase)
    if not 0.0 < c < 1.0:
        raise ValueError(f"exponentialRankingBase must be between 0 and 1 (exclusive), got {c!r}")

    def weights(counts, pop_size):
        return [(c - 1) / (pow(c, pop_size) - 1) * pow(c, pop_size - count) for count in counts]

    return _select_by_rank_weights(SelectorExponentialRanking, population, args, weights, settings=(c,))


SelectorExponentialRanking.probabilityWeights = None
SelectorExponentialRanking.cacheKey = None


def SelectorSplitRanking(population: GPopulation, **args):
    """
        The Split Ranking Selector

        See more information in the [SRS Selection Operator](https://www.tandfonline.com/doi/full/10.1080/00949655.2023.2217463?casa_token=-Bl8otfKRMUAAAAA%3AvnyhGaBQku8ComC-8InY2ig3uWKd0XAaJvW0-3A1lz2531_rBRh8W3TjUim2hGfY0NCaYeTLKVlH)
    """

    lamda1 = 0.3
    lamda2 = 0.7

    # TODO: check the formula against the paper. Before version 0.8 the code multiplied instead of dividing,
    #  (8 * i) / mu * (mu + 2), which gave the better half about 7 times the weight of the worse half at their border
    #  (mu = 10). Dividing, the weights sum to 1 with lamda2 for the better half and lamda1 for the worse half, which
    #  suggests it is the intended formula; but for mu >= 30 the last of the better half then gets less than the first
    #  of the worse half.
    def weights(counts, pop_size):
        return [lamda1 * 8 * count / (pop_size * (pop_size + 2)) if count <= pop_size / 2
                else lamda2 * 8 * count / (pop_size * (3 * pop_size + 2))
                for count in counts]

    return _select_by_rank_weights(SelectorSplitRanking, population, args, weights)


SelectorSplitRanking.probabilityWeights = None
SelectorSplitRanking.cacheKey = None


def SelectorNewTournament(population: GPopulation, **args):
    """
        The New Tournament Selector

        See more information in the [NTS Selection Operator](https://www.tandfonline.com/doi/full/10.1080/00949655.2023.2217463?casa_token=-Bl8otfKRMUAAAAA%3AvnyhGaBQku8ComC-8InY2ig3uWKd0XAaJvW0-3A1lz2531_rBRh8W3TjUim2hGfY0NCaYeTLKVlH)
    """

    # TODO: check the formula against the paper. Before version 0.8 the code multiplied by (3 * mu + 1) instead of
    #  dividing; that only scaled every weight, so the selection probabilities are the same. Dividing, they sum to 1.
    def weights(counts, pop_size):
        return [2 * (3 * count - 1) / (pop_size * (3 * pop_size + 1)) for count in counts]

    return _select_by_rank_weights(SelectorNewTournament, population, args, weights)


SelectorNewTournament.probabilityWeights = None
SelectorNewTournament.cacheKey = None


def eebs_next_weights(exploitation, exploration):
    """The two weights of `SelectorExplorationExploitationBalance` after one selection: the smaller grows by 10%, the larger shrinks by 10%"""  # noqa: E501
    if exploitation < exploration:
        return min(1.0, exploitation * 1.1), max(0.1, exploration * 0.9)
    if exploitation > exploration:
        return max(0.1, exploitation * 0.9), min(1.0, exploration * 1.1)
    return exploitation, exploration


def SelectorExplorationExploitationBalance(population: GPopulation, **args):
    """
        The Exploration Exploitation Balance Selector (EEBS)

        It is Algorithm 1 of Dalkılıç, Özgür and Erdem (2025), [Balancing exploration and exploitation in genetic algorithm optimization: a novel selection operator](https://doi.org/10.1007/s12065-025-01028-8).

        - There are two weights: exploitation starts at 0.2 and exploration at 0.8.
        - The population is sorted, best first. The first `round(size * exploitation)` individuals are the exploitation list, and the others are the exploration list.
        - The larger weight chooses the list, and a random individual of this list is selected. Equal weights choose from the whole population.
        - Then the larger weight shrinks by 10% (not below 0.1) and the smaller one grows by 10% (not above 1).

        A weight that grows by 10% and then shrinks by 10% keeps only 99% of its value, so after some hundred selections both weights are near 0.1.
        Then the two lists take turns, and the exploitation list is about the best tenth of the population: the selection pressure is low at the start of a run and high after it.

        Every GA keeps its own weights, and a new run starts again with 0.2 and 0.8.

        ::: {.callout-warning title="Changed in version 0.10"}
        Before, the two lists had the opposite names, the run started with the best 80% of the population and not with the worst 80%, and the weights were global, so a run started with the weights that the run before it had left.
        :::
    """  # noqa: E501

    if not population.sorted:
        population.sort()

    # the parameters belong to the GA: all its populations share them;
    # an earlier generation than the last one is a new run
    generation = args.get("popID")
    state = population.getParam("eebs_state")
    last = state["generation"] if state else None
    if state is None or (generation is not None and last is not None and generation < last):
        state = {"weights": (EEBS_EXPLOITATION_WEIGHT, EEBS_EXPLORATION_WEIGHT)}
        population.setParams(eebs_state=state)
    state["generation"] = generation

    exploitation, exploration = state["weights"]
    state["weights"] = eebs_next_weights(exploitation, exploration)
    cut = round(len(population) * exploitation)
    if exploitation < exploration:
        candidates = population[cut:]
    elif exploitation > exploration:
        candidates = population[:cut]
    else:
        candidates = population[:]
    # a small population can leave a list empty: then pick from the whole population
    return random.choice(candidates or population[:])
