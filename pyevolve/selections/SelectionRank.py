from __future__ import annotations

import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # type hints only: Consts imports this module and GPopulation imports Consts
    from ..GPopulation import GPopulation

exploration_weight = 0.8
exploitation_weight = 0.2


def SelectorFitnessProportional(population: GPopulation, **args):
    """
        The Fitness Proportional Selector

        See more information in the [SRS Selection Operator](https://www.tandfonline.com/doi/full/10.1080/00949655.2023.2217463?casa_token=-Bl8otfKRMUAAAAA%3AvnyhGaBQku8ComC-8InY2ig3uWKd0XAaJvW0-3A1lz2531_rBRh8W3TjUim2hGfY0NCaYeTLKVlH)
    """

    popSize = len(population)
    if not population.sorted:
        population.sort()

    if args["popID"] != SelectorFitnessProportional.cachePopID:

        start = popSize
        prob_counts = [0] * popSize
        current_score = population.bestRaw().score
        for index in range(popSize):
            if population[index].score != current_score:
                start = start - 1
            prob_counts[index] = start

        total = sum(prob_counts)
        prob_weights = [a / total for a in prob_counts]
        SelectorFitnessProportional.cachePopID = args["popID"]
        SelectorFitnessProportional.probabilityWeights = prob_weights

    else:
        prob_weights = SelectorFitnessProportional.probabilityWeights

    selected = random.choices(list(range(popSize)), weights=prob_weights)[0]

    x = population[selected]
    return x


SelectorFitnessProportional.cachePopID = None
SelectorFitnessProportional.probabilityWeights = None


def _linear_ranking_weights(population, selection_pressure):
    """Selection probability of every individual of a population sorted best first.

    Linear ranking (Eiben and Smith, Introduction to Evolutionary Computing, 2nd ed., p. 82): rank ``mu - 1`` for
    the best down to ``0`` for the worst of ``mu`` individuals, ``P(rank) = (2 - s) / mu + 2 * rank * (s - 1) /
    (mu * (mu - 1))``. Individuals with equal raw scores share the average of their ranks.
    """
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

        Picks an individual with a probability that falls linearly with its rank, from ``s / mu`` for the best to
        ``(2 - s) / mu`` for the worst of ``mu`` individuals, with the selection pressure ``s = 1.5``; individuals
        with equal raw scores share the average of their ranks.

        See more information in the [LRS Selection Operator](https://eprints.ukh.ac.id/id/eprint/201/1/2015_Book_IntroductionToEvolutionaryComp.pdf)
        page:82
    """

    selection_pressure = 1.5

    popSize = len(population)

    if not population.sorted:
        population.sort()

    # one computation per population and generation; the key also tells apart two GAs at the same generation
    cache_key = (args.get("popID"), id(population), popSize)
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

        See more information in the [ERS Selection Operator](https://tik-old.ee.ethz.ch/file/6c0e384dceb283cd4301339a895b72b8/TIK-Report11.pdf)
    """

    c = 0.99
    popSize = len(population)
    if not population.sorted:
        population.sort()

    if args["popID"] != SelectorExponentialRanking.cachePopID:

        start = popSize
        prob_counts = [0] * popSize
        current_score = population.bestRaw().score
        for index in range(popSize):
            if population[index].score != current_score:
                start = start - 1
            prob_counts[index] = start

        prob_weights = []
        for i in prob_counts:
            prob_weights.append(((c - 1) / ((pow(c, popSize)) - 1) * (pow(c, (popSize - i)))))
        SelectorExponentialRanking.cachePopID = args["popID"]
        SelectorExponentialRanking.probabilityWeights = prob_weights

    else:
        prob_weights = SelectorExponentialRanking.probabilityWeights

    selected = random.choices(list(range(popSize)), weights=prob_weights)[0]

    return population[selected]


SelectorExponentialRanking.probabilityWeights = None
SelectorExponentialRanking.cachePopID = None


def SelectorSplitRanking(population: GPopulation, **args):
    """
        The Split Ranking Selector

        See more information in the [SRS Selection Operator](https://www.tandfonline.com/doi/full/10.1080/00949655.2023.2217463?casa_token=-Bl8otfKRMUAAAAA%3AvnyhGaBQku8ComC-8InY2ig3uWKd0XAaJvW0-3A1lz2531_rBRh8W3TjUim2hGfY0NCaYeTLKVlH)
    """

    lamda1 = 0.3
    lamda2 = 0.7
    popSize = len(population)
    if not population.sorted:
        population.sort()

    if args["popID"] != SelectorSplitRanking.cachePopID:

        start = popSize
        prob_counts = [0] * popSize
        current_score = population.bestRaw().score
        for index in range(popSize):
            if population[index].score != current_score:
                start = start - 1
            prob_counts[index] = start

        prob_weights = []
        for i in prob_counts:
            if (i <= popSize / 2):
                prob_weights.append(lamda1 * ((8 * i) / popSize * (popSize + 2)))
            else:
                prob_weights.append(lamda2 * ((8 * i) / popSize * (3 * popSize + 2)))
        SelectorSplitRanking.cachePopID = args["popID"]
        SelectorSplitRanking.probabilityWeights = prob_weights

    else:
        prob_weights = SelectorSplitRanking.probabilityWeights

    selected = random.choices(list(range(popSize)), weights=prob_weights)[0]

    return population[selected]


SelectorSplitRanking.probabilityWeights = None
SelectorSplitRanking.cachePopID = None


def SelectorNewTournament(population: GPopulation, **args):
    """
        The New Tournament Selector

        See more information in the [NTS Selection Operator](https://www.tandfonline.com/doi/full/10.1080/00949655.2023.2217463?casa_token=-Bl8otfKRMUAAAAA%3AvnyhGaBQku8ComC-8InY2ig3uWKd0XAaJvW0-3A1lz2531_rBRh8W3TjUim2hGfY0NCaYeTLKVlH)
    """

    popSize = len(population)
    if not population.sorted:
        population.sort()

    if args["popID"] != SelectorNewTournament.cachePopID:

        start = popSize
        prob_counts = [0] * popSize
        current_score = population.bestRaw().score
        for index in range(popSize):
            if population[index].score != current_score:
                start = start - 1
            prob_counts[index] = start

        prob_weights = []
        for i in prob_counts:
            prob_weights.append(2 * ((3 * i) - 1) / popSize * ((3 * popSize) + 1))
        SelectorNewTournament.cachePopID = args["popID"]
        SelectorNewTournament.probabilityWeights = prob_weights

    else:
        prob_weights = SelectorNewTournament.probabilityWeights

    selected = random.choices(list(range(popSize)), weights=prob_weights)[0]

    return population[selected]


SelectorNewTournament.probabilityWeights = None
SelectorNewTournament.cachePopID = None


def SelectorExplorationExploitationBalance(population: GPopulation, **args):
    """
        The Exploration Exploitation Balance Selector

        See more information in the [EEBS Selection Operator](https://link.springer.com/article/10.1007/s12065-025-01028-8)
    """

    global exploration_weight, exploitation_weight

    if not population.sorted:
        population.sort()

    num_individuals = len(population)
    exploration_count = int(num_individuals * exploration_weight)

    exploration_candidates = population[:exploration_count]
    exploitation_candidates = population[exploration_count:]

    exploration_ratio = exploration_weight / (exploration_weight + exploitation_weight)
    exploitation_ratio = exploitation_weight / (exploration_weight + exploitation_weight)

    if exploitation_ratio < exploration_ratio:
        exploration_weight = max(0.1, exploration_weight * 0.9)
        exploitation_weight = min(1.0, exploitation_weight * 1.1)
        selected_individual = random.choice(exploration_candidates)
    elif exploitation_ratio > exploration_ratio:
        exploration_weight = min(1.0, exploration_weight * 1.1)
        exploitation_weight = max(0.1, exploitation_weight * 0.9)
        selected_individual = random.choice(exploitation_candidates)
    else:
        selected_individual = random.choice(population)
    return selected_individual
