"""Partially mapped permutation crossovers: PMX (and IPMX), EPMX, UPMX and PropMC.

They exchange cities between the parents through position-wise swaps, which keep the child a valid permutation.
"""

from random import randint as rand_randint, random as rand_random

from ._common import _empty_child, _positions, checkTspListIntegrity
from .order import _ox_child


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
