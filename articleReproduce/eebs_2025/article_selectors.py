"""The seven selectors as the text of the article describes them, for the engine of 2024.

Every function gets a population that is sorted best first.
K is the size of the population, and the rank i is K for the best individual and 1 for the worst one.
Every individual has its own rank, also when two of them have the same tour length, as the article says for SRS and LRS.
"""
import random

EXPONENTIAL_BASE = 0.99  # r of ERS
LINEAR_BEST = 1.1  # n+ of LRS: the expected number of copies of the best individual
SPLIT_WORSE, SPLIT_BETTER = 0.3, 0.7  # lambda- and lambda+ of SRS


def exponential_weights(size):
    """ERS, equation 5"""
    r = EXPONENTIAL_BASE
    return [(r - 1) / (r ** size - 1) * r ** (size - i) for i in range(size, 0, -1)]


def linear_weights(size):
    """LRS, equation 3: from n- / K for the worst to n+ / K for the best, with n- = 2 - n+"""
    worst = 2 - LINEAR_BEST
    return [(worst + (LINEAR_BEST - worst) * (i - 1) / (size - 1)) / size for i in range(size, 0, -1)]


def split_weights(size):
    """SRS, equation 6: the worse half shares lambda-, the better half lambda+"""
    return [SPLIT_WORSE * 8 * i / (size * (size + 2)) if i <= size / 2
            else SPLIT_BETTER * 8 * i / (size * (3 * size + 2)) for i in range(size, 0, -1)]


def new_tournament_weights(size):
    """NTS, equation 9"""
    return [2 * (3 * i - 1) / (size * (3 * size + 1)) for i in range(size, 0, -1)]


def fitness_weights(tour_lengths):
    """FPS, equation 1: fitness / sum of all fitness values.

    The article does not say how a tour length becomes a fitness; 1 / length is the usual choice for the TSP.
    """
    fitness = [1 / length for length in tour_lengths]
    total = sum(fitness)
    return [value / total for value in fitness]


def _sort(population):
    if not population.sorted:
        population.sort()


def _rank_selector(weights_of_size):
    cache = {}

    def select(population, **_):
        _sort(population)
        size = len(population)
        if size not in cache:
            cache[size] = weights_of_size(size)
        return population[random.choices(range(size), weights=cache[size])[0]]

    return select


def select_fitness_proportional(population, **args):
    """FPS: one wheel per generation"""
    _sort(population)
    key = (args["popID"], id(population))
    if key != select_fitness_proportional.key:
        select_fitness_proportional.key = key
        select_fitness_proportional.weights = fitness_weights([individual.score for individual in population])
    return population[random.choices(range(len(population)), weights=select_fitness_proportional.weights)[0]]


select_fitness_proportional.key = None
select_fitness_proportional.weights = None


def select_tournament(population, **_):
    """TS, equation 2 with t = 2: two random individuals, the better one wins"""
    _sort(population)
    size = len(population)
    return population[min(random.randrange(size), random.randrange(size))]  # sorted, so the smaller index is better


def make_eebs():
    """EEBS, Algorithm 1: new weights for every run, and the best individuals are the exploitation list"""
    weights = {"exploitation": 0.2, "exploration": 0.8}

    def select(population, **_):
        _sort(population)
        exploitation, exploration = weights["exploitation"], weights["exploration"]
        cut = round(len(population) * exploitation)
        if exploitation < exploration:
            weights.update(exploitation=min(1.0, exploitation * 1.1), exploration=max(0.1, exploration * 0.9))
            return random.choice(population[cut:])
        if exploitation > exploration:
            weights.update(exploitation=max(0.1, exploitation * 0.9), exploration=min(1.0, exploration * 1.1))
            return random.choice(population[:cut])
        return random.choice(population[:])

    return select


def article_selector(name):
    """A new selector function for one run"""
    makers = {
        "ERS": lambda: _rank_selector(exponential_weights),
        "LRS": lambda: _rank_selector(linear_weights),
        "FPS": lambda: select_fitness_proportional,
        "TS": lambda: select_tournament,
        "SRS": lambda: _rank_selector(split_weights),
        "NTS": lambda: _rank_selector(new_tournament_weights),
        "EEBS": make_eebs,
    }
    select_fitness_proportional.key = None
    return makers[name]()
