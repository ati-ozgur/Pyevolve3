"""Cycle based permutation crossovers: CX, CX1, ICX and CX2.

Every city stays at a position it has in one of the parents; the cycles of the two parents decide which one.
"""

from random import randint as rand_randint

from ._common import _empty_child, _positions, checkTspListIntegrity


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
