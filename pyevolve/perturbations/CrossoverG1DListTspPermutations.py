from random import randint as rand_randint, choice as rand_choice
from .. import Util

try:  # optional: the very greedy crossover (GX with gx_very_greedy) uses it to find the nearest city faster
    import numpy as _numpy
except ImportError:  # pragma: no cover - numpy is not a dependency of the core library
    _numpy = None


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


def _edge_table(mom, dad):
    """Return ``(table, common)``: every city's neighbours in either parent, and those in both, as sets."""
    table = {city: set() for city in mom}
    common = {city: set() for city in mom}
    size = len(mom)
    for parent in (mom, dad):
        for i, city in enumerate(parent):
            for neighbour in (parent[i - 1], parent[(i + 1) % size]):
                if neighbour in table[city]:
                    common[city].add(neighbour)
                table[city].add(neighbour)
    return table, common


def _edge_child(parent, table, common, plain=False):
    """Build one ERX child starting at ``parent``'s first city; ``table`` and ``common`` are consumed.

    With ``plain`` (Whitley et al. 1989), common edges get no priority.
    """
    child = _empty_child(parent)
    genes = child.genomeList
    unvisited = list(parent.genomeList)
    where = {city: i for i, city in enumerate(unvisited)}
    curr = parent.genomeList[0]
    for k in range(len(genes)):
        genes[k] = curr
        # Remove curr from the unvisited list (swap with the last) and from its neighbours' entries
        i, last = where.pop(curr), unvisited.pop()
        if last != curr:
            unvisited[i], where[last] = last, i
        for neighbour in table[curr]:
            table[neighbour].discard(curr)
            common[neighbour].discard(curr)
        if not unvisited:
            break
        candidates = table[curr] if plain else common[curr] or table[curr]
        if candidates:
            fewest = min(len(table[c]) for c in candidates)
            curr = rand_choice(sorted(c for c in candidates if len(table[c]) == fewest))
        else:
            # TODO erx_plain: check what Whitley et al. (1989) do when no neighbour is left;
            # we could not get the paper.
            # GENITOR (1990) prefers cities with no common edge, Chips-n-Salsa the fewest neighbours left.
            curr = rand_choice(unvisited)
    return child


def G1DListCrossoverEdge(genome, **args):
    """The Edge Recombination crossover ERX for G1DList (Whitley et al. 1989), widely used for the TSP.

    The edge table lists every city's neighbours in both parents.
    A child starts at the first city of a parent (the sister mom's, the brother dad's) and moves on to an unvisited neighbour of the current city: one it is next to in both parents if there is one (the enhanced version of Starkweather et al. 1991), else any, preferring the neighbour with the fewest unvisited neighbours left and breaking ties at random.
    If the current city has no unvisited neighbour left, the next city is a random unvisited one.

    With the genome parameter ``erx_plain`` it is the original edge recombination of Whitley et al. (1989): common edges get no priority, every unvisited neighbour is a candidate.

    See the [Edge Recombination Operator](http://en.wikipedia.org/wiki/Edge_recombination_operator) Wikipedia entry.
    """  # noqa: E501
    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]
    plain = bool(gMom.getParam("erx_plain", False))

    if args["count"] >= 1:
        sister = _edge_child(gMom, *_edge_table(gMom.genomeList, gDad.genomeList), plain)

    if args["count"] == 2:
        brother = _edge_child(gDad, *_edge_table(gMom.genomeList, gDad.genomeList), plain)

    checkTspListIntegrity(gMom, gDad, sister, brother)

    return (sister, brother)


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


def _positions(values):
    """Return ``{value: position}`` of a permutation."""
    return {value: position for position, value in enumerate(values)}


def _pmx_child(p1, p2, c1, c2):
    """Build one PMX child: keep ``p1[c1:c2]``, map ``p2``'s slice into place, fill the rest from ``p2``."""
    child = _empty_child(p1)
    genes, first, second = child.genomeList, p1.genomeList, p2.genomeList
    # Copy a slice from first parent:
    genes[c1:c2] = first[c1:c2]
    placed = set(first[c1:c2])
    second_positions = _positions(second)
    #    Map the same slice in parent b to child using indices from parent a:
    for ind, x in enumerate(second[c1:c2], start=c1):
        if x not in placed:
            while genes[ind] is not None:
                ind = second_positions[first[ind]]
            genes[ind] = x
            placed.add(x)
    # Copy over the rest from parent b
    for ind, x in enumerate(genes):
        if x is None:
            genes[ind] = second[ind]
    return child


def G1DListCrossoverPMX(genome, **args):
    """ The PMX Crossover for G1DList  (Partially Mapped Crossover) proposed by Goldberg, David E. and Lingle, Robert in Alleles Loci and the Traveling Salesman Problem in 1985

    With the genome parameter ``pmx_sorted_segment`` set (``genome.setParams(pmx_sorted_segment=True)``), it is IPMX, the increasing partially mapped crossover of Sharma, Chaudhary, Rathour and Mishra (2024): the same children with each child's segment sorted in increasing order of city.
    """  # noqa: E501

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
        sister = _pmx_child(gMom, gDad, c1, c2)

    if args["count"] == 2:
        brother = _pmx_child(gDad, gMom, c1, c2)

    if gMom.getParam("pmx_sorted_segment", False):
        for child in (sister, brother):
            if child is not None:
                child.genomeList[c1:c2] = sorted(child.genomeList[c1:c2])

    checkTspListIntegrity(gMom, gDad, sister, brother)

    return (sister, brother)


def _cycle_child(p1, p2):
    """Build one CX child: copy whole cycles alternately from ``p1`` and ``p2``, starting with ``p1``.

    The parents' lists are only read; the alternation swaps local references.
    """
    child = _empty_child(p1)
    genes = child.genomeList
    source, other = p1.genomeList, p2.genomeList
    source_positions, other_positions = _positions(source), _positions(other)
    free = 0
    while True:
        while free < len(genes) and genes[free] is not None:
            free += 1
        if free == len(genes):
            return child
        ind, cycle = free, set()
        while ind not in cycle:
            cycle.add(ind)
            genes[ind] = source[ind]
            ind = source_positions[other[ind]]
        source, other = other, source
        source_positions, other_positions = other_positions, source_positions


def _one_cycle_child(p1, p2, start):
    """Build one CX1 child: ``p1``'s cities on the cycle through position ``start``, ``p2``'s everywhere else."""
    child = _empty_child(p1)
    genes, first, second = child.genomeList, p1.genomeList, p2.genomeList
    first_positions = _positions(first)
    ind = start
    while genes[ind] is None:
        genes[ind] = first[ind]
        ind = first_positions[second[ind]]
    for ind, x in enumerate(genes):
        if x is None:
            genes[ind] = second[ind]
    return child


def G1DListCrossoverCycle(genome, **args):
    """The Cycle Crossover CX for G1DList: the cycles of the two parents, alternately from mom and dad.

    The sister gets the cycle through position 0 from mom, the next cycle (from the first free position) from dad, and so on; the brother is the same with the parents swapped.
    It draws no random numbers, as the Apache Commons Math ``CycleCrossover``.

    With the genome parameter ``cx_random_cycle`` set (``genome.setParams(cx_random_cycle=True)``), it is :func:`G1DListCrossoverCX1` instead: one cycle through a random position, as Oliver et al. (1987) describe it.
    """  # noqa: E501
    gMom = args["mom"]
    if gMom.getParam("cx_random_cycle", False):
        return G1DListCrossoverCX1(genome, **args)

    sister = None
    brother = None
    gDad = args["dad"]

    if args["count"] >= 1:
        sister = _cycle_child(gMom, gDad)

    if args["count"] == 2:
        brother = _cycle_child(gDad, gMom)

    checkTspListIntegrity(gMom, gDad, sister, brother)

    return (sister, brother)


def G1DListCrossoverCX1(genome, **args):
    """The one-cycle Cycle Crossover CX1 for G1DList: a single cycle through a random position.

    A position is drawn at random; the sister gets mom's cities on the cycle through it and dad's everywhere else, the brother dad's cities on that cycle and mom's everywhere else.
    This is the cycle crossover of Oliver et al. (1987) as Starkweather et al. (1991) and Cicirello (2023) describe it.
    If the drawn position holds the same city in both parents, the children are copies of dad and mom.
    """  # noqa: E501
    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]

    start = rand_randint(0, len(gMom) - 1)

    if args["count"] >= 1:
        sister = _one_cycle_child(gMom, gDad, start)

    if args["count"] == 2:
        brother = _one_cycle_child(gDad, gMom, start)

    checkTspListIntegrity(gMom, gDad, sister, brother)

    return (sister, brother)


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


def G1DListCrossoverEPMX(genome, **args):
    """The extended PMX crossover (EPMX) for G1DList.

    One cut point ``c`` is drawn from 1 to N - 1: the first ``c`` cities are the match region, the rest the crossover region.
    The cities of mom's match region that dad's lacks are paired, in mom's order, with the cities of dad's match region that mom's lacks, in dad's order; the sister is mom's match region followed by dad's crossover region with each paired city replaced by its partner, and the brother likewise with the parents swapped.
    With ``count`` 1 only the sister is built.
    Zhou, T. (2008), TSP problem solution based on improved genetic algorithm, Fourth International Conference on Natural Computation (ICNC 2008), pp. 686-690.
    """  # noqa: E501

    gMom = args["mom"]
    gDad = args["dad"]

    c1 = rand_randint(1, len(gMom.genomeList) - 1)
    sister, brother = None, None

    motherSublist, motherSublist2 = gMom.genomeList[:c1], gMom.genomeList[c1:]
    fatherSublist, fatherSublist2 = gDad.genomeList[:c1], gDad.genomeList[c1:]
    mother_cities, father_cities = set(motherSublist), set(fatherSublist)
    # the cities of one prefix that the other prefix lacks, paired in order
    nonrepatedofFather = [city for city in motherSublist if city not in father_cities]
    nonrepatedofMother = [city for city in fatherSublist if city not in mother_cities]

    if args["count"] >= 1:
        sister = gMom.clone()
        sister.resetStats()
        to_father = dict(zip(nonrepatedofFather, nonrepatedofMother))
        sister.genomeList = motherSublist + [to_father.get(city, city) for city in fatherSublist2]

    if args["count"] == 2:
        brother = gDad.clone()
        brother.resetStats()
        to_mother = dict(zip(nonrepatedofMother, nonrepatedofFather))
        brother.genomeList = fatherSublist + [to_mother.get(city, city) for city in motherSublist2]

    checkTspListIntegrity(gMom, gDad, sister, brother)

    return (sister, brother)


def _greedy_child(mom_list, dad_list, c1, distance_matrix_list):
    """Build one GX child starting at ``mom_list[c1]`` (both lists are walked forwards).

    From the current city, the city after it in mom and the one after it in dad are compared, and the one with the shorter edge is taken (dad's on a tie), or the other one if it is already in the child.
    If both are, the next city is a random unvisited one (Grefenstette et al. 1985).
    """  # noqa: E501
    listSize = len(mom_list)
    mom_next = {city: mom_list[(i + 1) % listSize] for i, city in enumerate(mom_list)}
    dad_next = {city: dad_list[(i + 1) % listSize] for i, city in enumerate(dad_list)}
    unvisited = list(mom_list)
    where = {city: i for i, city in enumerate(unvisited)}

    def visit(city):
        i, last = where.pop(city), unvisited.pop()
        if last != city:
            unvisited[i], where[last] = last, i

    curr = mom_list[c1]
    child = [curr]
    visit(curr)
    while unvisited:
        m, d = mom_next[curr], dad_next[curr]
        # the parent with the shorter edge is tried first, the other one second
        preferred = (m, d) if distance_matrix_list[curr][m] < distance_matrix_list[curr][d] else (d, m)
        curr = next((city for city in preferred if city in where), None)
        if curr is None:
            curr = unvisited[rand_randint(0, len(unvisited) - 1)]
        child.append(curr)
        visit(curr)
    return child


_vgx_matrix_cache = {}


def _vgx_numpy_matrix(distance_matrix_list):
    """The distance matrix as a numpy array, converted once per matrix object (the GA passes the same one each call)."""
    key = id(distance_matrix_list)
    cached = _vgx_matrix_cache.get(key)
    if cached is None or cached[0] is not distance_matrix_list:
        _vgx_matrix_cache.clear()
        cached = (distance_matrix_list, _numpy.asarray(distance_matrix_list, dtype=float))
        _vgx_matrix_cache[key] = cached
    return cached[1]


def _very_greedy_child(mom_list, dad_list, start, distance_matrix_list):
    """Build one VGX child (Julstrom 1995) starting at ``start``.

    From the current city, the child goes to the nearest unvisited of its neighbours in both parents (the city before and the one after it in mom and in dad); if all are visited, to the nearest unvisited city.
    Ties go to the lowest city number, so the numpy and the pure Python search give the same child.
    """  # noqa: E501
    size = len(mom_list)
    neighbours = {city: set() for city in mom_list}
    for parent in (mom_list, dad_list):
        for i, city in enumerate(parent):
            neighbours[city].update((parent[i - 1], parent[(i + 1) % size]))
    unvisited = set(mom_list)
    matrix = mask = None
    if _numpy is not None:
        matrix = _vgx_numpy_matrix(distance_matrix_list)
        mask = _numpy.zeros(len(matrix), dtype=bool)
        mask[list(mom_list)] = True
    curr = start
    child = [curr]
    unvisited.discard(curr)
    if mask is not None:
        mask[curr] = False
    while unvisited:
        row = distance_matrix_list[curr]
        candidates = [city for city in neighbours[curr] if city in unvisited]
        if candidates:
            curr = min(candidates, key=lambda city: (row[city], city))
        elif mask is not None:
            curr = int(_numpy.argmin(_numpy.where(mask, matrix[curr], _numpy.inf)))
        else:
            curr = min(unvisited, key=lambda city: (row[city], city))
        child.append(curr)
        unvisited.discard(curr)
        if mask is not None:
            mask[curr] = False
    return child


def _very_greedy_crossover(gMom, gDad, position, count, distance_matrix_list):
    """VGX children: the sister starts at mom's city at ``position``, the brother at dad's.

    Neighbours have no direction, so reading the parents backwards (as GX does for the brother) would change nothing.
    """
    sister = brother = None
    if count >= 1:
        sister = gMom.clone()
        sister.resetStats()
        sister.genomeList = _very_greedy_child(gMom.genomeList, gDad.genomeList, gMom.genomeList[position],
                                               distance_matrix_list)
    if count == 2:
        brother = gDad.clone()
        brother.resetStats()
        brother.genomeList = _very_greedy_child(gMom.genomeList, gDad.genomeList, gDad.genomeList[position],
                                                distance_matrix_list)
    checkTspListIntegrity(gMom, gDad, sister, brother)
    return (sister, brother)


def G1DListCrossoverGreedy(genome, **args):
    """
        The Greedy Crossover(GX) for G1DList  (Greedy Crossover)

        A child starts at a random city of mom and moves on to the nearer of the cities that follow the current one in
        mom and in dad, or the other one if the nearer is already in the child; if both are, to a random unvisited city.
        The brother is built the same way on both parents read backwards.

        See more information in the following papers:
        J. J. Grefenstette, R. Gopal, B. Rosmaita, D. Van Gucht, "Genetic algorithms for the traveling salesman
        problem", ICGA 1985, pages 160-168; see also

        - [Greedy crossover](https://polen.itu.edu.tr/bitstream/11527/413/1/13612.pdf)
        - [Developing Improved Greedy Crossover to Solve Symmetric Traveling Salesman Problem](https://arxiv.org/abs/1209.5339)
        - [Study of Some Recent Crossovers Effects on Speed and Accuracy of Genetic Algorithm, using Symmetric Travelling Salesman Problem](https://www.researchgate.net/publication/260973230_Study_of_Some_Recent_Crossovers_Effects_on_Speed_and_Accuracy_of_Genetic_Algorithm_Using_Symmetric_Travelling_Salesman_Problem)
    """  # noqa: E501

    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]

    distance_matrix_list = gMom.internalParams.get("distance_matrix_list", None)
    if distance_matrix_list is None:
        raise ValueError("Distance matrix list is required for  Greedy Crossover(GX) ")

    c1Inital = rand_randint(0, len(gMom.genomeList) - 1)

    if gMom.getParam("gx_very_greedy", False):
        return _very_greedy_crossover(gMom, gDad, c1Inital, args["count"], distance_matrix_list)

    if args["count"] >= 1:
        sister = gMom.clone()
        sister.resetStats()
        sister.genomeList = _greedy_child(gMom.genomeList, gDad.genomeList, c1Inital, distance_matrix_list)

    if args["count"] == 2:
        brother = gDad.clone()
        brother.resetStats()
        # Walk both tours backwards; reversed copies keep the parents untouched
        brother.genomeList = _greedy_child(gMom.genomeList[::-1], gDad.genomeList[::-1], c1Inital,
                                           distance_matrix_list)

    checkTspListIntegrity(gMom, gDad, sister, brother)

    return (sister, brother)


def _circular_links(values):
    """Return ``(previous, next)`` dicts of a circular list of distinct values."""
    previous = {value: values[position - 1] for position, value in enumerate(values)}
    following = {value: values[(position + 1) % len(values)] for position, value in enumerate(values)}
    return previous, following


def _igx_child(first, mom_list, dad_list, distance_matrix_list):
    """Build one IGX child: start at ``first`` and always go to the nearest neighbour (in either parent) still left.

    The neighbours are looked up in circular versions of both parents from which the visited cities are removed (dad's previous and next city first, then mom's).
    """  # noqa: E501
    dad_previous, dad_next = _circular_links(dad_list)
    mom_previous, mom_next = _circular_links(mom_list)

    def remove(previous, following, city):
        before, after = previous[city], following[city]
        following[before], previous[after] = after, before

    genome = [first]
    current = first
    for _ in range(len(mom_list) - 1):
        candidates = (dad_previous[current], dad_next[current], mom_previous[current], mom_next[current])
        distances = distance_matrix_list[current]
        vertice = candidates[0]
        for candidate in candidates[1:]:
            if distances[candidate] < distances[vertice]:
                vertice = candidate
        remove(dad_previous, dad_next, current)
        remove(mom_previous, mom_next, current)
        genome.append(vertice)
        current = vertice
    return genome


def G1DListCrossoverIGX(genome, **args):
    """The improved greedy crossover (IGX) for G1DList.

    From the current city the child goes to the nearest of its four neighbours in the parents (before and after it, in dad and in mom, ties in that order), with the visited cities removed from both parents' circular tours.
    The sister starts at a random city of mom, the brother at a random city of dad.
    Ismkhan, H. and Zamanifar, K. (2012), Developing improved greedy crossover to solve symmetric traveling salesman problem, arXiv:1209.5339.
    """  # noqa: E501

    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]

    distance_matrix_list = gMom.internalParams.get("distance_matrix_list", None)
    if distance_matrix_list is None:
        raise ValueError("Distance matrix list is required for Impoved Greedy Crossover (IGX) Crossover Operator")

    if args["count"] >= 1:
        sister = gMom.clone()
        sister.resetStats()
        sister.genomeList = []
        if len(gMom.genomeList) > 1:
            start = gMom.genomeList[rand_randint(0, len(gMom.genomeList) - 1)]
            sister.genomeList = _igx_child(start, gMom.genomeList, gDad.genomeList, distance_matrix_list)

    if args["count"] == 2:
        brother = gDad.clone()
        brother.resetStats()
        brother.genomeList = []
        if len(gMom.genomeList) > 1:
            start = gDad.genomeList[rand_randint(0, len(gDad.genomeList) - 1)]
            brother.genomeList = _igx_child(start, gMom.genomeList, gDad.genomeList, distance_matrix_list)

    checkTspListIntegrity(gMom, gDad, sister, brother)

    return (sister, brother)


def _first_free_position(skip, position):
    """Return the first position from ``position`` on whose city is not placed; ``skip`` points placed positions onward.

    ``skip[i]`` is ``i`` for a free position and a later position for a placed one; the end of the list (``len(skip) - 1``) is never placed, and the pointers are shortened on the way (path halving).
    """  # noqa: E501
    while skip[position] != position:
        skip[position] = skip[skip[position]]
        position = skip[position]
    return position


def _next_legitimate_city(parent, positions, skip, city, fallback):
    """Return the first city after ``city`` in ``parent`` not yet placed, else ``fallback()``."""
    position = _first_free_position(skip, positions[city] + 1)
    return parent[position] if position < len(parent) else fallback()


def _scx_child(start, mom_list, dad_list, distance_matrix_list, lowest_city=False):
    """Build one SCX child from ``start``: take the cheaper of the next legitimate cities in mom and dad.

    A parent with no unplaced city after the current one offers its first unplaced city (Ahmed 2014, 2020), or, with ``lowest_city``, the lowest-numbered unplaced city (Ahmed 2010).
    """  # noqa: E501
    lists = [mom_list, dad_list]
    if lowest_city:
        lists.append(sorted(mom_list))
    positions = [_positions(cities) for cities in lists]
    skips = [list(range(len(cities) + 1)) for cities in lists]

    def place(city):
        for city_positions, skip in zip(positions, skips):
            skip[city_positions[city]] = city_positions[city] + 1

    def first_unplaced(index):
        return lambda: lists[index][_first_free_position(skips[index], 0)]

    mom_fallback = first_unplaced(2 if lowest_city else 0)
    dad_fallback = first_unplaced(2 if lowest_city else 1)
    child = [start]
    place(start)
    city = start
    while len(child) < len(mom_list):
        alfa = _next_legitimate_city(mom_list, positions[0], skips[0], city, mom_fallback)
        beta = _next_legitimate_city(dad_list, positions[1], skips[1], city, dad_fallback)
        city = (beta, alfa)[distance_matrix_list[city][alfa] < distance_matrix_list[city][beta]]
        child.append(city)
        place(city)
    return child


def G1DListCrossoverSequentialConstructive(genome, **args):
    """The sequential constructive crossover (SCX) for G1DList.

    From the current city, each parent offers its first unplaced city after the current one (or, if there is none, its first unplaced city from the start, as in Ahmed 2014 and 2020); the child takes the cheaper of the two, dad's on a tie.
    With the genome parameter ``scx_lowest_city`` set (``genome.setParams(scx_lowest_city=True)``), a parent with no unplaced city after the current one offers the lowest-numbered unplaced city instead, as in Ahmed (2010).
    The sister starts at mom's first city, the brother at dad's; no random numbers are drawn.
    Ahmed, Z. H. (2010), Genetic algorithm for the traveling salesman problem using sequential constructive crossover operator, International Journal of Biometrics and Bioinformatics 3(6), 96-105.
    """  # noqa: E501
    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]
    listSize = len(gMom)

    distance_matrix_list = gMom.internalParams.get("distance_matrix_list", None)
    if distance_matrix_list is None:
        raise ValueError("Distance matrix list is required for Sequential Constructive Crossover SCX")
    lowest_city = gMom.getParam("scx_lowest_city", False)

    if args["count"] >= 1:
        sister = gMom.clone()
        sister.resetStats()
        sister.genomeList = _scx_child(gMom.genomeList[0], gMom.genomeList, gDad.genomeList, distance_matrix_list,
                                       lowest_city)

    if args["count"] == 2:
        brother = gDad.clone()
        brother.resetStats()
        brother.genomeList = _scx_child(gDad.genomeList[0], gMom.genomeList, gDad.genomeList, distance_matrix_list,
                                        lowest_city)
        assert listSize == len(brother)

    assert listSize == len(sister)
    checkTspListIntegrity(gMom, gDad, sister, brother)

    return (sister, brother)
