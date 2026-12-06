"""Sub-tour based permutation crossovers: SRX, CSOX and CSRX.

SRX is the sub-tour recombination crossover of Kuroda, Yamamori, Munetomo, Yasunaga and Yoshihara (2010).
They need ``distance_matrix_list`` set on the genome.
"""

from random import randint as rand_randint
from typing import List, Sequence

from ._common import _tour_length
from .order import _ox_child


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


def G1DListCrossoverSRX(genome, **kwargs):
    """
    Sub-tour recombination crossover (SRX) of Kuroda, Yamamori, Munetomo, Yasunaga and Yoshihara (2010).

    Sub-tours are taken from the two parents in turn: each starts at a random city not yet copied and grows along its parent's tour in both directions, stopping at copied cities, to at most K + 1 cities, K = int(sqrt(n)) (the paper's Step 1 and figures).
    The sub-tours are then joined nearest ends first, so the genome needs ``distance_matrix_list`` (``genome.setParams``).
    The sister's first sub-tour comes from mom, the brother's from dad.

    Reference: M. Kuroda et al., Development of a novel crossover of hybrid genetic algorithms for large-scale traveling salesman problems, Artificial Life and Robotics 15 (2010) 547-550, <https://doi.org/10.1007/s10015-010-0866-8>.
    """  # noqa: E501
    g_mom, g_dad = kwargs["mom"], kwargs["dad"]
    distances = g_mom.internalParams.get("distance_matrix_list", None)
    if distances is None:
        raise ValueError("Distance matrix list is required for Sub-tour Recombination Crossover SRX")
    longest = int(len(g_mom) ** 0.5) + 1
    sister, brother = None, None

    def child(first, second):
        genome = first.clone()
        genome.resetStats()
        if len(first):
            sub_tours = srx_sub_tours(first.genomeList, second.genomeList, longest)
            genome.genomeList = connect_sub_tours(sub_tours, distances)
        return genome

    if kwargs["count"] >= 1:
        sister = child(g_mom, g_dad)

    if kwargs["count"] == 2:
        brother = child(g_dad, g_mom)

    return sister, brother


def _csox_children(mom_list, dad_list, r1, r2):
    """The six CSOX children of the cut points ``0 < r1 < r2 < n``, in the order O1 to O6 of Toathom and Champrasert.

    The cuts split the tour into the sub-tours ``[r1, r2)``, ``[0, r1)`` and ``[r2, n)``; each gives two OX children, mom's sub-tour filled in dad's order and dad's sub-tour filled in mom's order.
    """  # noqa: E501
    children = []
    for pos1, pos2 in ((r1, r2 - 1), (0, r1 - 1), (r2, len(mom_list) - 1)):
        children.append(_ox_child(mom_list, dad_list, pos1, pos2))
        children.append(_ox_child(dad_list, mom_list, pos1, pos2))
    return children


def G1DListCrossoverCSOX(genome, **kwargs):
    """The complete sub-tour order crossover (CSOX) for G1DList.

    Two different cut points ``r1 < r2`` are drawn from 1 to N - 2; they split the tour into three sub-tours, ``[0, r1)``, ``[r1, r2)`` and ``[r2, N)``.
    Each sub-tour gives two OX children (mom's sub-tour filled in dad's order and the other way round), six children in all.
    The paper adds all six to the population; here the shortest is the sister and the second shortest the brother, so the genome needs ``distance_matrix_list`` (``genome.setParams``).
    Tours of fewer than four cities cannot be cut this way; their children are copies of the parents.
    Toathom, T. and Champrasert, P. (2022), The complete subtour order crossover in genetic algorithms for traveling salesman problem solving, ITC-CSCC 2022, pp. 904-907.
    """  # noqa: E501
    g_mom, g_dad = kwargs["mom"], kwargs["dad"]
    g_mom_len = len(g_mom)

    distance_matrix_list = g_mom.internalParams.get("distance_matrix_list", None)
    if distance_matrix_list is None:
        raise ValueError("Distance matrix list is required for Complete Subtour Order Crossover CSOX")

    mom_list, dad_list = g_mom.genomeList, g_dad.genomeList
    if g_mom_len < 4:  # no two different cut points in 1 .. N - 2: the children are copies of the parents
        children = [mom_list[:], dad_list[:]]
    else:
        r1 = rand_randint(1, g_mom_len - 2)
        r2 = rand_randint(1, g_mom_len - 2)
        while r2 == r1:
            r2 = rand_randint(1, g_mom_len - 2)
        if r1 > r2:
            r1, r2 = r2, r1
        children = _csox_children(mom_list, dad_list, r1, r2)
        # stable sort: among equally short children the earlier one wins
        children.sort(key=lambda child: _tour_length(child, distance_matrix_list))

    sister, brother = None, None
    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        sister.genomeList = children[0]

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        brother.genomeList = children[1]

    return sister, brother


def _csx_child(prefix_parent, other, cut):
    """CSX child: the first ``cut`` cities of ``prefix_parent``, then ``other`` in its cyclic order, from the city after the last one copied."""  # noqa: E501
    prefix = prefix_parent[:cut]
    copied = set(prefix)
    start = other.index(prefix[-1]) + 1
    return prefix + [city for city in other[start:] + other[:start] if city not in copied]


def _csrx_child(prefix_parent, other, cut, distance_matrix_list):
    """CSRX child: the shorter of the CSX children with ``other`` and with ``other`` reversed (``other`` on a tie)."""
    forward = _csx_child(prefix_parent, other, cut)
    backward = _csx_child(prefix_parent, other[::-1], cut)
    if _tour_length(backward, distance_matrix_list) < _tour_length(forward, distance_matrix_list):
        return backward
    return forward


def G1DListCrossoverCSRX(genome, **kwargs):
    """
    Circular shift reversal crossover (CSRX) of Uray, Wintersteller and Huber (2023).

    A one-point crossover that ignores where a tour starts and in which direction it runs.
    A cut ``c`` is drawn from 1 to n - 1; the sister is mom's first ``c`` cities, followed by the other cities in dad's cyclic order from the city after mom's last copied city, either along dad's tour or against it, whichever gives the shorter tour (``distance_matrix_list`` on the genome).
    The brother is made the same way with the parents swapped and the same cut.
    If dad is mom shifted or reversed, one candidate of the sister is mom herself, so she is never longer than mom (and is mom when mom is optimal).

    Reference: M. Uray, S. Wintersteller and S. Huber, CSRX: A novel crossover operator for a genetic algorithm applied to the traveling salesperson problem, Data Science - Analytics and Applications (iDSC 2023), Springer (2023) 21-27, <https://doi.org/10.1007/978-3-031-42171-6_3>.
    """  # noqa: E501
    g_mom, g_dad = kwargs["mom"], kwargs["dad"]
    distance_matrix_list = g_mom.internalParams.get("distance_matrix_list", None)
    if distance_matrix_list is None:
        raise ValueError("Distance matrix list is required for Circular Shift Reversal Crossover CSRX")
    size = len(g_mom)
    cut = rand_randint(1, size - 1) if size >= 2 else 0
    sister, brother = None, None

    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        if cut:
            sister.genomeList = _csrx_child(g_mom.genomeList, g_dad.genomeList, cut, distance_matrix_list)

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        if cut:
            brother.genomeList = _csrx_child(g_dad.genomeList, g_mom.genomeList, cut, distance_matrix_list)

    return sister, brother
