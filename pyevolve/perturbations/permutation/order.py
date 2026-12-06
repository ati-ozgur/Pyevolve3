"""Order and position based permutation crossovers: OX, OX2, OX6, POS, MPX, HX, TPX, cut and crossfill, PPX, UPPX, PBX.

Each child keeps part of one parent in place and takes the other cities in the order the other parent visits them.
"""

from random import randint as rand_randint, random as rand_random, sample as rand_sample

from ... import Util
from ._common import _empty_child, _positions


def G1DListCrossoverOX(genome, **args):
    """
        The OX Crossover for G1DList  (order crossover)

        The sister keeps dad's cities between two cut points in place; the other cities follow mom's order and fill the positions after the segment, wrapping around to the start.
        Mom is read from the second cut point, wrapping around, as in Starkweather et al. (1991); with the genome parameter ``ox_read_from_start`` set, from her start, as in Cicirello (2023) and Chips-n-Salsa's ``OrderCrossover``.
        The brother is made the same way with the parents swapped.
    """  # noqa: E501
    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]
    listSize = len(gMom)
    from_start = gMom.getParam("ox_read_from_start", False)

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
        sister.genomeList = _ox_child(gDad.genomeList, gMom.genomeList, c1, c2 - 1, from_start)

    if args["count"] == 2:
        brother = gDad.clone()
        brother.resetStats()
        brother.genomeList = _ox_child(gMom.genomeList, gDad.genomeList, c1, c2 - 1, from_start)

    return (sister, brother)


def _ox_child(segment_parent, order_parent, pos1, pos2, from_start=False):
    """OX child: ``segment_parent[pos1:pos2 + 1]`` stays in place, the other cities follow ``order_parent``.

    The other cities are taken from ``order_parent`` starting after the segment (wrapping around), or from its start if ``from_start``, and placed from ``pos2 + 1`` on, wrapping around to the start of the tour.
    """  # noqa: E501
    size = len(segment_parent)
    segment = segment_parent[pos1:pos2 + 1]
    in_segment = set(segment)
    rotated = order_parent if from_start else order_parent[pos2 + 1:] + order_parent[:pos2 + 1]
    fill = [city for city in rotated if city not in in_segment]
    right = size - 1 - pos2
    return fill[right:] + segment + fill[:right]


RANDOM_POSITIONS_DEFAULT_U = 0.5  # Syswerda (1991): each position with probability 1/2


def _random_positions(genome, size, param):
    """The positions OX2 and POS choose: each of ``0 .. size - 1`` with probability ``u``, in order.

    ``u`` is the genome parameter ``param`` (``ox2_u`` or ``pos_u``), default 1/2 as in Syswerda (1991); Cicirello (2023) adds it.
    With ``u`` = 1/2 each position takes a coin, ``rand_randint(0, 1)``, so the children and draws stay those of the versions without ``u``; otherwise it takes ``rand_random() < u``.
    """  # noqa: E501
    u = genome.getParam(param, RANDOM_POSITIONS_DEFAULT_U)
    if not 0 < u < 1:
        raise ValueError("%s must be between 0 and 1 (exclusive), got %r" % (param, u))
    if u == RANDOM_POSITIONS_DEFAULT_U:
        return [i for i in range(size) if rand_randint(0, 1)]
    return [i for i in range(size) if rand_random() < u]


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

        Each position is chosen with probability ``u``, the genome parameter ``ox2_u`` (default 0.5).
        The sister is dad with the cities mom has at the chosen positions put into mom's order.

        See more information in the [Order-based (OX2) Crossover Operator](https://www.researchgate.net/publication/335991207_Izmir_Iktisat_Dergisi_Gezgin_Satici_Probleminin_Genetik_Algoritmalar_Kullanarak_Cozumunde_Caprazlama_Operatorlerinin_Ornek_Olaylar_Bazli_Incelenmesi_Investigation_Of_Crossover_Operators_Using_Genetic_)
    """

    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]
    listSize = len(gMom)

    indexs = _random_positions(gMom, listSize, "ox2_u")

    if args["count"] >= 1:
        sister = _ox2_child(gMom, gDad, indexs)

    if args["count"] == 2:
        brother = _ox2_child(gDad, gMom, indexs)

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

        Each position is chosen with probability ``u``, the genome parameter ``pos_u`` (default 0.5).
        The sister takes dad's cities at the chosen positions and fills the others in mom's order.

        See more information in the [Position-Based (POS) Crossover Operator](https://www.researchgate.net/publication/335991207_Izmir_Iktisat_Dergisi_Gezgin_Satici_Probleminin_Genetik_Algoritmalar_Kullanarak_Cozumunde_Caprazlama_Operatorlerinin_Ornek_Olaylar_Bazli_Incelenmesi_Investigation_Of_Crossover_Operators_Using_Genetic_)
    """

    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]
    listSize = len(gMom)

    indexs = _random_positions(gMom, listSize, "pos_u")

    if args["count"] >= 1:
        sister = _pos_child(gMom, gDad, indexs)

    if args["count"] == 2:
        brother = _pos_child(gDad, gMom, indexs)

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
    With the genome parameter ``mpx_sjx`` set (``genome.setParams(mpx_sjx=True)``), it is the Stefan Jakobs crossover (SJX) as Söke and Bingül (2004) describe it: the start ``p`` is drawn first, from 0 to n - 1, then the length ``q``, from 1 to n - p, so the segment can have any length.

    Reference: H. Mühlenbein, M. Gorges-Schleuter and O. Krämer, Evolution algorithms in combinatorial optimization, Parallel Computing 7 (1988) 65-85.
    SJX: A. Söke and Z. Bingül, Genetik algoritmaların farklı çaprazlama teknikleriyle iki boyutlu kesme problemlerine uygulanışı, Politeknik Dergisi 7(1) (2004) 1-10; S. Jakobs, On genetic algorithms for the packing of polygons, European Journal of Operational Research 88 (1996) 165-181.
    """  # noqa: E501

    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]
    listSize = len(gMom)

    if listSize < 2:
        indexs = range(listSize)
    elif gMom.getParam("mpx_sjx", False):
        start = rand_randint(0, listSize - 1)
        length = rand_randint(1, listSize - start)
        indexs = range(start, start + length)
    else:
        longest = listSize // 2
        length = rand_randint(min(10, longest), longest)
        start = rand_randint(0, listSize - length)
        indexs = range(start, start + length)

    if args["count"] >= 1:
        sister = _mpx_child(gMom, gDad, indexs)

    if args["count"] == 2:
        brother = _mpx_child(gDad, gMom, indexs)

    return (sister, brother)


def _nwox_child(segment_parent, order_parent, c1, c2):
    """NWOX child: ``segment_parent[c1:c2]`` stays in place, the other cities in ``order_parent``'s order, without wrapping around."""  # noqa: E501
    segment = segment_parent[c1:c2]
    in_segment = set(segment)  # a set: a list slice here makes the crossover O(n^2)
    fill = [city for city in order_parent if city not in in_segment]
    return fill[:c1] + segment + fill[c1:]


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
        sister.genomeList = _nwox_child(g_mom.genomeList, g_dad.genomeList, c1, c2)

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        brother.genomeList = _nwox_child(g_dad.genomeList, g_mom.genomeList, c1, c2)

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
        sister.genomeList = _nwox_child(g_mom.genomeList, g_dad.genomeList, 0, half_size)

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        brother.genomeList = _nwox_child(g_dad.genomeList, g_mom.genomeList, 0, half_size)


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

    return (sister, brother)


def _ppx_child(first, second, from_second):
    """PPX child: step ``k`` appends the first unplaced city of ``second`` if ``from_second[k]``, else of ``first``.

    Every pair of cities keeps the order one of the parents gives it; a pair in the same order in both keeps it.
    """
    placed, child = set(), []
    pointers = {False: iter(first), True: iter(second)}
    for take_second in from_second:
        parent = pointers[take_second]
        city = next(parent)
        while city in placed:
            city = next(parent)
        child.append(city)
        placed.add(city)
    return child


def G1DListCrossoverPPX(genome, **kwargs):
    """
    Precedence preservative crossover (PPX) of Bierwirth, Mattfeld and Kopfer (1996), the two-point version.

    Two positions ``i`` and ``j`` are drawn from 0 to n - 1 (they may be equal), and the steps from ``min(i, j)`` to ``max(i, j)`` take dad's next city, the other steps mom's: at each step the sister appends the first city of that parent she does not have yet.
    So she starts with mom's first ``min(i, j)`` cities, then takes ``|i - j| + 1`` cities in dad's order, then the rest in mom's order.
    The brother is made the same way with the parents swapped, with the same two positions; the paper makes one child, Cicirello (2023) both.
    The paper does not say how the two points are drawn: its example changes parent twice, while here, as in Chips-n-Salsa, the steps may also start or end with the other parent.

    Reference: C. Bierwirth, D. C. Mattfeld and H. Kopfer, On permutation representations for scheduling problems, Parallel Problem Solving from Nature (PPSN IV), Lecture Notes in Computer Science 1141, 310-318, Springer, 1996.
    """  # noqa: E501
    g_mom, g_dad = kwargs["mom"], kwargs["dad"]
    size = len(g_mom)
    i, j = rand_randint(0, size - 1), rand_randint(0, size - 1)
    low, high = min(i, j), max(i, j)
    from_second = [low <= k <= high for k in range(size)]
    sister, brother = None, None

    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        sister.genomeList = _ppx_child(g_mom.genomeList, g_dad.genomeList, from_second)

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        brother.genomeList = _ppx_child(g_dad.genomeList, g_mom.genomeList, from_second)

    return sister, brother


UPPX_DEFAULT_U = 0.5  # each parent equally likely; Bierwirth et al. (1996) give no probability


def G1DListCrossoverUPPX(genome, **kwargs):
    """
    Uniform precedence preservative crossover (UPPX), the uniform version of PPX of Bierwirth, Mattfeld and Kopfer (1996).

    One random number per step decides which parent gives the next city: with probability ``u``, the genome parameter ``uppx_u`` (default 0.5; the paper gives no probability), the child's own parent, otherwise the other one.
    At each step the sister appends the first city she does not have yet of mom (her own parent) or of dad; the brother, with the same draws, of dad (his own) or of mom.
    So every pair of cities in a child is in the order one of the parents gives it; the paper makes one child, Cicirello (2023) both and adds ``u``.

    Reference: C. Bierwirth, D. C. Mattfeld and H. Kopfer, On permutation representations for scheduling problems, Parallel Problem Solving from Nature (PPSN IV), Lecture Notes in Computer Science 1141, 310-318, Springer, 1996.
    """  # noqa: E501
    g_mom, g_dad = kwargs["mom"], kwargs["dad"]
    u = g_mom.getParam("uppx_u", UPPX_DEFAULT_U)
    if not 0 < u < 1:
        raise ValueError("uppx_u must be between 0 and 1 (exclusive), got %r" % (u,))
    from_other = [rand_random() >= u for _ in range(len(g_mom))]
    sister, brother = None, None

    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        sister.genomeList = _ppx_child(g_mom.genomeList, g_dad.genomeList, from_other)

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        brother.genomeList = _ppx_child(g_dad.genomeList, g_mom.genomeList, from_other)

    return sister, brother


def _pbx_child(order, target, alternate):
    """PBX child: each city of ``order`` goes to ``target[city]``, if taken later to ``alternate[city]``, else anywhere.

    Step 3 of Barecke and Detyniecki puts the cities of ``order`` at their targets and keeps those that collide.
    Step 4 tries the kept ones, in the same order, at their alternate positions.
    Step 5 puts the rest, still in that order, into the empty positions from left to right.
    """
    child = [None] * len(order)
    kept = []
    for city in order:
        if child[target[city]] is None:
            child[target[city]] = city
        else:
            kept.append(city)
    still_kept = []
    for city in kept:
        if child[alternate[city]] is None:
            child[alternate[city]] = city
        else:
            still_kept.append(city)
    empty = (position for position, city in enumerate(child) if city is None)
    for city, position in zip(still_kept, empty):
        child[position] = city
    return child


def G1DListCrossoverPBX(genome, **kwargs):
    """
    Position-based crossover (PBX) of Barecke and Detyniecki (2007), their "strict position based crossover".

    The cities are taken in a random order, and each is chosen with probability 1/2 to swap its positions.
    The sister puts a city at its position in mom, a chosen city at its position in dad; the brother the other way round.
    A city whose position is taken goes, after all cities are placed, to its position in the other parent if that is free; the cities left fill the empty positions from left to right, in the random order.
    So each child keeps the positions of about half its cities from each parent, and a city at the same position in both parents keeps it.

    Reference: T. Barecke and M. Detyniecki, Memetic algorithms for inexact graph matching, 2007 IEEE Congress on Evolutionary Computation (CEC 2007), 4238-4245, doi:10.1109/CEC.2007.4425024.
    """  # noqa: E501
    g_mom, g_dad = kwargs["mom"], kwargs["dad"]
    mom_at, dad_at = _positions(g_mom.genomeList), _positions(g_dad.genomeList)
    order = rand_sample(g_mom.genomeList, len(g_mom))
    swap = {city for city in order if rand_random() < 0.5}
    first = {city: dad_at[city] if city in swap else mom_at[city] for city in order}
    second = {city: mom_at[city] if city in swap else dad_at[city] for city in order}
    sister, brother = None, None

    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        sister.genomeList = _pbx_child(order, first, second)

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        brother.genomeList = _pbx_child(order, second, first)

    return sister, brother

