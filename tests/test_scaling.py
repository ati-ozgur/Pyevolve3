import math
import statistics

import pytest

from pyevolve import Consts, GSimpleGA, Scaling
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections import Selectors


def _population(scores, minimax="maximize", sort_type="raw", scaling=None):
    """An evaluated and sorted population whose raw scores are ``scores``."""
    genome = G1DList(1)
    genome.evaluator.set(lambda chromosome: float(chromosome[0]))
    ga = GSimpleGA.GSimpleGA(genome)
    ga.setPopulationSize(len(scores))
    ga.setMinimax(Consts.minimaxType[minimax])
    ga.setSortType(Consts.sortType[sort_type])
    ga.initialize()
    population = ga.getPopulation()
    if scaling is not None:
        population.scaleMethod.set(scaling)
    for score, individual in zip(scores, population):
        individual.genomeList = [score]
    population.evaluate()
    population.sort()
    return population


def _fitness_by_score(population):
    return {individual.score: individual.fitness for individual in population}


# LinearScaling (the default scaling scheme): f' = a * f + b keeps the average, the best gets c times the average


def test_linear_scaling_keeps_the_average_and_gives_the_best_c_times_the_average():
    population = _population(range(1, 11))
    Scaling.LinearScaling(population)
    fitnesses = [individual.fitness for individual in population]
    assert statistics.mean(fitnesses) == pytest.approx(5.5)
    assert max(fitnesses) == pytest.approx(Consts.CDefScaleLinearMultiplier * 5.5)
    by_score = _fitness_by_score(population)
    assert [by_score[score] for score in range(1, 11)] == sorted(fitnesses)


def test_linear_scaling_of_equal_scores_is_the_identity():
    population = _population([3, 3, 3, 3])
    Scaling.LinearScaling(population)
    assert [individual.fitness for individual in population] == [3.0] * 4


def test_linear_scaling_without_room_maps_the_worst_to_zero_and_keeps_the_average():
    # the average is too close to the best to give the best c times the average without a negative worst
    population = _population([0] + [10] * 9)
    Scaling.LinearScaling(population)
    by_score = _fitness_by_score(population)
    assert by_score[0] == 0.0
    assert statistics.mean(individual.fitness for individual in population) == pytest.approx(9.0)


def test_linear_scaling_uses_goldbergs_threshold():
    # (1.2 * 8 - 10) / 0.2 = -2 < 0, so the normal scaling applies: the best gets 1.2 * 8, the worst 1.6
    # (before 0.8 the test was 1.2 * 8 - 10 / 1.2 - 1 = 0.27 > 0, so this population was not scaled at all)
    population = _population([0, 10, 10, 10, 10])
    Scaling.LinearScaling(population)
    by_score = _fitness_by_score(population)
    assert by_score[10] == pytest.approx(9.6)
    assert by_score[0] == pytest.approx(1.6)


def test_linear_scaling_rejects_negative_scores():
    with pytest.raises(ValueError):
        Scaling.LinearScaling(_population([-1, 2, 3]))


# SigmaTruncScaling: f' = f - avg + c * dev, negative values truncated to 0


def test_sigma_truncation_scaling():
    population = _population([0] + [100] * 9)
    Scaling.SigmaTruncScaling(population)
    average, deviation = population.stats["rawAve"], population.stats["rawDev"]
    by_score = _fitness_by_score(population)
    assert by_score[100] == pytest.approx(100 - average + Consts.CDefScaleSigmaTruncMultiplier * deviation)
    assert by_score[0] == 0.0  # 0 - 90 + 2 * 31.6 < 0


def test_sigma_truncation_scaling_allows_negative_scores():
    population = _population([-5, -1, 0, 4])
    Scaling.SigmaTruncScaling(population)
    fitnesses = _fitness_by_score(population)
    assert fitnesses[-5] < fitnesses[-1] < fitnesses[0] < fitnesses[4]


# PowerLawScaling: f' = f ** k


def test_power_law_scaling():
    population = _population([1, 2, 10])
    Scaling.PowerLawScaling(population)
    assert _fitness_by_score(population) == pytest.approx(
        {score: score ** Consts.CDefScalePowerLawFactor for score in (1, 2, 10)})


def test_power_law_scaling_rejects_negative_scores():
    with pytest.raises(ValueError):
        Scaling.PowerLawScaling(_population([-1, 2, 3]))


# BoltzmannScaling: f' = exp(f / T) / mean(exp(f / T)), the temperature T falls by boltz_factor down to boltz_min


def test_boltzmann_scaling_with_the_default_temperature():
    population = _population([1, 2, 3, 4])
    Scaling.BoltzmannScaling(population)
    temperature = Consts.CDefScaleBoltzStart - Consts.CDefScaleBoltzFactor
    mean = statistics.mean(math.exp(score / temperature) for score in (1, 2, 3, 4))
    assert _fitness_by_score(population) == pytest.approx(
        {score: math.exp(score / temperature) / mean for score in (1, 2, 3, 4)})
    assert statistics.mean(individual.fitness for individual in population) == pytest.approx(1.0)


def test_boltzmann_scaling_parameters():
    population = _population([1, 2, 3, 4])
    population.setParams(boltz_temperature=10.0, boltz_factor=1.0, boltz_min=2.0)
    Scaling.BoltzmannScaling(population)
    fitnesses = _fitness_by_score(population)
    assert fitnesses[4] / fitnesses[1] == pytest.approx(math.exp(3 / 9.0))

    population.setParams(boltz_temperature=2.5)
    Scaling.BoltzmannScaling(population)
    fitnesses = _fitness_by_score(population)
    assert fitnesses[4] / fitnesses[1] == pytest.approx(math.exp(3 / 2.0))  # 2.5 - 1 is below boltz_min


@pytest.mark.parametrize("offset", [0, 10 ** 5, -10 ** 5])
def test_boltzmann_scaling_of_large_scores(offset):
    # exp(score / T) overflowed for scores above about 700 * T, e.g. TSP tour lengths;
    # shifting every score by the same offset does not change the fitness
    scores = [offset + delta for delta in (0, 1, 2, 3)]
    population = _population(scores)
    Scaling.BoltzmannScaling(population)
    temperature = Consts.CDefScaleBoltzStart - Consts.CDefScaleBoltzFactor
    mean = statistics.mean(math.exp(delta / temperature) for delta in (0, 1, 2, 3))
    assert _fitness_by_score(population) == pytest.approx(
        {offset + delta: math.exp(delta / temperature) / mean for delta in (0, 1, 2, 3)})


def test_boltzmann_scaling_cools_down_every_call():
    # before 0.8 the lowered temperature was stored as boltzTemperature, so it never fell below 40 - 0.05
    population = _population([1, 2, 3, 4])
    for _ in range(3):
        Scaling.BoltzmannScaling(population)
    temperature = Consts.CDefScaleBoltzStart - 3 * Consts.CDefScaleBoltzFactor
    fitnesses = _fitness_by_score(population)
    assert fitnesses[4] / fitnesses[1] == pytest.approx(math.exp(3 / temperature))
    assert population.getParam("boltz_temperature") == pytest.approx(temperature)


def test_boltzmann_scaling_cools_down_over_the_generations_of_a_ga():
    genome = G1DList(5)
    genome.setParams(rangemin=0, rangemax=10)
    genome.evaluator.set(lambda chromosome: float(sum(chromosome)))
    ga = GSimpleGA.GSimpleGA(genome, seed=1)
    ga.setPopulationSize(20)
    ga.setGenerations(30)
    population = ga.getPopulation()
    population.scaleMethod.set(Scaling.BoltzmannScaling)
    population.setParams(boltz_temperature=3.0, boltz_factor=0.1, boltz_min=1.0)
    ga.evolve()
    assert ga.getPopulation().getParam("boltz_temperature") == pytest.approx(1.0)  # 30 generations * 0.1 >= 2


# ExponentialScaling and SaturatedScaling


def test_exponential_scaling():
    population = _population([-1, 0, 2])
    Scaling.ExponentialScaling(population)
    assert _fitness_by_score(population) == pytest.approx({-1: math.exp(-1), 0: 1.0, 2: math.exp(2)})


def test_saturated_scaling():
    # before 0.8 it was 1 - e^score, which falls as the score rises
    population = _population([-1, 0, 2, 50])
    Scaling.SaturatedScaling(population)
    fitnesses = _fitness_by_score(population)
    assert fitnesses == pytest.approx({-1: 1 - math.e, 0: 0.0, 2: 1 - math.exp(-2), 50: 1.0})
    assert fitnesses[-1] < fitnesses[0] < fitnesses[2] < fitnesses[50] <= 1.0


def test_saturated_scaling_scales_scores_below_minus_690_as_minus_690():
    # e^(-score) overflowed for scores below about -709.78
    population = _population([-1000, -800, -690, -100, 0])
    Scaling.SaturatedScaling(population)
    fitnesses = _fitness_by_score(population)
    assert Scaling.SATURATED_MIN_SCORE == -690.0
    assert fitnesses[-1000] == fitnesses[-800] == fitnesses[-690] == pytest.approx(1 - math.exp(690))
    assert fitnesses[-690] < fitnesses[-100] == pytest.approx(1 - math.exp(100))
    assert fitnesses[0] == 0.0


def test_saturated_scaling_of_very_low_scores_keeps_the_average_and_the_roulette_wheel_finite():
    # with the bound at -709 the fitness was about -8e307: a few of them summed to -inf, and the wheel was NaN
    population = _population([-1000] * 3 + list(range(1, 101)), sort_type="scaled", scaling=Scaling.SaturatedScaling)
    assert math.isfinite(population.stats["fitAve"])
    wheel = Selectors.GRouletteWheel_PrepareWheel(population)
    assert all(math.isfinite(cumulative) for cumulative in wheel)
    assert wheel[-1] == pytest.approx(1.0)


# RankScaling: the n-th best gets 1 / sqrt(n)


@pytest.mark.parametrize("sort_type", ["raw", "scaled"])
@pytest.mark.parametrize("minimax", ["maximize", "minimize"])
def test_rank_scaling(minimax, sort_type):
    # with the "scaled" sort type it used to recurse forever: it sorted the population, which scaled it again
    population = _population([4, 1, 3, 2], minimax=minimax, sort_type=sort_type, scaling=Scaling.RankScaling)
    Scaling.RankScaling(population)
    ranked = [4, 3, 2, 1] if minimax == "maximize" else [1, 2, 3, 4]
    by_score = _fitness_by_score(population)
    assert [by_score[score] for score in ranked] == pytest.approx([1 / math.sqrt(n) for n in range(1, 5)])


# Every scheme drives a GA with the "scaled" sort type


@pytest.mark.parametrize("scaling", [
    Scaling.LinearScaling, Scaling.SigmaTruncScaling, Scaling.PowerLawScaling, Scaling.BoltzmannScaling,
    Scaling.ExponentialScaling, Scaling.SaturatedScaling, Scaling.RankScaling,
], ids=lambda scaling: scaling.__name__)
def test_scaling_scheme_in_a_ga(scaling):
    genome = G1DList(5)
    genome.setParams(rangemin=0, rangemax=10)
    genome.evaluator.set(lambda chromosome: float(sum(chromosome)) / 10)
    ga = GSimpleGA.GSimpleGA(genome, seed=1)
    ga.setPopulationSize(20)
    ga.setGenerations(5)
    ga.getPopulation().scaleMethod.set(scaling)
    ga.evolve()
    assert 0 <= ga.bestIndividual().score <= 5
