"""The generalized partition crossover GPX2 (Tinós, Whitley and Ochoa 2020), which keeps the shorter parent's path in every part where the parents can be exchanged.

Written from the paper, not from its authors' code (which is GPL-licensed, <https://github.com/rtinos/gpx2>); that code was only run, as a black box, to compare children.
The paper's procedures are named in the comments.

Tinós, R., Whitley, D. and Ochoa, G. (2020), A new generalized partition crossover for the traveling salesman problem: tunneling between local optima, Evolutionary Computation 28(2), 255-288.
"""  # noqa: E501

# nf of the paper: how many times fusion type 1 (Procedure 5) is repeated, 5 as in the paper's experiments
GPX2_DEFAULT_FUSIONS = 5
# nr of the paper: the most scans of Procedure 2, and the most repetitions of Procedure 4 after fusion type 2;
# 1000 as in the paper's experiments
GPX2_DEFAULT_SCANS = 1000

_FORWARD = 0
_REVERSE = 1


class _Partition:
    """The union graph of two tours split into AB cycles, and the components found in it.

    Cities are numbered by their position in the first parent, so the first parent is ``0, 1, ..., n - 1``.
    A city without common edges (degree 4 in the union graph) is split into itself and a ghost ``n + city`` (Procedure 1).
    A city with two common edges (degree 2) is left out (Procedure 0): its common edges join the cities at the ends of its run of common edges.
    Every other vertex has one edge of the first parent (``a_mate``), one of the second (``b_mate``) and one common edge (``partner``).
    ``partner`` skips components already known to be recombining: such a component joins the cities outside it like a run of common edges.
    """  # noqa: E501

    def __init__(self, size, dad):
        self.size = size
        position = [0] * size
        for index, city in enumerate(dad):
            position[city] = index
        common_next = []
        for city in range(size):
            step = position[(city + 1) % size] - position[city]
            common_next.append(step in (1, -1, size - 1, 1 - size))
        self.common_next = common_next
        split = [not common_next[city] and not common_next[city - 1] for city in range(size)]
        self.split = split
        self.a_mate = [-1] * (2 * size)
        self.partner = [-1] * (2 * size)
        self.active = []
        for city in range(size):
            self._add_city(city)
        self._second_parent(dad)
        # orientation of every split city: None until an assigned AB cycle fixes it
        self.orientation = [None] * size
        # the B mate of every vertex in the forward and in the reverse scan (fixed cities in their orientation)
        self.scan_mates = ([-1] * (2 * size), [-1] * (2 * size))
        for edge in range(len(self.b_edges)):
            self._set_b_edge(edge)
        self.b_mate = [-1] * (2 * size)
        self.component = [-1] * (2 * size)
        self.members = []
        self.recombining = []

    def _add_city(self, city):
        """The vertices of a city (Procedures 0 and 1), mom's edge to the next city and the common edges."""
        size = self.size
        common_next = self.common_next
        a_mate = self.a_mate
        partner = self.partner
        if not common_next[city]:
            later = (city + 1) % size
            end = size + city if self.split[city] else city
            a_mate[end] = later
            a_mate[later] = end
        if self.split[city]:
            partner[city] = size + city
            partner[size + city] = city
            self.active.extend((city, size + city))
        elif not (common_next[city] and common_next[city - 1]):
            self.active.append(city)
            if common_next[city]:
                # the start of a run of common edges: its end is the partner
                end = (city + 1) % size
                while common_next[end]:
                    end = (end + 1) % size
                partner[city] = end
                partner[end] = city

    def _second_parent(self, dad):
        """Dad's edges that are not common, and every city's (at most two) of them."""
        size = self.size
        self.b_edges = b_edges = []
        self.city_b_edges = city_b_edges = [[] for _ in range(size)]
        for index, first in enumerate(dad):
            second = dad[index + 1 - size]
            if (first + 1) % size == second or (second + 1) % size == first:
                continue
            city_b_edges[first].append(len(b_edges))
            city_b_edges[second].append(len(b_edges))
            b_edges.append((first, second))

    def _ends(self, edge, scan):
        """The vertices the second parent's edge joins in ``scan``: dad visits ``first`` and then ``second``.

        Read forward, a split city is entered at itself and left at its ghost; read in reverse, the other way round.
        """
        first, second = self.b_edges[edge]
        size = self.size
        if self.split[first]:
            orientation = self.orientation[first]
            if (scan if orientation is None else orientation) == _FORWARD:
                first += size
        if self.split[second]:
            orientation = self.orientation[second]
            if (scan if orientation is None else orientation) == _REVERSE:
                second += size
        return first, second

    def _set_b_edge(self, edge):
        for scan in (_FORWARD, _REVERSE):
            first, second = self._ends(edge, scan)
            mates = self.scan_mates[scan]
            mates[first] = second
            mates[second] = first

    def _fix(self, city, scan):
        """Fix the orientation of a split city to that of ``scan``, as an AB cycle of that scan was assigned."""
        if self.orientation[city] is None:
            self.orientation[city] = scan
            for edge in self.city_b_edges[city]:
                self._set_b_edge(edge)

    def _cycles(self, scan):
        """The AB cycles of the vertices not yet assigned, in ``scan``, each a list of vertices."""
        mates = self.scan_mates[scan]
        a_mate = self.a_mate
        component = self.component
        seen = set()
        cycles = []
        for start in self.active:
            if component[start] != -1 or start in seen:
                continue
            cycle = []
            vertex = start
            while True:
                cycle.append(vertex)
                other = a_mate[vertex]
                cycle.append(other)
                vertex = mates[other]
                if vertex == start:
                    break
            seen.update(cycle)
            cycles.append(cycle)
        return cycles

    def _add(self, vertices, scan):
        """A new component of ``vertices``, an AB cycle of ``scan``, whose split cities get that scan's orientation."""
        size = self.size
        for vertex in vertices:
            if vertex >= size or self.split[vertex]:
                self._fix(vertex % size, scan)
        mates = self.scan_mates[scan]
        number = len(self.members)
        for vertex in vertices:
            self.component[vertex] = number
            self.b_mate[vertex] = mates[vertex]
        self.members.append(list(vertices))
        return number

    def _open_ends(self, vertices):
        """How many of the vertices have a common edge that leaves them (the portals of a cycle not yet assigned)."""
        inside = set(vertices)
        partner = self.partner
        return sum(partner[vertex] not in inside for vertex in vertices)

    def _portals(self, number):
        """The vertices of a component whose common edge leaves it."""
        component = self.component
        partner = self.partner
        return [vertex for vertex in self.members[number] if component[partner[vertex]] != number]

    def _pairs(self, number, mates, portals):
        """The portals a parent's paths inside the component join, as a set of sorted pairs."""
        component = self.component
        partner = self.partner
        pairs = set()
        done = set()
        for start in portals:
            if start in done:
                continue
            vertex = mates[start]
            while True:
                inner = partner[vertex]
                if component[inner] != number:
                    break
                vertex = mates[inner]
            done.add(start)
            done.add(vertex)
            pairs.add((start, vertex) if start < vertex else (vertex, start))
        return pairs

    def _accept(self, number, pairs):
        """Record a recombining component and join the common edges at each pair of its portals (Procedure 4)."""
        partner = self.partner
        for first, second in pairs:
            outer_first = partner[first]
            outer_second = partner[second]
            partner[outer_first] = outer_second
            partner[outer_second] = outer_first
        self.recombining.append(number)

    def _try(self, number):
        """Accept the component if both parents join the same pairs of its portals (Procedure 3)."""
        portals = self._portals(number)
        pairs = self._pairs(number, self.a_mate, portals)
        if len(portals) > 2 and pairs != self._pairs(number, self.b_mate, portals):
            return False
        self._accept(number, pairs)
        return True

    def assign_cycles(self, scans):
        """Procedure 2: assign the AB cycles, the smallest first, switching between the forward and reverse scans.

        Cycles with two portals are recombining components, the others candidate components.
        """
        candidates = []
        largest = 2 * self.size + 1
        for _ in range(scans):
            forward = self._cycles(_FORWARD)
            if not forward:
                return candidates
            reverse = self._cycles(_REVERSE)
            smallest_forward = min(map(len, forward))
            smallest_reverse = min(map(len, reverse), default=largest)
            if smallest_forward < smallest_reverse:
                scan, chosen = _FORWARD, [cycle for cycle in forward if len(cycle) < smallest_reverse]
            elif smallest_reverse < smallest_forward:
                scan, chosen = _REVERSE, [cycle for cycle in reverse if len(cycle) < smallest_forward]
            else:
                # cycles of the same smallest size in both scans: those of the scan with fewer portals per cycle
                # (the paper does not say; the authors' code chooses so in the cases compared)
                same_forward = [cycle for cycle in forward if len(cycle) == smallest_forward]
                same_reverse = [cycle for cycle in reverse if len(cycle) == smallest_forward]
                portals_forward = sum(self._open_ends(cycle) for cycle in same_forward)
                portals_reverse = sum(self._open_ends(cycle) for cycle in same_reverse)
                if portals_reverse * len(same_forward) < portals_forward * len(same_reverse):
                    scan, chosen = _REVERSE, same_reverse
                else:
                    scan, chosen = _FORWARD, same_forward
            chosen.sort(key=len)
            for cycle in chosen:
                number = self._add(cycle, scan)
                portals = self._portals(number)
                if len(portals) == 2:
                    self._accept(number, self._pairs(number, self.a_mate, portals))
                else:
                    candidates.append(number)
        # step v: the cycles left after nr scans are candidates
        for cycle in self._cycles(_FORWARD):
            candidates.append(self._add(cycle, _FORWARD))
        return candidates

    def test_candidates(self, candidates, scans):
        """Procedures 3 and 4: accept candidates until none is accepted (at most ``scans`` rounds); the rest stay."""
        for _ in range(scans):
            remaining = [number for number in candidates if not self._try(number)]
            changed = len(remaining) != len(candidates)
            candidates = remaining
            if not changed:
                break
        return candidates

    def fuse(self, numbers):
        """One component of the vertices of ``numbers``, in the place of the first of them."""
        target = numbers[0]
        component = self.component
        for number in numbers[1:]:
            for vertex in self.members[number]:
                component[vertex] = target
            self.members[target].extend(self.members[number])
            self.members[number] = []
        return target

    def unfuse(self, infeasible, before):
        """Split the infeasible components back into the components of ``before`` that they hold."""
        left = set(infeasible)
        component = self.component
        result = []
        for number, vertices in before.items():
            if component[vertices[0]] in left:
                for vertex in vertices:
                    component[vertex] = number
                self.members[number] = vertices
                result.append(number)
        return result

    def fusion_neighbours(self, infeasible, scans):
        """Procedure 5 (fusion type 1): fuse infeasible neighbours, those with more common edges between them first.

        The paper lets only components with at most two infeasible neighbours take part, to keep the procedure linear; here every pair of neighbours can be fused (each component once per round), which finds more recombining components.
        A fusion that is not recombining stays fused, an infeasible component for the next round.
        """  # noqa: E501
        component = self.component
        partner = self.partner
        shared = {}
        for number in infeasible:
            for vertex in self._portals(number):
                other = component[partner[vertex]]
                if number < other:
                    shared[(number, other)] = shared.get((number, other), 0) + 1
        pairs = sorted(shared, key=lambda pair: (-shared[pair], pair))
        fused = set()
        result = list(infeasible)
        for first, second in pairs:
            if first in fused or second in fused:
                continue
            fused.update((first, second))
            self.fuse([first, second])
            result.remove(second)
        if not fused:
            return result, False
        return self.test_candidates(result, scans), True

    def _sequence(self, infeasible):
        """The infeasible components in the order the first parent visits them, one entry per visit."""
        component = self.component
        partner = self.partner
        a_mate = self.a_mate
        start = next(vertex for vertex in self._portals(infeasible[0]))
        visits = [component[start]]
        vertex = start
        while True:
            inner = a_mate[vertex]
            vertex = partner[inner]
            if vertex == start:
                return visits
            if component[vertex] != component[inner]:
                visits.append(component[vertex])

    def fusion_nested(self, infeasible, scans):
        """Fusion type 2 (Procedure 6), in this form: fuse infeasible components that the first parent enters once and leaves once.

        A set of components with only two common edges to the rest of the tour is one block in both parents (the paper's high level cuts are its portals), so it is a recombining component.
        In the first parent's sequence of visits to the components, such a set is a run of visits that holds every visit to its components.
        The shortest runs are fused first; then the candidates are tested again (Procedure 4), up to nr rounds.
        """  # noqa: E501
        infeasible = list(infeasible)
        for _ in range(scans):
            if len(infeasible) < 3:
                break
            runs = _closed_runs(self._sequence(infeasible))
            used = set()
            found = False
            for _, _, members in runs:
                if used & members:
                    continue
                used |= members
                numbers = sorted(members)
                target = self.fuse(numbers)
                self._try(target)
                for number in numbers:
                    infeasible.remove(number)
                found = True
            if not found:
                break
            infeasible = self.test_candidates(infeasible, scans)
        return infeasible


def _closed_runs(visits):
    """The runs of ``visits`` that hold every visit to their components and more than one component, shortest first.

    Each is ``(length - 1, start, components)``; of the runs that start at a component's first visit, the shortest one.
    """
    first = {}
    last = {}
    for index, number in enumerate(visits):
        first.setdefault(number, index)
        last[number] = index
    runs = []
    for start, number in enumerate(visits):
        if first[number] != start:
            continue
        end = last[number]
        index = start
        while index <= end:
            other = visits[index]
            if first[other] < start:
                break
            end = max(end, last[other])
            index += 1
        else:
            members = set(visits[start:end + 1])
            if end - start + 1 < len(visits) and len(members) > 1:
                runs.append((end - start, start, members))
    runs.sort(key=lambda run: run[:2])
    return runs


def _tour(size, edges):
    """The tour of the cities ``0`` to ``size - 1`` made of ``edges``, from city 0 (towards city 1 if joined)."""
    neighbours = [[] for _ in range(size)]
    for first, second in edges:
        neighbours[first].append(second)
        neighbours[second].append(first)
    tour = [0]
    previous, city = 0, 1 if 1 in neighbours[0] else neighbours[0][0]
    while city != 0:
        tour.append(city)
        ahead = neighbours[city]
        previous, city = city, ahead[1] if ahead[0] == previous else ahead[0]
    return tour


def _find_components(graph, fusions, scans):
    """Find the recombining components of ``graph`` (Steps 1 to 8 of Algorithm 1)."""
    candidates = graph.test_candidates(graph.assign_cycles(scans), scans)
    before = {number: list(graph.members[number]) for number in candidates}
    for _ in range(fusions):
        # two infeasible components fused are all that is left, which Step 8 makes a component anyway
        if len(candidates) < 3:
            break
        candidates, fused = graph.fusion_neighbours(candidates, scans)
        if not fused:
            break
    # fusions of type 1 that gave no recombining component are undone, so that fusion type 2 sees the smaller ones
    candidates = graph.unfuse(candidates, before)
    candidates = graph.fusion_nested(candidates, scans)
    if candidates:
        # Step 8: what is left is one recombining component
        graph.recombining.append(graph.fuse(candidates))


def _paths(graph, mom, distance_matrix_list):
    """Every recombining component's two paths, ``(length, edges)`` of mom's and of dad's."""
    size = graph.size
    choices = []
    for number in graph.recombining:
        parts = []
        for mates in (graph.a_mate, graph.b_mate):
            edges = []
            length = 0
            for vertex in graph.members[number]:
                other = mates[vertex]
                if vertex < other:
                    first, second = vertex % size, other % size
                    edges.append((first, second))
                    length += distance_matrix_list[mom[first]][mom[second]]
            parts.append((length, edges))
        choices.append(parts)
    return choices


def _gpx2(mom, dad, distance_matrix_list, fusions, scans):
    """The shortest and the second shortest child of GPX2; ``None`` if the parents have the same edges."""
    size = len(mom)
    local = {city: index for index, city in enumerate(mom)}
    graph = _Partition(size, [local[city] for city in dad])
    if not graph.active:
        return None
    _find_components(graph, fusions, scans)
    # Step 9: the shorter path of every recombining component (mom's if they are as long)
    choices = _paths(graph, mom, distance_matrix_list)
    best = [0 if mine[0] <= theirs[0] else 1 for mine, theirs in choices]
    second = list(best)
    closest = min(range(len(choices)), key=lambda index: abs(choices[index][0][0] - choices[index][1][0]))
    second[closest] = 1 - second[closest]
    common = [(city, (city + 1) % size) for city in range(size) if graph.common_next[city]]
    children = []
    for picks in (best, second):
        edges = list(common)
        for parts, pick in zip(choices, picks):
            edges.extend(parts[pick][1])
        children.append([mom[city] for city in _tour(size, edges)])
    return children


def G1DListCrossoverGPX2(genome, **args):
    """The generalized partition crossover GPX2 (Tinós, Whitley and Ochoa 2020).

    The union of the parents' edges is split into components that both parents enter and leave at the same cities, and in the same pairs; every component can take the path of either parent and the child is still a tour.
    Of the 2^k children of k components, the sister is the shortest (the shorter parent's path in every component), and the brother the second shortest (the one component whose two paths differ least takes the other).
    No child is longer than the shorter parent: if no component is found, the children are the parents, the shorter one as the sister.
    No random number is drawn; parents with the same edges give copies of themselves.

    Components are found as in the paper: cities of degree 4 are split by ghost cities, AB cycles are assigned smallest first from a forward and a reverse scan of dad, and candidates with more than two portals are tested by their simplified graphs, fused with their neighbours (``gpx2_fusions`` rounds, nf of the paper) and fused when nested.
    ``gpx2_scans`` (nr of the paper) bounds the scans and repeated tests.

    Needs ``distance_matrix_list`` (raises ``ValueError`` otherwise); the parents should be good tours (local optima), as random tours share too few edges to be partitioned.
    """  # noqa: E501
    gMom = args["mom"]
    gDad = args["dad"]
    distance_matrix_list = gMom.internalParams.get("distance_matrix_list")
    if distance_matrix_list is None:
        raise ValueError("GPX2 needs the genome parameter distance_matrix_list")
    fusions = gMom.getParam("gpx2_fusions", GPX2_DEFAULT_FUSIONS)
    scans = gMom.getParam("gpx2_scans", GPX2_DEFAULT_SCANS)
    for name, value in (("gpx2_fusions", fusions), ("gpx2_scans", scans)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must be a non-negative integer, got {value!r}")
    children = _gpx2(gMom.genomeList, gDad.genomeList, distance_matrix_list, fusions, scans)
    if children is None:
        children = [list(gMom.genomeList), list(gDad.genomeList)]
    sister = None
    brother = None
    if args["count"] >= 1:
        sister = gMom.clone()
        sister.resetStats()
        sister.genomeList = children[0]
    if args["count"] == 2:
        brother = gDad.clone()
        brother.resetStats()
        brother.genomeList = children[1]
    return (sister, brother)
