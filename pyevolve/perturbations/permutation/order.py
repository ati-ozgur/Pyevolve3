"""Order and position based permutation crossovers: OX, OX2, OX6, POS, MPX, HX, TPX and cut and crossfill.

Each child keeps part of one parent in place and takes the other cities in the order the other parent visits them.
"""

from random import randint as rand_randint

from ... import Util
from ._common import _empty_child, _positions, checkTspListIntegrity


def G1DListCrossoverOX(genome, **args):
    """
        The OX Crossover for G1DList  (order crossover)
    """
    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]
    listSize = len(gMom)

    c1, c2 = [rand_randint(1, listSize - 1), rand_randint(1, listSize - 1)]

    while c1 == c2:
        c2 = rand_randint(1, listSize - 1)

    if c1 > c2:
        h = c1
        c1 = c2
        c2 = h

    if args["count"] >= 1:
        sister = gMom.clone()
        sister.resetStats()
        dad_middle = set(gDad[c1:c2])  # a set: a list slice here makes the crossover O(n^2)
        P1 = [c for c in gMom[c2:] + gMom[:c2] if c not in dad_middle]
        sister.genomeList = P1[listSize - c2:] + gDad[c1:c2] + P1[:listSize - c2]

    if args["count"] == 2:
        brother = gDad.clone()
        brother.resetStats()
        mom_middle = set(gMom[c1:c2])
        P2 = [c for c in gDad[c2:] + gDad[:c2] if c not in mom_middle]
        brother.genomeList = P2[listSize - c2:] + gMom[c1:c2] + P2[:listSize - c2]

    checkTspListIntegrity(gMom, gDad, sister, brother)

    return (sister, brother)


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


def _random_positions(size):
    """The positions OX2 and POS keep: each of ``0 .. size - 1`` with probability 1/2 (Syswerda 1991), in order."""
    return [i for i in range(size) if rand_randint(0, 1)]


def _ox2_child(p1, p2, indexs):
    """Build one OX2 child: start from ``p2`` and reorder the cities ``p1`` has at ``indexs`` into ``p1``'s order."""
    child = _empty_child(p1)
    child.genomeList[:] = p2.genomeList
    second_positions = _positions(p2.genomeList)
    index = sorted(second_positions[p1.genomeList[k]] for k in indexs)
    for j, position in enumerate(index):
        child.genomeList[position] = p1.genomeList[indexs[j]]
    return child


def G1DListCrossoverOX2(genome, **args):
    """
        Order-based (OX2) Crossover for G1DList  (Order-based (OX2) Crossover)

        See more information in the [Order-based (OX2) Crossover Operator](https://www.researchgate.net/publication/335991207_Izmir_Iktisat_Dergisi_Gezgin_Satici_Probleminin_Genetik_Algoritmalar_Kullanarak_Cozumunde_Caprazlama_Operatorlerinin_Ornek_Olaylar_Bazli_Incelenmesi_Investigation_Of_Crossover_Operators_Using_Genetic_)
    """

    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]
    listSize = len(gMom)

    indexs = _random_positions(listSize)

    if args["count"] >= 1:
        sister = _ox2_child(gMom, gDad, indexs)

    if args["count"] == 2:
        brother = _ox2_child(gDad, gMom, indexs)

    checkTspListIntegrity(gMom, gDad, sister, brother)

    return (sister, brother)


def _pos_child(p1, p2, indexs):
    """Build one POS child: take ``p2``'s cities at ``indexs``, fill the other positions in ``p1``'s order."""
    child = _empty_child(p1)
    genes = child.genomeList
    for i in indexs:
        genes[i] = p2.genomeList[i]
    chosen = {p2.genomeList[i] for i in indexs}
    rest = iter([city for city in p1.genomeList if city not in chosen])
    for i, city in enumerate(genes):
        if city is None:
            genes[i] = next(rest)
    return child


def G1DListCrossoverPOS(genome, **args):
    """
        Position-Based crossover (POS) Crossover for G1DList  (Position-Based (POS) Crossover)

        See more information in the [Position-Based (POS) Crossover Operator](https://www.researchgate.net/publication/335991207_Izmir_Iktisat_Dergisi_Gezgin_Satici_Probleminin_Genetik_Algoritmalar_Kullanarak_Cozumunde_Caprazlama_Operatorlerinin_Ornek_Olaylar_Bazli_Incelenmesi_Investigation_Of_Crossover_Operators_Using_Genetic_)
    """

    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]
    listSize = len(gMom)

    indexs = _random_positions(listSize)

    if args["count"] >= 1:
        sister = _pos_child(gMom, gDad, indexs)

    if args["count"] == 2:
        brother = _pos_child(gDad, gMom, indexs)

    checkTspListIntegrity(gMom, gDad, sister, brother)

    return (sister, brother)


def _mpx_child(p1, p2, indexs):
    """Build one MPX child: put ``p1``'s cities at ``indexs`` first, then the rest in ``p2``'s order."""
    child = _empty_child(p1)
    genes = child.genomeList
    # Copy a slice from first parent:
    for i, k in enumerate(indexs):
        genes[i] = p1.genomeList[k]
    chosen = {p1.genomeList[k] for k in indexs}
    rest = iter([city for city in p2.genomeList if city not in chosen])
    for i, city in enumerate(genes):
        if city is None:
            genes[i] = next(rest)
    return child


def G1DListCrossoverMPX(genome, **args):
    """
    Maximal preservative crossover (MPX) of Mühlenbein, Gorges-Schleuter and Krämer (1988).

    A random segment of the donor, from 10 to n // 2 cities long (n // 2 on tours shorter than 20 cities), is put at the front of the child, and the other cities follow in the receiver's order.
    The sister has mom's segment and dad's order, the brother dad's segment, from the same positions, and mom's order.
    The length is drawn first, then the start of the segment, from 0 to n - length.

    Reference: H. Mühlenbein, M. Gorges-Schleuter and O. Krämer, Evolution algorithms in combinatorial optimization, Parallel Computing 7 (1988) 65-85.
    """  # noqa: E501

    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]
    listSize = len(gMom)

    if listSize < 2:
        indexs = range(listSize)
    else:
        longest = listSize // 2
        length = rand_randint(min(10, longest), longest)
        start = rand_randint(0, listSize - length)
        indexs = range(start, start + length)

    if args["count"] >= 1:
        sister = _mpx_child(gMom, gDad, indexs)

    if args["count"] == 2:
        brother = _mpx_child(gDad, gMom, indexs)

    checkTspListIntegrity(gMom, gDad, sister, brother)

    return (sister, brother)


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


def _cut_crossfill_list(first, second, cut, after_cut):
    """``first[:cut]``, then the other cities in ``second``'s order, from its start or, with ``after_cut``, from position ``cut`` on, wrapping around."""  # noqa: E501
    kept = set(first[:cut])
    order = second[cut:] + second[:cut] if after_cut else second
    return first[:cut] + [city for city in order if city not in kept]


def G1DListCrossoverCutCrossfill(genome, **args):
    """
    Cut and crossfill crossover for permutations: the start of one parent, the rest in the other's order.

    A cut point ``c`` is drawn from 1 to n - 1; the sister keeps mom's first ``c`` cities and takes the others in dad's order, the brother likewise with the parents swapped.
    By default the other parent is scanned from its start, as in Davis (1985); with the genome parameter ``cutcrossfill_after_cut=True`` it is scanned from position ``c`` on, wrapping around, as in the eight-queens example of Eiben and Smith (the order crossover OX with its first cut point at 0).

    References: L. Davis, Applying adaptive algorithms to epistatic domains, IJCAI 1985, 162-164; A. E. Eiben and J. E. Smith, Introduction to Evolutionary Computing, Springer.
    """  # noqa: E501
    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]
    listSize = len(gMom)

    if listSize == 1:
        Util.raiseException("The 1D List have one element, can't use the Single Point Crossover method !", TypeError)

    cut = rand_randint(1, listSize - 1)
    after_cut = bool(gMom.getParam("cutcrossfill_after_cut", False))

    if args["count"] >= 1:
        sister = gMom.clone()
        sister.resetStats()
        sister.genomeList = _cut_crossfill_list(gMom.genomeList, gDad.genomeList, cut, after_cut)

    if args["count"] == 2:
        brother = gDad.clone()
        brother.resetStats()
        brother.genomeList = _cut_crossfill_list(gDad.genomeList, gMom.genomeList, cut, after_cut)

    checkTspListIntegrity(gMom, gDad, sister, brother)

    return (sister, brother)
