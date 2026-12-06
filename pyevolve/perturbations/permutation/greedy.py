"""Distance-aware constructive permutation crossovers: GX (with its versions, VGX among them), IGX, UHX, SCX and DPX.

GX, IGX, UHX and SCX build the child city by city, choosing among the parents' next cities by distance; DPX joins the fragments of the parents' shared edges by distance.
They need ``distance_matrix_list`` set on the genome.
"""  # noqa: E501

from heapq import nsmallest
from random import randint as rand_randint

from ._common import _circular_links, _positions

try:  # optional: the very greedy crossover (GX with gx_very_greedy) uses it to find the nearest city faster
    import numpy as _numpy
except ImportError:  # pragma: no cover - numpy is not a dependency of the core library
    _numpy = None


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


def _neighbour_sets(mom_list, dad_list):
    """The neighbours of every city in both parents: the city before and the one after it in mom and in dad."""
    size = len(mom_list)
    neighbours = {city: set() for city in mom_list}
    for parent in (mom_list, dad_list):
        for i, city in enumerate(parent):
            neighbours[city].update((parent[i - 1], parent[(i + 1) % size]))
    return neighbours


def _very_greedy_child(mom_list, dad_list, start, distance_matrix_list):
    """Build one VGX child (Julstrom 1995) starting at ``start``.

    From the current city, the child goes to the nearest unvisited of its neighbours in both parents (the city before and the one after it in mom and in dad); if all are visited, to the nearest unvisited city.
    Ties go to the lowest city number, so the numpy and the pure Python search give the same child.
    """  # noqa: E501
    neighbours = _neighbour_sets(mom_list, dad_list)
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


def _neighbour_child(neighbours, start, distance_matrix_list, version, sample_size):
    """Build one child of a four-neighbour version of GX other than VGX, starting at ``start``.

    The candidates are the current city's neighbours in both parents (``neighbours``, from ``_neighbour_sets``), ties going to the lowest city number.
    ``"nearest"`` (Grefenstette et al. 1985 as Ismkhan and Zamanifar read it) goes to the nearest of them, visited or not, and if it is visited, to a random unvisited city.
    ``"neighbours"`` (Liepins et al. 1987, Suh and Van Gucht 1987) goes to the nearest unvisited one, and if all are visited, to a random unvisited city.
    ``"sample"`` (Jog et al. 1989) is ``"neighbours"``, but if all are visited, goes to the nearest of ``sample_size`` random unvisited cities.
    """  # noqa: E501
    # the unvisited cities in a list (for the random draws) and their places in it; a visited city is swapped out
    unvisited = list(neighbours)
    where = {city: i for i, city in enumerate(unvisited)}

    def visit(city):
        i, last = where.pop(city), unvisited.pop()
        if last != city:
            unvisited[i], where[last] = last, i

    curr = start
    child = [curr]
    visit(curr)
    while unvisited:
        row = distance_matrix_list[curr]
        if version == "nearest":
            nearest = min(neighbours[curr], key=lambda city: (row[city], city))
            curr = nearest if nearest in where else None
        else:
            candidates = [city for city in neighbours[curr] if city in where]
            curr = min(candidates, key=lambda city: (row[city], city)) if candidates else None
        if curr is None and version == "sample":
            # a partial Fisher-Yates shuffle moves sample_size random unvisited cities to the front of the list
            size = min(sample_size, len(unvisited))
            for i in range(size):
                j = rand_randint(i, len(unvisited) - 1)
                unvisited[i], unvisited[j] = unvisited[j], unvisited[i]
                where[unvisited[i]], where[unvisited[j]] = i, j
            curr = min(unvisited[:size], key=lambda city: (row[city], city))
        elif curr is None:
            curr = unvisited[rand_randint(0, len(unvisited) - 1)]
        child.append(curr)
        visit(curr)
    return child


GX_VERSIONS = ("next", "nearest", "neighbours", "sample", "very_greedy")


def _gx_version(genome):
    """The GX version that the genome parameters ``gx_version`` and ``gx_very_greedy`` select, ``"next"`` by default."""
    version = genome.getParam("gx_version", None)
    if version is not None and version not in GX_VERSIONS:
        raise ValueError(f"gx_version must be one of {GX_VERSIONS}, not {version!r}")
    if genome.getParam("gx_very_greedy", False):
        if version not in (None, "very_greedy"):
            raise ValueError(f"gx_very_greedy=True selects VGX, which contradicts gx_version={version!r}")
        return "very_greedy"
    sample_size = genome.getParam("gx_sample_size", 20)
    if not isinstance(sample_size, int) or sample_size < 1:
        raise ValueError(f"gx_sample_size must be a positive integer, not {sample_size!r}")
    return version or "next"


def _neighbour_crossover(gMom, gDad, position, count, version):
    """Children of a four-neighbour version of GX: the sister starts at mom's city at ``position``, the brother at dad's.

    Neighbours have no direction, so reading the parents backwards (as GX does for the brother) would change nothing.
    """  # noqa: E501
    mom_list, dad_list = gMom.genomeList, gDad.genomeList
    distance_matrix_list = gMom.internalParams["distance_matrix_list"]
    if version == "very_greedy":
        def build(start):
            return _very_greedy_child(mom_list, dad_list, start, distance_matrix_list)
    else:
        neighbours = _neighbour_sets(mom_list, dad_list)
        sample_size = gMom.getParam("gx_sample_size", 20)

        def build(start):
            return _neighbour_child(neighbours, start, distance_matrix_list, version, sample_size)
    sister = brother = None
    if count >= 1:
        sister = gMom.clone()
        sister.resetStats()
        sister.genomeList = build(mom_list[position])
    if count == 2:
        brother = gDad.clone()
        brother.resetStats()
        brother.genomeList = build(dad_list[position])
    return (sister, brother)


def G1DListCrossoverGreedy(genome, **args):
    """
        The Greedy Crossover(GX) for G1DList  (Greedy Crossover)

        A child starts at a random city of mom and moves on to the nearer of the cities that follow the current one in
        mom and in dad, or the other one if the nearer is already in the child; if both are, to a random unvisited city.
        The brother is built the same way on both parents read backwards.

        The genome parameter ``gx_version`` selects another version; all of them compare the four neighbours of the
        current city (the city before and the one after it in mom and in dad), and the brother starts at dad's city at
        the start position:

        - ``"nearest"``: the nearest neighbour; if it is in the child, a random unvisited city (Grefenstette et al.
          1985 as Ismkhan and Zamanifar 2013 read it).
        - ``"neighbours"``: the nearest unvisited neighbour; if all four are in the child, a random unvisited city
          (Liepins et al. 1987; Suh and Van Gucht 1987).
        - ``"sample"``: as ``"neighbours"``, but the nearest of ``gx_sample_size`` (20) random unvisited cities
          (Jog, Suh and Van Gucht 1989).
        - ``"very_greedy"`` (or ``gx_very_greedy=True``): as ``"neighbours"``, but the nearest of all unvisited cities,
          the very greedy crossover (VGX) of Julstrom 1995.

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

    version = _gx_version(gMom)
    c1Inital = rand_randint(0, len(gMom.genomeList) - 1)

    if version != "next":
        return _neighbour_crossover(gMom, gDad, c1Inital, args["count"], version)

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

    return (sister, brother)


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

    return (sister, brother)


def _uhx_child(start, mom_list, dad_list, distance_matrix_list):
    """Build one UHX child from ``start``: four pointers walk the parents' tours, and the nearest pointed city is next.

    A pointer goes right and one left from ``start`` in mom, and the same in dad; a pointer passes over the cities already in the child.
    The nearest of the (up to four different) cities they point to joins the child, a tie between different cities being drawn at random (pointers in the order mom right, mom left, dad right, dad left).
    Only the pointers on the chosen city move past it, the others stay where they are.
    """  # noqa: E501
    size = len(mom_list)
    mom_start, dad_start = mom_list.index(start), dad_list.index(start)
    # [tour, position, step] of each pointer; a pointer on a placed city moves on before it is read
    pointers = [[mom_list, mom_start, 1], [mom_list, mom_start, -1],
                [dad_list, dad_start, 1], [dad_list, dad_start, -1]]
    placed = {start}
    child = [start]
    current = start
    while len(child) < size:
        cities = []
        for pointer in pointers:
            tour, position, step = pointer
            while tour[position] in placed:
                position = (position + step) % size
            pointer[1] = position
            if tour[position] not in cities:
                cities.append(tour[position])
        row = distance_matrix_list[current]
        shortest = min(row[city] for city in cities)
        nearest = [city for city in cities if row[city] == shortest]
        current = nearest[0] if len(nearest) == 1 else nearest[rand_randint(0, len(nearest) - 1)]
        placed.add(current)
        child.append(current)
    return child


def G1DListCrossoverUHX(genome, **args):
    """The heuristic crossover of Vahdati et al. (2009), called UHX (unnamed heuristic crossover) by Ismkhan and Zamanifar, for G1DList.

    Four pointers start at a random city, going right and left in mom and in dad; the child takes the nearest of the cities they point to (the distance from the city it last took, a tie between different cities drawn at random), and only the pointers on that city move on, past the cities already in the child.
    The sister and the brother each start at a random city (the sister at one of mom, the brother at one of dad).
    Vahdati, G., Yaghoubi, M., Poostchi, M. and Naghibi S., M. B. (2009), A new approach to solve traveling salesman problem using genetic algorithm based on heuristic crossover and mutation operator, SoCPaR 2009, pp. 112-116, doi:10.1109/SoCPaR.2009.33.
    """  # noqa: E501
    g_mom = args["mom"]
    g_dad = args["dad"]
    distance_matrix_list = g_mom.internalParams.get("distance_matrix_list", None)
    if distance_matrix_list is None:
        raise ValueError("Distance matrix list is required for the heuristic crossover (UHX)")

    def child_of(parent):
        child = parent.clone()
        child.resetStats()
        child.genomeList = []
        if parent.genomeList:
            start = parent.genomeList[rand_randint(0, len(parent.genomeList) - 1)]
            child.genomeList = _uhx_child(start, g_mom.genomeList, g_dad.genomeList, distance_matrix_list)
        return child

    sister = child_of(g_mom) if args["count"] >= 1 else None
    brother = child_of(g_dad) if args["count"] == 2 else None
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

    return (sister, brother)


def _dpx_fragments(tour, other_previous, other_next):
    """Cut ``tour`` at every edge that the other tour does not have; return the fragments in the order of ``tour``.

    Returns ``None`` when no edge is cut (both tours have the same edges).
    """
    size = len(tour)
    cuts = [i for i in range(size) if tour[i - 1] not in (other_previous[tour[i]], other_next[tour[i]])]
    if not cuts:
        return None
    return [[tour[i % size] for i in range(start, end)] for start, end in zip(cuts, cuts[1:] + [cuts[0] + size])]


def _dpx_endpoints(fragments):
    """The ends of the fragments in their order, first then last (a fragment of one city once)."""
    return [city for fragment in fragments for city in (fragment[0], fragment[-1])[:min(len(fragment), 2)]]


def _dpx_child(fragments, start, parent_links, distance_matrix_list):
    """Join the fragments greedily into one tour, beginning with the fragment that ends in ``start``.

    From the end of the tour so far, the nearest end of a fragment not yet in the tour is taken (the first in fragment order on a tie), provided that the edge to it is in neither parent; the fragment is then walked from that end to its other end.
    If every such edge is in a parent, the nearest end is taken anyway (the one-pass DPX of Merz and Freisleben 2001, which does not backtrack).
    The closing edge from the last city back to ``start`` is not checked either.
    A city has at most four neighbours in the parents, so the allowed end is among the five nearest.
    """  # noqa: E501
    fragment_of = {}
    for index, fragment in enumerate(fragments):
        fragment_of[fragment[0]] = fragment_of[fragment[-1]] = index
    ends = _dpx_endpoints(fragments)  # the ends of the unused fragments, in fragment order

    def use(fragment):
        ends.remove(fragment[0])
        if len(fragment) > 1:
            ends.remove(fragment[-1])

    first = fragments[fragment_of[start]]
    child = list(first) if first[0] == start else first[::-1]
    use(first)
    while ends:
        current = child[-1]
        distance = distance_matrix_list[current].__getitem__
        neighbours = {links[current] for links in parent_links}
        city = min(ends, key=distance)
        if city in neighbours:
            city = next((end for end in nsmallest(5, ends, key=distance) if end not in neighbours), city)
        fragment = fragments[fragment_of[city]]
        child.extend(fragment if fragment[0] == city else fragment[::-1])
        use(fragment)
    return child


def _dpx(tour, other_links, parent_links, distance_matrix_list):
    """One DPX child: ``tour`` cut where the other parent differs, rejoined from a random fragment end."""
    fragments = _dpx_fragments(tour, *other_links)
    if fragments is None:
        return list(tour)
    ends = _dpx_endpoints(fragments)
    start = ends[rand_randint(0, len(ends) - 1)]
    return _dpx_child(fragments, start, parent_links, distance_matrix_list)


def G1DListCrossoverDPX(genome, **args):
    """The distance preserving crossover (DPX) for G1DList.

    The child keeps the edges the parents share and joins the fragments they leave greedily with new edges.
    Mom's tour is cut at every edge that dad does not have; from a random end of a fragment, the tour so far is extended by the nearest end of an unused fragment whose edge to it is in neither parent (if there is none, by the nearest end anyway), until every fragment is used.
    The brother is built the same way from dad, with a random end of his own: both parents have the same fragments, read in the order of the parent.
    Parents with the same edges give copies of themselves, and no random number is drawn for them.
    Freisleben, B. and Merz, P. (1996), A genetic local search algorithm for solving symmetric and asymmetric traveling salesman problems, IEEE ICEC 1996, 616-621; New genetic local search operators for the traveling salesman problem, PPSN IV, 890-899.
    """  # noqa: E501
    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]

    distance_matrix_list = gMom.internalParams.get("distance_matrix_list", None)
    if distance_matrix_list is None:
        raise ValueError("Distance matrix list is required for Distance Preserving Crossover (DPX)")

    mom_links = _circular_links(gMom.genomeList)
    dad_links = _circular_links(gDad.genomeList)
    parent_links = mom_links + dad_links

    if args["count"] >= 1:
        sister = gMom.clone()
        sister.resetStats()
        sister.genomeList = _dpx(gMom.genomeList, dad_links, parent_links, distance_matrix_list)

    if args["count"] == 2:
        brother = gDad.clone()
        brother.resetStats()
        brother.genomeList = _dpx(gDad.genomeList, mom_links, parent_links, distance_matrix_list)

    return (sister, brother)
