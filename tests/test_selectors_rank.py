from types import SimpleNamespace

import collections
import random

import pytest

from pyevolve import Consts, GSimpleGA
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections import SelectionRank, Selectors
from pyevolve.selections.SelectionRank import SelectorLinearRanking, _linear_ranking_weights
from pyevolve.selections.Selectors import GRankBestSelector


class Individual:
    def __init__(self, fitness, score):
        self.fitness = fitness
        self.score = score


class FakePopulation:
    def __init__(self, individuals, sortType):
        self.internalPop = individuals
        self._list = individuals
        self.sortType = sortType

    def __len__(self):
        return len(self._list)

    def __getitem__(self, i):
        return self._list[i]

    def bestFitness(self):
        best = max(ind.fitness for ind in self._list)
        return SimpleNamespace(fitness=best)

    def bestRaw(self):
        best = max(ind.score for ind in self._list)
        return SimpleNamespace(score=best)


def test_grankbestselector_scaled():
    from pyevolve import Consts

    # reset cache to avoid cross-test interference
    GRankBestSelector.cacheKey = None
    GRankBestSelector.cacheIndices = None

    inds = [Individual(10, 1), Individual(20, 2), Individual(20, 3)]
    pop = FakePopulation(inds, Consts.sortType["scaled"])

    selected = GRankBestSelector(pop, popID="p1")
    assert selected.fitness == 20


def test_grankbestselector_raw():
    from pyevolve import Consts

    # reset cache to avoid cross-test interference
    GRankBestSelector.cacheKey = None
    GRankBestSelector.cacheIndices = None

    inds = [Individual(5, 8), Individual(4, 9), Individual(3, 9)]
    pop = FakePopulation(inds, Consts.sortType["raw"])

    selected = GRankBestSelector(pop, popID="raw1")
    assert selected.score == 9


def test_grankselector_is_removed():
    # renamed to GRankBestSelector in 0.8, without a deprecated alias
    assert not hasattr(Selectors, "GRankSelector")


def test_default_selector_is_linear_ranking():
    assert Consts.CDefGASelector is SelectorLinearRanking


def test_linear_ranking_weights_follow_the_formula():
    # Eiben and Smith p. 82 with s = 1.5 and mu = 10: the best s / mu, the worst (2 - s) / mu, linear in between
    weights = _linear_ranking_weights([Individual(0, score) for score in range(10, 0, -1)], 1.5)
    assert abs(weights[0] - 0.15) < 1e-12
    assert abs(weights[-1] - 0.05) < 1e-12
    assert abs(sum(weights) - 1.0) < 1e-12
    steps = {round(a - b, 12) for a, b in zip(weights, weights[1:])}
    assert len(steps) == 1


def test_linear_ranking_ties_share_their_average_rank():
    weights = _linear_ranking_weights([Individual(0, score) for score in (9, 9, 7, 5, 5, 5)], 1.5)
    assert weights[0] == weights[1] > weights[2] > weights[3] == weights[4] == weights[5]
    assert abs(sum(weights) - 1.0) < 1e-12
    assert _linear_ranking_weights([Individual(0, 1)], 1.5) == [1.0]


def _ga(minimax, sort_type, size=10):
    genome = G1DList(1)
    genome.evaluator.set(lambda chromosome: float(chromosome[0] + 1))
    ga = GSimpleGA.GSimpleGA(genome)
    ga.setPopulationSize(size)
    ga.setMinimax(Consts.minimaxType[minimax])
    ga.setSortType(Consts.sortType[sort_type])
    ga.initialize()
    population = ga.getPopulation()
    for value, individual in enumerate(population):
        individual.genomeList = [value]
    population.evaluate()
    population.sort()
    return population


def test_linear_ranking_prefers_the_best_when_maximizing_and_minimizing():
    random.seed(0)
    for minimax, best, worst in (("maximize", 10.0, 1.0), ("minimize", 1.0, 10.0)):
        for sort_type in ("scaled", "raw"):
            population = _ga(minimax, sort_type)
            counts = collections.Counter(SelectorLinearRanking(population, popID=minimax + sort_type).score
                                         for _ in range(20000))
            # expected 3000 picks of the best and 1000 of the worst
            assert 2700 < counts[best] < 3300, (minimax, sort_type, counts)
            assert 800 < counts[worst] < 1200, (minimax, sort_type, counts)


def test_linear_ranking_cache_is_per_population():
    # two GAs at the same generation must not share the cached weights (different sizes used to raise)
    small, large = _ga("maximize", "raw", size=4), _ga("maximize", "raw", size=12)
    for _ in range(50):
        assert SelectorLinearRanking(small, popID=0) in small.internalPop
        assert SelectorLinearRanking(large, popID=0) in large.internalPop


def test_linear_ranking_pressure_is_a_population_parameter():
    population = _ga("maximize", "raw")
    for pressure in (2.0, 1.0, 1.2):
        # same population and generation, new pressure: the cached weights are computed again
        population.setParams(linearRankingPressure=pressure)
        SelectorLinearRanking(population, popID="pressure")
        assert SelectorLinearRanking.probabilityWeights == pytest.approx(
            _linear_ranking_weights(population, pressure)
        )
    assert SelectorLinearRanking.probabilityWeights[0] == pytest.approx(1.2 / 10)
    assert SelectorLinearRanking.probabilityWeights[-1] == pytest.approx(0.8 / 10)


def test_linear_ranking_default_pressure_is_1_5():
    population = _ga("maximize", "raw")
    SelectorLinearRanking(population, popID="default")
    assert SelectorLinearRanking.probabilityWeights == pytest.approx(_linear_ranking_weights(population, 1.5))


@pytest.mark.parametrize("pressure", [0.5, 0.99, 2.01, 3.0])
def test_linear_ranking_rejects_a_pressure_outside_1_2(pressure):
    population = _ga("maximize", "raw")
    population.setParams(linearRankingPressure=pressure)
    with pytest.raises(ValueError, match="linearRankingPressure"):
        SelectorLinearRanking(population, popID="bad")


RANK_SELECTORS = [
    SelectionRank.SelectorRankProportional,
    SelectionRank.SelectorExponentialRanking,
    SelectionRank.SelectorSplitRanking,
    SelectionRank.SelectorNewTournament,
]


def _weights(selector, population, popID="weights"):
    selector(population, popID=popID)
    return selector.probabilityWeights


def test_rank_proportional_weights_fall_linearly_with_rank():
    weights = _weights(SelectionRank.SelectorRankProportional, _ga("maximize", "raw"))
    assert weights == pytest.approx([count / 55 for count in range(10, 0, -1)])


def test_exponential_ranking_weights_are_geometric():
    c, size = 0.99, 10
    weights = _weights(SelectionRank.SelectorExponentialRanking, _ga("maximize", "raw"))
    assert weights == pytest.approx([(c - 1) / (c ** size - 1) * c ** k for k in range(size)])
    assert sum(weights) == pytest.approx(1.0)


def test_exponential_ranking_base_is_a_population_parameter():
    c, size = 0.75, 10
    population = _ga("maximize", "raw")
    population.setParams(exponentialRankingBase=c)
    weights = _weights(SelectionRank.SelectorExponentialRanking, population)
    assert weights == pytest.approx([(c - 1) / (c ** size - 1) * c ** k for k in range(size)])
    # same population and generation, new base: the cached weights are computed again
    population.setParams(exponentialRankingBase=0.5)
    weights = _weights(SelectionRank.SelectorExponentialRanking, population)
    assert weights == pytest.approx([(0.5 - 1) / (0.5 ** size - 1) * 0.5 ** k for k in range(size)])


@pytest.mark.parametrize("base", [0.0, 1.0, 1.5, -0.2])
def test_exponential_ranking_rejects_a_base_outside_0_1(base):
    population = _ga("maximize", "raw")
    population.setParams(exponentialRankingBase=base)
    with pytest.raises(ValueError, match="exponentialRankingBase"):
        SelectionRank.SelectorExponentialRanking(population, popID="bad")


def test_new_tournament_weights_are_proportional_to_3_rank_minus_1():
    weights = _weights(SelectionRank.SelectorNewTournament, _ga("maximize", "raw"))
    assert [weight / weights[-1] for weight in weights] == pytest.approx([(3 * i - 1) / 2 for i in range(10, 0, -1)])


def test_new_tournament_weights_sum_to_one():
    assert sum(_weights(SelectionRank.SelectorNewTournament, _ga("maximize", "raw"))) == pytest.approx(1.0)


def test_split_ranking_gives_lamda2_to_the_better_half_and_lamda1_to_the_worse_half():
    weights = _weights(SelectionRank.SelectorSplitRanking, _ga("maximize", "raw"))
    assert sum(weights[:5]) == pytest.approx(0.7)
    assert sum(weights[5:]) == pytest.approx(0.3)
    # linear in the count within each half: 0.7 * 8 * i / (10 * 32) for i = 10..6, 0.3 * 8 * i / (10 * 12) for 5..1
    better = [0.7 * 8 * i / 320 for i in range(10, 5, -1)]
    worse = [0.3 * 8 * i / 120 for i in range(5, 0, -1)]
    assert weights == pytest.approx(better + worse)


@pytest.mark.parametrize("selector", RANK_SELECTORS, ids=lambda selector: selector.__name__)
@pytest.mark.parametrize("minimax", ["maximize", "minimize"])
def test_rank_selectors_weigh_the_best_most(selector, minimax):
    population = _ga(minimax, "raw")
    weights = _weights(selector, population, popID=minimax)
    assert population[0].score == (10.0 if minimax == "maximize" else 1.0)
    assert all(weight > 0 for weight in weights)
    assert all(better >= worse for better, worse in zip(weights, weights[1:])), weights
    assert weights[0] > weights[-1]


@pytest.mark.parametrize("selector", RANK_SELECTORS, ids=lambda selector: selector.__name__)
def test_rank_selectors_give_tied_best_individuals_the_same_weight(selector):
    population = _ga("maximize", "raw")
    population[1].score = population[0].score
    weights = _weights(selector, population, popID="ties")
    assert weights[0] == weights[1] > weights[2]


@pytest.mark.parametrize("selector", RANK_SELECTORS + [SelectorLinearRanking], ids=lambda selector: selector.__name__)
def test_rank_selectors_sort_an_unsorted_population(selector):
    population = _ga("maximize", "raw")
    population.internalPop.reverse()
    population.sorted = False
    selector(population, popID="unsorted")
    assert population.sorted
    assert population[0].score == 10.0


@pytest.mark.parametrize("selector", RANK_SELECTORS, ids=lambda selector: selector.__name__)
def test_rank_selectors_pick_by_their_weights(selector):
    random.seed(1)
    population = _ga("maximize", "raw")
    weights = _weights(selector, population, popID="picks")
    counts = collections.Counter(selector(population, popID="picks").score for _ in range(20000))
    for individual, weight in zip(population, weights):
        expected = 20000 * weight / sum(weights)
        assert abs(counts[individual.score] - expected) < 5 * expected ** 0.5 + 5, (individual.score, counts)


@pytest.mark.parametrize("selector", RANK_SELECTORS, ids=lambda selector: selector.__name__)
def test_rank_selectors_cache_is_per_population(selector):
    # two GAs at the same generation must not share the cached weights (different sizes used to raise)
    small, large = _ga("maximize", "raw", size=4), _ga("maximize", "raw", size=12)
    for _ in range(50):
        assert selector(small, popID=0) in small.internalPop
        assert selector(large, popID=0) in large.internalPop


@pytest.mark.parametrize("selector", RANK_SELECTORS, ids=lambda selector: selector.__name__)
def test_rank_selectors_work_without_popID(selector):
    population = _ga("maximize", "raw")
    assert selector(population) in population.internalPop


EEBS = SelectionRank.SelectorExplorationExploitationBalance


def _eebs_weights(population):
    return population.getParam("eebs_state")["weights"]


def test_eebs_first_pick_is_from_the_exploration_list_the_worst_80_percent():
    for _ in range(20):
        population = _ga("maximize", "raw")
        assert EEBS(population) in population.internalPop[2:]
        assert _eebs_weights(population) == pytest.approx((0.22, 0.72))


def test_eebs_follows_algorithm_1_of_its_article(monkeypatch):
    population = _ga("maximize", "raw")
    lists = []
    monkeypatch.setattr(SelectionRank.random, "choice", lambda part: lists.append(list(part)) or part[0])
    exploitation, exploration = 0.2, 0.8
    for _ in range(300):
        EEBS(population)
        cut = round(10 * exploitation)
        if exploitation < exploration:
            assert lists[-1] == population[cut:]
            exploitation, exploration = min(1.0, exploitation * 1.1), max(0.1, exploration * 0.9)
        else:
            assert lists[-1] == population[:cut]
            exploitation, exploration = max(0.1, exploitation * 0.9), min(1.0, exploration * 1.1)
        assert _eebs_weights(population) == pytest.approx((exploitation, exploration))
    assert exploitation < 0.13 and exploration < 0.13


def test_eebs_equal_weights_choose_from_the_whole_population():
    random.seed(1)
    population = _ga("maximize", "raw")
    population.setParams(eebs_state={"weights": (0.5, 0.5), "generation": None})
    assert {EEBS(population).score for _ in range(300)} == {float(score) for score in range(1, 11)}
    assert _eebs_weights(population) == (0.5, 0.5)


def test_eebs_weights_belong_to_one_ga_and_a_new_run_starts_again():
    first, second = _ga("maximize", "raw"), _ga("maximize", "raw")
    for generation in range(5):
        EEBS(first, popID=generation)
    EEBS(second, popID=0)
    assert _eebs_weights(second) == pytest.approx((0.22, 0.72))
    EEBS(first, popID=0)
    assert _eebs_weights(first) == pytest.approx((0.22, 0.72))


def test_eebs_weights_go_on_in_the_next_generation():
    genome = G1DList(5)
    genome.evaluator.set(lambda chromosome: sum(chromosome))
    ga = GSimpleGA.GSimpleGA(genome, seed=1)
    ga.setPopulationSize(10)
    ga.setGenerations(50)
    ga.selector.set(EEBS)
    ga.evolve()
    assert max(_eebs_weights(ga.getPopulation())) < 0.13


@pytest.mark.parametrize("size", [2, 3])
def test_eebs_works_with_tiny_populations(size):
    population = _ga("maximize", "raw", size=size)
    for _ in range(50):
        assert EEBS(population) in population.internalPop


def test_the_old_name_of_the_rank_proportional_selector_says_the_new_one():
    with pytest.raises(ImportError, match="SelectorRankProportional"):
        SelectionRank.SelectorFitnessProportional
