from types import SimpleNamespace

import collections
import random

from pyevolve import Consts, GSimpleGA
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections import Selectors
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
    GRankBestSelector.cachePopID = None
    GRankBestSelector.cacheIndices = None

    inds = [Individual(10, 1), Individual(20, 2), Individual(20, 3)]
    pop = FakePopulation(inds, Consts.sortType["scaled"])

    selected = GRankBestSelector(pop, popID="p1")
    assert selected.fitness == 20


def test_grankbestselector_raw():
    from pyevolve import Consts

    # reset cache to avoid cross-test interference
    GRankBestSelector.cachePopID = None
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
