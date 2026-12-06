import pytest

from pyevolve.selections import SelectionRank, Selectors

# Selectors that cache their weights on the function, keyed by (popID, id(population), size).
# A population freed by one test can hand its id to the next test's population,
# so the cache is cleared before every test.
_CACHING_SELECTORS = [
    Selectors.GRankBestSelector,
    Selectors.GRouletteWheel,
    SelectionRank.SelectorFitnessProportional,
    SelectionRank.SelectorLinearRanking,
    SelectionRank.SelectorExponentialRanking,
    SelectionRank.SelectorSplitRanking,
    SelectionRank.SelectorNewTournament,
]


@pytest.fixture(autouse=True)
def _clear_selector_caches():
    for selector in _CACHING_SELECTORS:
        selector.cacheKey = None
    yield
