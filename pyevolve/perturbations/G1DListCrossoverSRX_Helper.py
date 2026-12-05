"""Sub-tour recombination crossover (SRX) of Kuroda, Yamamori, Munetomo, Yasunaga and Yoshihara (2010)."""

from random import randint as rand_randint
from typing import List, Sequence


def _grow_sub_tour(tour: Sequence, position: dict, copied: set, start, longest: int) -> list:
    """The sub-tour of ``tour`` grown from ``start`` in both directions, alternately, until it has ``longest`` cities.

    A direction stops at a city that is already copied; the sub-tour keeps the direction of ``tour``.
    """
    size = len(tour)
    sub_tour = [start]
    copied.add(start)
    head = tail = position[start]
    forward = backward = True
    while len(sub_tour) < longest and (forward or backward):
        if forward:
            city = tour[(tail + 1) % size]
            if city in copied:
                forward = False
            else:
                tail += 1
                sub_tour.append(city)
                copied.add(city)
        if backward and len(sub_tour) < longest:
            city = tour[(head - 1) % size]
            if city in copied:
                backward = False
            else:
                head -= 1
                sub_tour.insert(0, city)
                copied.add(city)
    return sub_tour


def srx_sub_tours(first: Sequence, second: Sequence, longest: int) -> List[list]:
    """Steps 1-3 of SRX: sub-tours taken from ``first`` and ``second`` in turn until every city is copied.

    Each sub-tour starts at a city drawn at random from those not yet copied and grows along its parent's tour in both directions (forward first) to at most ``longest`` cities, stopping at copied cities.
    """  # noqa: E501
    remaining = list(first)
    index = {city: i for i, city in enumerate(remaining)}
    positions = ({city: i for i, city in enumerate(first)}, {city: i for i, city in enumerate(second)})
    copied = set()
    sub_tours = []
    parent = 0
    while remaining:
        start = remaining[rand_randint(0, len(remaining) - 1)]
        sub_tour = _grow_sub_tour((first, second)[parent], positions[parent], copied, start, longest)
        sub_tours.append(sub_tour)
        for city in sub_tour:
            # swap-remove the city from the cities not yet copied
            i, last = index.pop(city), remaining.pop()
            if last != city:
                remaining[i] = last
                index[last] = i
        parent = 1 - parent
    return sub_tours


def connect_sub_tours(sub_tours: List[list], distances) -> list:
    """Step 4 of SRX: join the sub-tours into one tour, nearest neighbour first.

    Starting with the first sub-tour, the tail of the joined tour goes to the nearest end of another sub-tour (``distances[tail][end]``), which is appended so that it starts with that end; ties go to the end listed first.
    Only rows of ``distances`` are read, so asymmetric distances are fine.
    """  # noqa: E501
    def tips(sub_tour):
        return (sub_tour[0],) if len(sub_tour) == 1 else (sub_tour[0], sub_tour[-1])

    owner = {}
    ends = []
    for i, sub_tour in enumerate(sub_tours[1:], 1):
        for end in tips(sub_tour):
            owner[end] = i
            ends.append(end)
    slot = {end: i for i, end in enumerate(ends)}
    joined = list(sub_tours[0])
    while ends:
        end = min(ends, key=distances[joined[-1]].__getitem__)
        sub_tour = sub_tours[owner[end]]
        joined += sub_tour if end == sub_tour[0] else sub_tour[::-1]
        for taken in tips(sub_tour):
            # swap-remove the sub-tour's ends
            i, last = slot.pop(taken), ends.pop()
            if last != taken:
                ends[i] = last
                slot[last] = i
    return joined
