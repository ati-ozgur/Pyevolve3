import collections
import random

import pytest

from pyevolve import Consts, GSimpleGA
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections import Selectors

DRAWS = 20000


def _population(scores, minimax="maximize", sort_type="raw"):
    """An evaluated and sorted population whose raw scores are ``scores`` (linear scaling for "scaled")."""
    genome = G1DList(1)
    genome.evaluator.set(lambda chromosome: float(chromosome[0]))
    ga = GSimpleGA.GSimpleGA(genome)
    ga.setPopulationSize(len(scores))
    ga.setMinimax(Consts.minimaxType[minimax])
    ga.setSortType(Consts.sortType[sort_type])
    ga.initialize()
    population = ga.getPopulation()
    for score, individual in zip(scores, population):
        individual.genomeList = [score]
    population.evaluate()
    population.sort()
    return population


def _picks(selector, population, draws=DRAWS, **args):
    random.seed(3)
    args.setdefault("popID", "picks")
    return collections.Counter(selector(population, **args).score for _ in range(draws))


def _assert_frequencies(counts, probabilities, draws=DRAWS):
    for score, probability in probabilities.items():
        expected = draws * probability
        assert abs(counts[score] - expected) < 5 * expected ** 0.5 + 5, (score, counts, probabilities)


# GUniformSelector


def test_uniform_selector():
    _assert_frequencies(_picks(Selectors.GUniformSelector, _population([1, 2, 3, 4])),
                        {score: 0.25 for score in (1, 2, 3, 4)})


# GRankBestSelector


@pytest.mark.parametrize("sort_type", ["raw", "scaled"])
@pytest.mark.parametrize("minimax", ["maximize", "minimize"])
def test_rank_best_selector_picks_only_the_best(minimax, sort_type):
    population = _population([3, 1, 4, 1, 4], minimax=minimax, sort_type=sort_type)
    best = 4.0 if minimax == "maximize" else 1.0
    picks = _picks(Selectors.GRankBestSelector, population, draws=200, popID=minimax + sort_type)
    assert set(picks) == {best}


def test_rank_best_selector_cache_is_per_population():
    # two GAs at the same generation must not share the cached best indices
    small, large = _population([1, 2]), _population([5, 6, 7, 8, 9])
    for _ in range(20):
        assert Selectors.GRankBestSelector(small, popID=0).score == 2.0
        assert Selectors.GRankBestSelector(large, popID=0).score == 9.0
    assert Selectors.GRankBestSelector(large).score == 9.0  # popID is optional


# GRouletteWheel: probability proportional to the score (maximize) or to max + min - score (minimize)


def test_roulette_wheel_maximize():
    _assert_frequencies(_picks(Selectors.GRouletteWheel, _population([1, 2, 3, 4])),
                        {score: score / 10 for score in (1, 2, 3, 4)})


def test_roulette_wheel_minimize():
    _assert_frequencies(_picks(Selectors.GRouletteWheel, _population([1, 2, 3, 4], minimax="minimize")),
                        {score: (5 - score) / 10 for score in (1, 2, 3, 4)})


def test_roulette_wheel_scaled_uses_the_fitness():
    population = _population([1, 2, 3, 4], sort_type="scaled")
    fitnesses = {individual.score: individual.fitness for individual in population}
    total = sum(fitnesses.values())
    _assert_frequencies(_picks(Selectors.GRouletteWheel, population),
                        {score: fitness / total for score, fitness in fitnesses.items()})


@pytest.mark.parametrize("sort_type", ["raw", "scaled"])
def test_roulette_wheel_of_equal_scores_is_uniform(sort_type):
    _assert_frequencies(_picks(Selectors.GRouletteWheel, _population([2, 2, 2, 2], sort_type=sort_type)),
                        {2.0: 1.0})
    wheel = Selectors.GRouletteWheel_PrepareWheel(_population([2, 2, 2, 2], sort_type=sort_type))
    assert wheel == pytest.approx([0.25, 0.5, 0.75, 1.0])


@pytest.mark.parametrize("scores", [[1, 2, 3, 4], [4, 4, 1, 2], [0, 1, 2], [-1, -2, -3], [0, -1, -2], [-2, -1, 1, 2]])
@pytest.mark.parametrize("minimax", ["maximize", "minimize"])
def test_roulette_wheel_is_cumulative(scores, minimax):
    wheel = Selectors.GRouletteWheel_PrepareWheel(_population(scores, minimax=minimax))
    assert wheel[-1] == pytest.approx(1.0)
    assert all(a <= b for a, b in zip(wheel, wheel[1:]))


def test_roulette_wheel_cache_is_per_population():
    # two GAs at the same generation must not share the wheel (a smaller wheel used to pick a wrong individual)
    small, large = _population([1, 2]), _population([5, 6, 7, 8, 9])
    random.seed(4)
    for _ in range(200):
        assert Selectors.GRouletteWheel(small, popID=0).score in (1.0, 2.0)
        assert Selectors.GRouletteWheel(large, popID=0).score in (5.0, 6.0, 7.0, 8.0, 9.0)
    assert Selectors.GRouletteWheel(large).score in (5.0, 6.0, 7.0, 8.0, 9.0)  # popID is optional


# Before 0.8 the wheel favoured the worst when every score was negative,
# and with scores of both signs it always picked the second best.


def test_roulette_wheel_negative_scores_maximize():
    # weights value - (max + min) = value + 5
    _assert_frequencies(_picks(Selectors.GRouletteWheel, _population([-1, -2, -3, -4])),
                        {-1.0: 0.4, -2.0: 0.3, -3.0: 0.2, -4.0: 0.1})


def test_roulette_wheel_negative_scores_minimize():
    # weights -value
    _assert_frequencies(_picks(Selectors.GRouletteWheel, _population([-1, -2, -3, -4], minimax="minimize")),
                        {-4.0: 0.4, -3.0: 0.3, -2.0: 0.2, -1.0: 0.1})


def test_roulette_wheel_scores_of_both_signs_maximize():
    # weights value - min = value + 2: 4, 3, 1, 0
    _assert_frequencies(_picks(Selectors.GRouletteWheel, _population([-2, -1, 1, 2])),
                        {2.0: 4 / 8, 1.0: 3 / 8, -1.0: 1 / 8, -2.0: 0.0})


def test_roulette_wheel_scores_of_both_signs_minimize():
    # weights max - value = 2 - value: 4, 3, 1, 0
    _assert_frequencies(_picks(Selectors.GRouletteWheel, _population([-2, -1, 1, 2], minimax="minimize")),
                        {-2.0: 4 / 8, -1.0: 3 / 8, 1.0: 1 / 8, 2.0: 0.0})


def test_tournament_with_negative_scores_prefers_the_best():
    population = _population([-1, -2, -3, -4])
    picks = _picks(Selectors.SelectorRouletteTournament, population)
    assert picks[-1.0] > picks[-2.0] > picks[-3.0] > picks[-4.0]


# SelectorRouletteTournament (pool drawn with the roulette wheel) and SelectorTournament (drawn uniformly)


TOURNAMENTS = [Selectors.SelectorRouletteTournament, Selectors.SelectorTournament]


@pytest.mark.parametrize("selector", TOURNAMENTS, ids=lambda selector: selector.__name__)
@pytest.mark.parametrize("sort_type", ["raw", "scaled"])
@pytest.mark.parametrize("minimax", ["maximize", "minimize"])
def test_tournament_with_a_large_pool_picks_the_best(selector, minimax, sort_type):
    population = _population([1, 2, 3, 4, 5], minimax=minimax, sort_type=sort_type)
    population.setParams(tournamentPool=60)
    best = 5.0 if minimax == "maximize" else 1.0
    assert set(_picks(selector, population, draws=50, popID=minimax + sort_type)) == {best}


def test_tournament_with_a_pool_of_one_is_uniform():
    population = _population([1, 2, 3, 4])
    population.setParams(tournamentPool=1)
    _assert_frequencies(_picks(Selectors.SelectorTournament, population),
                        {score: 0.25 for score in (1, 2, 3, 4)})


@pytest.mark.parametrize("minimax", ["maximize", "minimize"])
def test_tournament_of_two(minimax):
    # the default pool of 2: the k-th best of 4 wins with probability ((4 - k + 1) ** 2 - (4 - k) ** 2) / 16
    population = _population([1, 2, 3, 4], minimax=minimax)
    ranked = [4.0, 3.0, 2.0, 1.0] if minimax == "maximize" else [1.0, 2.0, 3.0, 4.0]
    _assert_frequencies(_picks(Selectors.SelectorTournament, population),
                        dict(zip(ranked, [7 / 16, 5 / 16, 3 / 16, 1 / 16])))


def test_tournament_of_two_with_the_roulette_wheel():
    # pool members drawn with probability score / 10; the better of two wins
    population = _population([1, 2, 3, 4])
    below = {1: 0.0, 2: 0.1, 3: 0.3, 4: 0.6}
    _assert_frequencies(_picks(Selectors.SelectorRouletteTournament, population),
                        {score: (below[score] + score / 10) ** 2 - below[score] ** 2 for score in (1, 2, 3, 4)})


def test_old_names_say_the_new_name():
    for old, new in (("GTournamentSelector", "SelectorRouletteTournament"),
                     ("GTournamentSelectorAlternative", "SelectorTournament")):
        with pytest.raises(ImportError, match=f"{old} was renamed in version 0.10 to {new}"):
            getattr(Selectors, old)
        with pytest.raises(ImportError, match=new):
            exec(f"from pyevolve.selections.Selectors import {old}")
    assert not hasattr(Selectors, "NoSuchSelector")
