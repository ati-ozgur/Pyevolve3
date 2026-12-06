"""The edge recombination crossover ERX (Whitley et al. 1989), which builds the child from the parents' edges."""

from random import choice as rand_choice

from ._common import _empty_child, checkTspListIntegrity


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
