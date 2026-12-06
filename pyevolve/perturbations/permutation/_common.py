"""Helpers shared by the permutation crossovers; none of them draws random numbers."""

from math import fsum


def checkTspListIntegrity(gMom, gDad, sister, brother):
    listSize = len(set(gMom.getInternalList()))

    assert len(set(gDad.getInternalList())) == listSize, "Dad contains duplicate cities"
    assert sum(gDad.getInternalList()) == sum(gMom.getInternalList())

    mom_set = set(gMom.getInternalList())

    # Ensure parents themselves are permutations of the same cities
    assert set(gDad.getInternalList()) == mom_set, "Dad contains different cities than Mom"

    for offspring in (sister, brother):
        if offspring is None:
            continue
        # Ensure offspring contain the exact same set of unique cities
        assert len(set(offspring.getInternalList())) == listSize, "Offspring contains duplicate cities"
        assert sum(offspring.getInternalList()) == sum(gMom.getInternalList())
        assert set(offspring.getInternalList()) == mom_set, "Offspring has different cities than its parents"


def _empty_child(parent):
    """Clone ``parent`` with reset stats and an all-``None`` genome list, ready to be filled in."""
    child = parent.clone()
    child.resetStats()
    child.genomeList = [None] * len(parent.genomeList)
    return child


def _positions(values):
    """Return ``{value: position}`` of a permutation."""
    return {value: position for position, value in enumerate(values)}


def _tour_length(tour, distance_matrix_list):
    """Length of the closed tour, correctly rounded (``fsum``), so a tour and its reverse tie on every Python version.

    ``sum`` of floats rounds differently before Python 3.12, which broke CSRX's tie between a tour and its reverse.
    """
    return fsum(distance_matrix_list[tour[i - 1]][tour[i]] for i in range(len(tour)))


def _circular_links(values):
    """Return ``(previous, next)`` dicts of a circular list of distinct values."""
    previous = {value: values[position - 1] for position, value in enumerate(values)}
    following = {value: values[(position + 1) % len(values)] for position, value in enumerate(values)}
    return previous, following
