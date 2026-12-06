from math import fsum
from random import randint as rand_randint, random as rand_random

from pyevolve.perturbations.CrossoverG1DListTspPermutations import _pmx_child
from pyevolve.perturbations.G1DListCrossoverSRX_Helper import connect_sub_tours, srx_sub_tours

"""
g_mom.genomeList -> 1D List
g_mom.genomeList = [27, 30, 36, 50, 39, 6, 24, 9, 13, 43, 10, 20, 29, 22, 40, 7, 33, 1, 34, 28, 31, 26, 16, 25, 12, 8,
                    45, 4, 2, 49, 0, 44, 17, 41, 32, 21, 48, 19, 37, 35, 42, 47, 15, 46, 3, 23, 11, 38, 14, 5, 18]

sister or brother are clones of the parents.
The difference is hidden in their genomeList.

sister = g_mom.clone()
sister.genomeList = [22, 40, 7, 31, 26, 16, 45, 2, 49, 44, 47, 15, 3, 23, 19, 48, 14, 8, 5, 1, 27, 29, 11, 4, 21, 9,
                     18, 24, 34, 25, 42, 39, 38, 37, 33, 10, 30, 17, 46, 6, 28, 36, 43, 12, 41, 32, 35, 13, 0, 50, 20]
"""


def G1DListCrossoverOX6(genome, **kwargs):
    """The OX6 crossover for G1DList, the non-wrapping order crossover (NWOX).

    Two different cut points are drawn from 0 to N, not 0 and N together, and sorted, ``c1 < c2``.
    The sister keeps mom's segment ``c1 .. c2 - 1`` in place and gets dad's other cities, in dad's order, in the free positions from left to right; the brother likewise with the parents swapped.
    Rani, K. and Kumar, V. (2014), Solving travelling salesman problem using genetic algorithm based on heuristic crossover and mutation operator, IMPACT: IJRET 2(2), 27-34; Cicirello, V. A. (2006), Non-wrapping order crossover.
    """  # noqa: E501

    sister = None
    brother = None
    g_mom = kwargs["mom"]
    g_dad = kwargs["dad"]
    list_size = len(g_mom)

    if list_size < 2:  # no segment that is neither empty nor the whole tour: the children are copies
        c1 = c2 = 0
    else:
        c1, c2 = rand_randint(0, list_size), rand_randint(0, list_size)
        while c1 == c2 or {c1, c2} == {0, list_size}:
            c2 = rand_randint(0, list_size)
        if c1 > c2:
            c1, c2 = c2, c1

    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        mom_segment = g_mom.genomeList[c1:c2]
        in_segment = set(mom_segment)  # a set: a list slice here makes the crossover O(n^2)
        p1 = [c for c in g_dad.genomeList if c not in in_segment]
        sister.genomeList = p1[:c1] + mom_segment + p1[c1:]

        assert list_size == len(sister)

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        dad_segment = g_dad.genomeList[c1:c2]
        in_segment = set(dad_segment)
        p2 = [c for c in g_mom.genomeList if c not in in_segment]
        brother.genomeList = p2[:c1] + dad_segment + p2[c1:]
        assert list_size == len(brother)

    return sister, brother


def G1DListCrossoverHX(genome, **kwargs):
    """The half crossover (HX) for G1DList.

    The sister keeps the first half of mom (``N // 2`` cities) and gets dad's other cities in dad's order; the brother likewise with the parents swapped.
    It is cut and crossfill with the cut point in the middle, and draws no random numbers.
    Osaba, E., Carballedo, R., Diaz, F. and Perallos, A. (2013), Analysis of the suitability of using blind crossover operators in genetic algorithms for solving routing problems, SACI 2013, pp. 17-22.
    """  # noqa: E501

    sister = None
    brother = None
    g_mom = kwargs["mom"]
    g_dad = kwargs["dad"]
    list_size = len(g_mom)
    half_size = list_size // 2

    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        mom_half = g_mom.genomeList[:half_size]
        in_half = set(mom_half)  # a set: a list slice here makes the crossover O(n^2)
        sister.genomeList = mom_half + [c for c in g_dad.genomeList if c not in in_half]

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        dad_half = g_dad.genomeList[:half_size]
        in_half = set(dad_half)
        brother.genomeList = dad_half + [c for c in g_mom.genomeList if c not in in_half]
        assert list_size == len(brother)

    assert list_size == len(sister)

    return sister, brother


def _tpx_child(outer, order, c1, c2):
    """Keep ``outer`` outside ``[c1, c2)`` and put the cities of that segment in the order they have in ``order``."""
    segment = set(outer[c1:c2])
    return outer[:c1] + [city for city in order if city in segment] + outer[c2:]


def G1DListCrossoverTPX(genome, **kwargs):
    """The two-point crossover for permutations (TPX) for G1DList.

    Two different cut points are drawn from 0 to N, not 0 and N together, and sorted, ``c1 < c2``.
    The sister keeps mom's cities outside ``c1 .. c2 - 1`` in place and puts the cities of that segment in the order they have in dad; the brother likewise with the parents swapped.
    This is the two-point crossover (version I) of Murata, T., Ishibuchi, H. and Tanaka, H. (1996), Genetic algorithms for flowshop scheduling problems, Computers & Industrial Engineering 30(4), 1061-1071.
    """  # noqa: E501

    sister = None
    brother = None
    g_mom = kwargs["mom"]
    g_dad = kwargs["dad"]
    list_size = len(g_mom)

    if list_size < 2:  # no segment that is neither empty nor the whole tour: the children are copies
        c1 = c2 = 0
    else:
        c1, c2 = rand_randint(0, list_size), rand_randint(0, list_size)
        while c1 == c2 or {c1, c2} == {0, list_size}:
            c2 = rand_randint(0, list_size)
        if c1 > c2:
            c1, c2 = c2, c1

    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        sister.genomeList = _tpx_child(g_mom.genomeList, g_dad.genomeList, c1, c2)

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        brother.genomeList = _tpx_child(g_dad.genomeList, g_mom.genomeList, c1, c2)

    return sister, brother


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


def _ox_child(segment_parent, order_parent, pos1, pos2):
    """OX child: ``segment_parent[pos1:pos2 + 1]`` stays in place, the other cities follow ``order_parent``.

    The other cities are taken from ``order_parent`` starting after the segment (wrapping around) and placed from ``pos2 + 1`` on, wrapping around to the start of the tour.
    """  # noqa: E501
    size = len(segment_parent)
    segment = segment_parent[pos1:pos2 + 1]
    in_segment = set(segment)
    rotated = order_parent[pos2 + 1:] + order_parent[:pos2 + 1]
    fill = [city for city in rotated if city not in in_segment]
    right = size - 1 - pos2
    return fill[right:] + segment + fill[:right]


def _tour_length(tour, distance_matrix_list):
    """Length of the closed tour, correctly rounded (``fsum``), so a tour and its reverse tie on every Python version.

    ``sum`` of floats rounds differently before Python 3.12, which broke CSRX's tie between a tour and its reverse.
    """
    return fsum(distance_matrix_list[tour[i - 1]][tour[i]] for i in range(len(tour)))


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


def G1DListCrossoverPropMC(genome, **kwargs):
    """
    Proposed mixed crossover (Prop MC) of Kumar, Gopal and Kumar (2013): one PMX child and one OX child.

    Two cut points ``c1 < c2`` are drawn from 1 to n - 1, as PMX and OX draw them, and both children keep dad's segment ``c1..c2-1`` in place.
    The sister is the PMX child: mom's cities outside the segment, repaired by PMX's mapping.
    The brother is the OX child: the other cities in mom's order, from after the segment.

    Reference: R. Kumar, G. Gopal and R. Kumar, Novel crossover operator for genetic algorithm for permutation problems, International Journal of Soft Computing and Engineering (IJSCE) 3(2) (2013) 252-258.
    """  # noqa: E501
    g_mom, g_dad = kwargs["mom"], kwargs["dad"]
    size = len(g_mom)
    sister, brother = None, None

    c1, c2 = rand_randint(1, size - 1), rand_randint(1, size - 1)
    while c1 == c2:
        c2 = rand_randint(1, size - 1)
    if c1 > c2:
        c1, c2 = c2, c1

    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        sister.genomeList = _pmx_child(g_dad, g_mom, c1, c2).genomeList

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        brother.genomeList = _ox_child(g_dad.genomeList, g_mom.genomeList, c1, c2 - 1)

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


def _icx_child(first, second):
    """ICX child: the cycles of CX, each listed in the order it is followed, from ``second``'s city at its first position.

    A cycle starts at the first position not yet used, with ``second``'s city there; the next city is ``second``'s at the position ``first`` has the current city, until ``first``'s city at the starting position is reached.
    Removing the cities of a cycle from both parents, as Hussain et al. describe it, removes the same positions from both, so the cycles can be followed in the full parents.
    """  # noqa: E501
    first_positions = {city: position for position, city in enumerate(first)}
    used = [False] * len(first)
    child = []
    for start in range(len(first)):
        if used[start]:
            continue
        city = second[start]
        while True:
            child.append(city)
            position = first_positions[city]
            used[position] = True
            if position == start:
                break
            city = second[position]
    return child


def G1DListCrossoverICX(genome, **kwargs):
    """
    Improved cycle crossover (ICX) of Hussain, Muhammad and Sajid (2018).

    The sister starts with dad's first city; each next city is dad's city at the position where mom has the current city, until mom's first city is reached, which closes a cycle (a cycle of CX).
    If cities are left, the same is done on the parents without the cities placed, from the first position left.
    The brother is made the same way with the parents swapped.
    ICX draws no random numbers: two parents always give the same children.

    Reference: A. Hussain, Y. S. Muhammad and M. N. Sajid, An improved genetic algorithm crossover operator for traveling salesman problem, Turkish Journal of Mathematics and Computer Science 9 (2018) 1-13.
    """  # noqa: E501
    g_mom, g_dad = kwargs["mom"], kwargs["dad"]
    sister, brother = None, None

    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        sister.genomeList = _icx_child(g_mom.genomeList, g_dad.genomeList)

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        brother.genomeList = _icx_child(g_dad.genomeList, g_mom.genomeList)

    return sister, brother


def _cx2_child(first, second, brother):
    """One CX2 child of ``first`` (mom) and ``second`` (dad): the sister's cities if not ``brother``, else the brother's.

    A stage starts at the first position left, with ``second``'s city ``x`` there; with ``s(c)`` the city of ``second`` at the position ``first`` has ``c``, the sister takes ``x, s3(x), s6(x), ...`` and the brother ``s2(x), s5(x), ...``, until the brother takes ``first``'s city at that position.
    The child's cities of the stage are then removed from both parents and the next stage starts (Step 6 of Hussain et al., read for each child with its own cities).
    A stage whose cities are a whole cycle removes the same positions from both parents, so it is followed in the parents as they are; only after a stage that takes part of a cycle (its length a multiple of 3) are the parents rebuilt.
    """  # noqa: E501
    child = []
    first, second = list(first), list(second)
    while first:
        positions = {city: position for position, city in enumerate(first)}
        used = [False] * len(first)
        rebuild = False
        for start in range(len(first)):
            if used[start]:
                continue
            stage, end = [], first[start]
            city = second[start]
            while True:
                two_moves = second[positions[second[positions[city]]]]
                stage.append(two_moves if brother else city)
                if two_moves == end:
                    break
                city = second[positions[two_moves]]
            child.extend(stage)
            taken = set(stage)
            if all(second[positions[c]] in taken for c in stage):  # a whole cycle: the same positions in both parents
                for c in stage:
                    used[positions[c]] = True
            else:
                rebuild = True
                break
        if not rebuild:
            break
        placed = set(child)
        first = [city for city in first if city not in placed]
        second = [city for city in second if city not in placed]
    return child


def G1DListCrossoverCX2(genome, **kwargs):
    """
    Modified cycle crossover (CX2) of Hussain, Muhammad, Nauman Sajid, Hussain, Mohamd Shoukry and Gani (2017).

    With ``s(c)`` dad's city at the position where mom has ``c``, the sister starts with dad's first city ``x`` and the brother with ``s(s(x))``; each next city of the sister is ``s`` of the brother's last city, each next city of the brother ``s(s(...))`` of the sister's last city, until the brother gets mom's first city.
    If cities are left, each child's cities are removed from both parents and the same is done on what is left (the paper removes "the same bits" from both parents; when a cycle's length is a multiple of 3 the two children hold different cities, so each child removes its own).
    CX2 draws no random numbers: two parents always give the same children.

    Reference: A. Hussain, Y. S. Muhammad, M. Nauman Sajid, I. Hussain, A. Mohamd Shoukry and S. Gani, Genetic algorithm for traveling salesman problem with modified cycle crossover operator, Computational Intelligence and Neuroscience 2017 (2017) 7430125, <https://doi.org/10.1155/2017/7430125>.
    """  # noqa: E501
    g_mom, g_dad = kwargs["mom"], kwargs["dad"]
    sister, brother = None, None

    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        sister.genomeList = _cx2_child(g_mom.genomeList, g_dad.genomeList, brother=False)

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        brother.genomeList = _cx2_child(g_mom.genomeList, g_dad.genomeList, brother=True)

    return sister, brother


UPMX_DEFAULT_U = 1 / 3  # Chips-n-Salsa's default: as many swaps as PMX on average


def _upmx_child(first, second, positions):
    """UPMX child: a copy of ``second`` in which a swap puts ``first``'s city at each of ``positions``.

    A swap never moves a city placed by an earlier one, so the order of the positions does not matter.
    """
    child = list(second)
    where = {city: position for position, city in enumerate(child)}
    for k in positions:
        g = where[first[k]]
        if g != k:
            child[k], child[g] = child[g], child[k]
            where[child[k]], where[child[g]] = k, g
    return child


def G1DListCrossoverUPMX(genome, **kwargs):
    """
    Uniform partially matched crossover (UPMX) of Cicirello and Smith (2000).

    Each position is chosen with probability ``u``, the genome parameter ``upmx_u`` (default 1/3, which makes as many swaps as PMX on average; the paper's hand-tuned value was 0.5).
    The sister is a copy of dad in which, for every chosen position, mom's city there is swapped into place; so she has mom's cities at the chosen positions and most others at dad's positions, as PMX does with a segment.
    The brother is made the same way with the parents swapped.

    Reference: V. A. Cicirello and S. F. Smith, Modeling GA performance for control parameter optimization, Proceedings of the Genetic and Evolutionary Computation Conference (GECCO-2000), 235-242, Morgan Kaufmann, 2000.
    """  # noqa: E501
    g_mom, g_dad = kwargs["mom"], kwargs["dad"]
    u = g_mom.getParam("upmx_u", UPMX_DEFAULT_U)
    if not 0 < u < 1:
        raise ValueError("upmx_u must be between 0 and 1 (exclusive), got %r" % (u,))
    positions = [k for k in range(len(g_mom)) if rand_random() < u]
    sister, brother = None, None

    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        sister.genomeList = _upmx_child(g_mom.genomeList, g_dad.genomeList, positions)

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        brother.genomeList = _upmx_child(g_dad.genomeList, g_mom.genomeList, positions)

    return sister, brother
