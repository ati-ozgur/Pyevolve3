"""The edge assembly crossover EAX (Nagata and Kobayashi 1997, 2013), which assembles the child from the parents' edges.

Ported from the authors' C++ code, GA-EAX by Yuichi Nagata (MIT licence, <https://github.com/nagata-yuichi/GA-EAX>, file ``GA_EAX_1.0/Normal/cross.cpp``), the code of Nagata and Kobayashi (2013).
The port follows that code step by step, including the order in which it draws random numbers and breaks ties, so that a test can replay the C++ code's draws and compare the children (``tests/data/eax_cpp_reference.json``).
The comments name the C++ functions and variables a step comes from.

Nagata, Y. and Kobayashi, S. (1997), Edge assembly crossover: A high-power genetic algorithm for the traveling salesman problem, ICGA 1997, 450-457.
Nagata, Y. and Kobayashi, S. (2013), A powerful genetic algorithm using edge assembly crossover for the traveling salesman problem, INFORMS Journal on Computing 25(2), 346-363.
"""  # noqa: E501

from heapq import nsmallest
from random import randrange as rand_randrange

# fNearNumMax of the C++ TEvaluator: the length of every city's list of nearest cities
EAX_NEAR_MAX = 50
# nearMax of TCross::MakeCompleteSol, N_near of the paper:
# the nearest cities searched first when two subtours are joined
EAX_NEAR_FIRST = 10
# numOfKids of the C++ code, N_ch of the paper: the number of children (E-sets) tried per parent, 30 as recommended
EAX_DEFAULT_CHILDREN = 30

_near_cache = {}
_relabel_cache = {}


def _near_cities(distance_matrix_list):
    """Every city's ``EAX_NEAR_MAX`` nearest cities, nearest first (``TEvaluator::SetInstance``, ``fNearCity``).

    Of cities at the same distance the one with the higher number comes first, as in the C++ code, which keeps the last of them it scans.
    The lists are computed once per matrix object (the GA passes the same one every call).
    """  # noqa: E501
    key = id(distance_matrix_list)
    cached = _near_cache.get(key)
    if cached is None or cached[0] is not distance_matrix_list:
        size = len(distance_matrix_list)
        backwards = range(size - 1, -1, -1)
        near = []
        for city in range(size):
            row = distance_matrix_list[city]
            # nsmallest is stable: of equal distances, the first in backwards order (the highest city number) wins
            nearest = nsmallest(EAX_NEAR_MAX + 1, backwards, key=row.__getitem__)
            near.append([other for other in nearest if other != city][:EAX_NEAR_MAX])
        _near_cache.clear()
        cached = (distance_matrix_list, near)
        _near_cache[key] = cached
    return cached[1]


def _relabelled(distance_matrix_list, tour):
    """``(cities, matrix)``: the tour's cities in increasing order and their distances, if they are not 0 to n - 1.

    EAX numbers the cities 0 to n - 1, as the C++ code; a tour over other cities of the matrix (cities 1 to 8 of a 9 x 9 matrix, the customers without the depot) is relabelled in increasing order of city.
    The matrix of those cities is made once per matrix object and city set; ``(None, distance_matrix_list)`` if the tour holds the cities 0 to n - 1 of an n x n matrix.
    """  # noqa: E501
    size = len(tour)
    if len(distance_matrix_list) == size and min(tour) == 0 and max(tour) == size - 1:
        return None, distance_matrix_list
    cities = tuple(sorted(tour))
    key = (id(distance_matrix_list), cities)
    cached = _relabel_cache.get(key)
    if cached is None or cached[0] is not distance_matrix_list:
        matrix = [[distance_matrix_list[a][b] for b in cities] for a in cities]
        _relabel_cache.clear()
        cached = (distance_matrix_list, cities, matrix)
        _relabel_cache[key] = cached
    return cities, cached[2]


def _links(tour):
    """``links[city] = [city before, city after]`` in the tour, as ``TIndi::fLink``."""
    links = [None] * len(tour)
    for i, city in enumerate(tour):
        links[city] = [tour[i - 1], tour[(i + 1) % len(tour)]]
    return links


def _replace(links, city, old, new, journal):
    """Replace the neighbour ``old`` of ``city`` by ``new`` (the C++ code's ``if (fLink[x][0] == old) ... else ...``).

    The change is appended to ``journal`` as ``(city, slot, old, new)``, so that it can be undone and replayed.
    """
    link = links[city]
    slot = 0 if link[0] == old else 1
    link[slot] = new
    journal.append((city, slot, old, new))


class _ABCycles:
    """The AB-cycles of the parents A and B (``TCross::SetABcycle`` and ``TCross::FormABcycle``).

    An AB-cycle alternates an edge of A and an edge of B; the union of the parents' edges falls apart into AB-cycles, found by random walks.
    ``cycles`` holds them as city lists ``c`` whose pairs ``c[2j], c[2j+1]`` are edges of A and ``c[2j+1], c[2j+2]`` edges of B, and ``gains`` how much shorter A gets when its edges of the cycle are replaced by B's.
    A cycle of two cities, an edge in both parents, is dropped.
    The search stops once ``limit`` cycles are found, as the C++ code does for the E-sets of a single AB-cycle.
    """  # noqa: E501

    def __init__(self, links_a, links_b, distance_matrix_list, limit):
        size = len(links_a)
        self.distance = distance_matrix_list
        self.limit = limit
        # near_data: [edges left, A's first neighbour, B's first, A's second, B's second]
        self.near = [[2, a[0], b[0], a[1], b[1]] for a, b in zip(links_a, links_b)]
        # koritsu: the cities with both edges of a parent left, bunki: with one left; *_inv: their places in the lists
        self.koritsu = list(range(size))
        self.kori_inv = list(range(size))
        self.bunki = []
        self.bun_inv = [0] * size
        self.route = [0] * (2 * size + 1)
        self.posi = 0
        self.cycles = []
        self.gains = []
        self._search()

    def _swap(self, city, first):
        """Swap the two neighbours of ``city`` in the slots ``first`` and ``first + 2`` (``TCross::Swap``)."""
        data = self.near[city]
        data[first], data[first + 2] = data[first + 2], data[first]

    def _search(self):  # noqa: C901, PLR0912, PLR0915 - the walk of TCross::SetABcycle, kept as the C++ code has it
        near, route = self.near, self.route
        check = [-1] * len(near)  # check_koritsu: where on the route a city was reached first
        new_start = True
        st = ci = pr_type = 0
        while self.koritsu:
            if new_start:
                self.posi = 0
                st = self.koritsu[rand_randrange(len(self.koritsu))]
                check[st] = 0
                route[0] = st
                ci = st
                pr_type = 2
            else:
                ci = route[self.posi]
            closed = False
            while not closed:
                self.posi += 1
                posi = self.posi
                pr = ci
                if pr_type == 1:
                    ci = near[pr][posi % 2 + 1]
                elif pr_type == 2:
                    r = rand_randrange(2)
                    ci = near[pr][posi % 2 + 1 + 2 * r]
                    if r == 0:
                        self._swap(pr, posi % 2 + 1)
                else:
                    ci = near[pr][posi % 2 + 3]
                route[posi] = ci
                if near[ci][0] == 2:
                    if ci == st:
                        if check[st] == 0:
                            if (posi - check[st]) % 2 == 0:
                                if near[st][posi % 2 + 1] == pr:
                                    self._swap(ci, posi % 2 + 1)
                                if self._form(1):
                                    return
                                new_start, closed, pr_type = False, True, 1
                            else:
                                self._swap(ci, posi % 2 + 1)
                                pr_type = 2
                            check[st] = self.posi
                        else:
                            if self._form(2):
                                return
                            new_start, closed = True, True
                    elif check[ci] == -1:
                        check[ci] = posi
                        if near[ci][posi % 2 + 1] == pr:
                            self._swap(ci, posi % 2 + 1)
                        pr_type = 2
                    elif check[ci] > 0:
                        self._swap(ci, posi % 2 + 1)
                        if (posi - check[ci]) % 2 == 0:
                            if self._form(1):
                                return
                            new_start, closed, pr_type = False, True, 1
                        else:
                            self._swap(ci, (posi + 1) % 2 + 1)
                            pr_type = 3
                elif near[ci][0] == 1:
                    if ci == st:
                        if self._form(1):
                            return
                        new_start, closed = True, True
                    else:
                        pr_type = 1
        while self.bunki:
            self.posi = 0
            st = self.bunki[rand_randrange(len(self.bunki))]
            route[0] = st
            ci = st
            closed = False
            while not closed:
                pr = ci
                self.posi += 1
                ci = near[pr][self.posi % 2 + 1]
                route[self.posi] = ci
                if ci == st:
                    if self._form(1):
                        return
                    closed = True

    def _form(self, st_appear):  # noqa: C901 - TCross::FormABcycle, kept as the C++ code has it
        """Cut the AB-cycle that ends at the current place of the route off the route (``TCross::FormABcycle``).

        Every city of the cycle loses one edge of each parent; it returns True once ``limit`` cycles are found.
        """
        near, route = self.near, self.route
        a_edge_first = self.posi % 2 == 0  # edge_type 1
        st = route[self.posi]
        cycle = [st]
        st_count = 0
        while True:
            self.posi -= 1
            ci = route[self.posi]
            if near[ci][0] == 2:
                # it moves from koritsu to bunki
                i, last = self.kori_inv[ci], self.koritsu.pop()
                if last != ci:
                    self.koritsu[i], self.kori_inv[last] = last, i
                self.bun_inv[ci] = len(self.bunki)
                self.bunki.append(ci)
            elif near[ci][0] == 1:
                i, last = self.bun_inv[ci], self.bunki.pop()
                if last != ci:
                    self.bunki[i], self.bun_inv[last] = last, i
            near[ci][0] -= 1
            if ci == st:
                st_count += 1
            if st_count == st_appear:
                break
            cycle.append(ci)
        if len(cycle) == 2:
            return False
        if not a_edge_first:
            cycle = cycle[1:] + cycle[:1]
        length = len(cycle)
        distance = self.distance
        gain = 0
        for j in range(0, length, 2):
            gain += distance[cycle[j]][cycle[j + 1]] - distance[cycle[j + 1]][cycle[(j + 2) % length]]
        self.cycles.append(cycle)
        self.gains.append(gain)
        return len(self.cycles) == self.limit


def _apply_ab_cycle(links, cycle, journal):
    """Replace A's edges in ``cycle`` by B's in the intermediate solution ``links`` (``TCross::ChangeSol``)."""
    length = len(cycle)
    for j in range(0, length, 2):
        r1, r2 = cycle[j], cycle[j + 1]
        b1, b2 = cycle[j - 1], cycle[(j + 2) % length]
        _replace(links, r1, r2, b1, journal)
        _replace(links, r2, r1, b2, journal)


def _subtours(links, order):
    """The subtours of the intermediate solution, as the C++ code's units (``TCross::MakeUnit``).

    ``order`` is parent A from its city 0, as the C++ code's ``fOrder``; the units are numbered in the order of their first city in it.
    Returns ``(label, units)``: the unit of every city, and per unit ``[number of cities, place in order where its last run starts, unit]``, the start city of the search for the unit's joins.
    """  # noqa: E501
    label = [-1] * len(links)
    units = []
    for city in order:
        if label[city] != -1:
            continue
        unit = len(units)
        pre, curr, size = -1, city, 0
        while True:
            label[curr] = unit
            size += 1
            link = links[curr]
            nxt = link[0] if link[0] != pre else link[1]
            pre, curr = curr, nxt
            if curr == city:
                break
        units.append([size, 0, unit])
    # the C++ code starts its search in a unit at the first city of the unit's last run of A's cities
    for posi, city in enumerate(order):
        if posi == 0 or label[order[posi - 1]] != label[city]:
            units[label[city]][1] = posi
    return label, units


def _best_exchange(cities, in_center, links, near, distance):  # noqa: C901 - the search of TCross::MakeCompleteSol
    """The exchange of two edges that joins the subtour ``cities`` to another subtour at the least cost.

    ``cities`` is the subtour, walked from its start, with its first two cities repeated at the end; ``in_center`` marks its cities.
    An edge a-b of the subtour and an edge c-d of another become a-c and b-d (or a-d and b-c), for c among the ``EAX_NEAR_FIRST`` nearest cities of a, then among the ``EAX_NEAR_MAX`` nearest; if no other subtour is among them, a random edge of the subtour is joined to the first city of another.
    Returns ``((a, b, c, d), gain)``: a-b and c-d are replaced by a-c and b-d, and ``gain`` is how much shorter that makes the solution.
    """  # noqa: E501
    size = len(cities) - 2
    best = None
    best_diff = float("-inf")
    for near_max in (EAX_NEAR_FIRST, EAX_NEAR_MAX):
        for s in range(1, size + 1):
            a = cities[s]
            row_a = distance[a]
            for c in near[a][:near_max]:
                if in_center[c]:
                    continue
                row_c, ac, links_c = distance[c], row_a[c], links[c]
                for b in (cities[s - 1], cities[s + 1]):
                    ab = row_a[b]
                    row_b = distance[b]
                    bc = row_b[c]
                    for d in links_c:
                        # the gain of replacing a-b and c-d by a-c and b-d, then by a-d and b-c
                        diff = ab + row_c[d] - ac - row_b[d]
                        if diff > best_diff:
                            best, best_diff = (a, b, c, d), diff
                        diff = ab + distance[d][c] - row_a[d] - bc
                        if diff > best_diff:
                            best, best_diff = (a, b, d, c), diff
        if best is not None:
            return best, best_diff
    # no other subtour among the nearest cities: a random edge of this one and the first city of another
    r = rand_randrange(size - 1)
    a, b = cities[r], cities[r + 1]
    c = next(city for city in range(len(links)) if not in_center[city])
    d = links[c][0]
    return (a, b, c, d), distance[a][b] + distance[c][d] - distance[a][c] - distance[b][d]


def _join_subtours(links, order, near, distance_matrix_list, journal):
    """Join the subtours into one tour, the smallest first, each by the best exchange of two edges with another subtour.

    The search is ``_best_exchange``; the order of the subtours and their start cities follow ``TCross::MakeCompleteSol``.
    Returns how much shorter the joins made the solution (negative if longer).
    """  # noqa: E501
    label, units = _subtours(links, order)
    owner = list(range(len(units)))  # the units merged into a unit, as a union-find over the first unit numbers

    def find(unit):
        while owner[unit] != unit:
            owner[unit] = owner[owner[unit]]
            unit = owner[unit]
        return unit

    in_center = [False] * len(links)
    gain = 0
    while len(units) > 1:
        center = min(range(len(units)), key=lambda u: units[u][0])  # the first of the smallest
        st = order[units[center][1]]
        cities = []
        pre, curr = -1, st
        while True:
            in_center[curr] = True
            cities.append(curr)
            link = links[curr]
            pre, curr = curr, link[0] if link[0] != pre else link[1]
            if curr == st:
                break
        (aa, bb, a1, b1), diff = _best_exchange(cities + cities[:2], in_center, links, near, distance_matrix_list)
        _replace(links, aa, bb, a1, journal)
        _replace(links, bb, aa, b1, journal)
        _replace(links, a1, b1, aa, journal)
        _replace(links, b1, a1, bb, journal)
        gain += diff
        # merge the unit of a1 into the center unit; the last unit takes the merged one's number, as in the C++ code
        select_unit = find(label[a1])
        select = next(u for u in range(len(units)) if units[u][2] == select_unit)
        units[center][0] += units[select][0]
        units[center][1] = max(units[center][1], units[select][1])
        owner[select_unit] = units[center][2]
        units[select] = units[-1]
        units.pop()
        for city in cities:
            in_center[city] = False
    return gain


def _tour_from_links(links, start):
    """The tour of ``links`` from ``start``, first to its second neighbour (the city after it in the parent if kept)."""
    tour = [start]
    pre, curr = start, links[start][1]
    while curr != start:
        tour.append(curr)
        link = links[curr]
        pre, curr = curr, link[0] if link[0] != pre else link[1]
    return tour


def _eax_child(tour_a, tour_b, distance_matrix_list, near, children):
    """The best of ``children`` EAX-Single children of A and B, or A if none is shorter (``TCross::DoIt``).

    Every child is A with the edges of one AB-cycle replaced by B's, its subtours joined.
    The child that makes A the most shorter is kept, as the greedy selection of the C++ code (``fFlagC[0] = 1``) does.
    """
    links_a = _links(tour_a)
    # fOrder: parent A from city 0, first to the city before it in tour_a, as the C++ code walks fLink[0][0] first
    order = _tour_from_links([[link[1], link[0]] for link in links_a], 0)
    ab = _ABCycles(links_a, _links(tour_b), distance_matrix_list, children)
    count = len(ab.cycles)
    # tRand->Permutation: the order in which the AB-cycles are tried, one rand() % (count - i) per place
    left = list(range(count))
    permutation = [left.pop(rand_randrange(count - i)) for i in range(count)]
    # every child is made in links_a and undone afterwards (TCross::BackToPa1); the best is made again at the end
    best_journal, best_gain = None, 0
    for number in permutation[:children]:
        journal = []
        _apply_ab_cycle(links_a, ab.cycles[number], journal)
        gain = ab.gains[number] + _join_subtours(links_a, order, near, distance_matrix_list, journal)
        # the C++ code also requires 2 * fBest_Num_E < fDis_AB, a variable only Block2 sets (0 for EAX-Single)
        if gain > best_gain:
            best_journal, best_gain = journal, gain
        for city, slot, old, _ in reversed(journal):
            links_a[city][slot] = old
    if best_journal is None:
        return list(tour_a)
    for city, slot, _, new in best_journal:  # TCross::GoToBest
        links_a[city][slot] = new
    return _tour_from_links(links_a, tour_a[0])


def G1DListCrossoverEAX(genome, **args):
    """The edge assembly crossover (EAX) for G1DList, ported from the authors' C++ code (GA-EAX, Nagata and Kobayashi 2013).

    The union of the parents' edges is split into AB-cycles, cycles that take an edge of parent A, then one of parent B, and so on.
    A child is A with A's edges of one AB-cycle (an E-set of one AB-cycle, EAX-Single) replaced by B's edges, which splits A into subtours; they are joined one by one, the smallest first, by the exchange of two edges that adds the least length, searched among the 10 (else 50) nearest cities.
    ``eax_children`` (default 30) children are tried, one per AB-cycle, and the shortest is kept if it is shorter than A; otherwise the child is a copy of A, as in the greedy selection of the C++ code.
    The sister has A = mom and B = dad, the brother A = dad and B = mom.
    Parents with the same edges give copies of themselves.
    Needs ``distance_matrix_list`` on the genome, with symmetric distances; a tour over other cities than 0 to n - 1 is relabelled in increasing order of city.

    The C++ code (<https://github.com/nagata-yuichi/GA-EAX>, MIT licence) is followed step by step, with its random draws and ties; its entropy-preserving selection, which needs the edge frequencies of the whole population, and its Block2 E-sets (stage II of the GA) are not ported.
    Nagata, Y. and Kobayashi, S. (1997), Edge assembly crossover: A high-power genetic algorithm for the traveling salesman problem, ICGA 1997, 450-457.
    Nagata, Y. and Kobayashi, S. (2013), A powerful genetic algorithm using edge assembly crossover for the traveling salesman problem, INFORMS Journal on Computing 25(2), 346-363.
    """  # noqa: E501
    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]

    distance_matrix_list = gMom.internalParams.get("distance_matrix_list", None)
    if distance_matrix_list is None:
        raise ValueError("Distance matrix list is required for Edge Assembly Crossover (EAX)")
    children = gMom.getParam("eax_children", EAX_DEFAULT_CHILDREN)
    if not isinstance(children, int) or children < 1:
        raise ValueError(f"eax_children must be a positive integer, not {children!r}")
    cities, matrix = _relabelled(distance_matrix_list, gMom.genomeList)
    near = _near_cities(matrix)
    mom_list, dad_list = gMom.genomeList, gDad.genomeList
    if cities is not None:
        index = {city: i for i, city in enumerate(cities)}
        mom_list, dad_list = [index[city] for city in mom_list], [index[city] for city in dad_list]

    def child(tour_a, tour_b):
        tour = _eax_child(tour_a, tour_b, matrix, near, children)
        return tour if cities is None else [cities[i] for i in tour]

    if args["count"] >= 1:
        sister = gMom.clone()
        sister.resetStats()
        sister.genomeList = child(mom_list, dad_list)

    if args["count"] == 2:
        brother = gDad.clone()
        brother.resetStats()
        brother.genomeList = child(dad_list, mom_list)

    return (sister, brother)
