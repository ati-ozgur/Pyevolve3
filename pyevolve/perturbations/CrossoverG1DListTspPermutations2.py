from random import randint as rand_randint

from pyevolve.perturbations.CrossoverG1DListTspPermutations import G1DListCrossoverOX, G1DListCrossoverPMX
from pyevolve.perturbations.G1DListCrossoverSRX_Helper import connect_sub_tours, generate_genome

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
    """
        The OX6 Crossover for G1DList  (order crossover)

        See more information in [Solving travelling salesman problem using genetic algorithm based on heuristic
        crossover and mutation operator][ox6-paper].

        [ox6-paper]: https://www.impactjournals.us/index.php/download/archives/--1391174555-4.%20Eng-Solving%20Travelling%20Salesman-Kanchan%20Rani.pdf
    """

    sister = None
    brother = None
    g_mom = kwargs["mom"]
    g_dad = kwargs["dad"]
    list_size = len(g_mom)

    c1, c2 = rand_randint(0, list_size - 1), rand_randint(0, list_size - 1)

    while c1 == c2:
        c2 = rand_randint(0, list_size - 1)

    if c1 > c2:
        c1, c2 = c2, c1

    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        p1 = [c for c in g_dad if c not in g_mom[c1:c2]]
        sister.genomeList = p1[:c1] + g_mom[c1:c2] + p1[c1:]

        assert list_size == len(sister)

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        p2 = [c for c in g_mom if c not in g_dad[c1:c2]]
        brother.genomeList = p2[:c1] + g_dad[c1:c2] + p2[c1:]
        assert list_size == len(brother)

    return sister, brother


def G1DListCrossoverHX(genome, **kwargs):
    """
        The HX Crossover for G1DList  (half crossover)

        See more information in [Analysis of the suitability of using blind crossover operators in genetic
        algorithms for solving routing problems](https://ieeexplore.ieee.org/abstract/document/6608960).
    """

    sister = None
    brother = None
    g_mom = kwargs["mom"]
    g_dad = kwargs["dad"]
    list_size = len(g_mom)
    half_size = list_size // 2

    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        p1 = [c for c in g_dad if c not in g_mom[:half_size]]
        sister.genomeList = g_mom[:half_size] + p1

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        p1 = [c for c in g_mom if c not in g_dad[:half_size]]
        brother.genomeList = g_dad[:half_size] + p1
        assert list_size == len(brother)

    assert list_size == len(sister)

    return sister, brother


def _tpx_child(outer, order, c1, c2):
    """Keep ``outer`` outside ``[c1, c2)`` and put the cities of that segment in the order they have in ``order``."""
    segment = set(outer[c1:c2])
    return outer[:c1] + [city for city in order if city in segment] + outer[c2:]


def G1DListCrossoverTPX(genome, **kwargs):
    """ The TPX Crossover for G1DList  (two-point crossover for permutations)

    The cities outside two random cut points stay where they are in one parent; the cities between the cut points are placed in the order they have in the other parent, so every child is a valid tour.
    This is the two-point crossover for permutations of Murata, Ishibuchi and Tanaka, "Genetic algorithms for flowshop scheduling problems", Computers & Industrial Engineering 30(4), 1996.

    See more information in the
    <https://scholar.google.com/scholar?output=instlink&q=info:7d_ZB2LqT3QJ:scholar.google.com/&hl=tr&as_sdt=0,5&scillfp=480710777611443790&oi=lle>
    <https://scholar.archive.org/work/yxts2ace4rcxfjugvhdjby2o3a/access/wayback/https://www.isr-publications.com/jmcs/691/download-ccgdc-a-new-crossover-operator-for-genetic-data-clustering>
    """  # noqa: E501

    sister = None
    brother = None
    g_mom = kwargs["mom"]
    g_dad = kwargs["dad"]
    list_size = len(g_mom)

    c1, c2 = rand_randint(0, list_size - 1), rand_randint(0, list_size - 1)

    while c1 == c2:
        c2 = rand_randint(0, list_size - 1)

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
    Sub-tour Recombination crossover for TSP

    <https://link.springer.com/article/10.1007/s10015-010-0866-8>
    """

    """
    Preliminary experiments revealed that the appropriate length of sub-tours
    is around sqrt(N), where N is the number of cities.
    """
    g_mom, g_dad = kwargs["mom"], kwargs["dad"]
    sub_tour_length = int(len(g_mom) ** 0.5)
    sister, brother = None, None

    # generate_genome consumes the parent lists it is given, so every child gets fresh copies
    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        sub_tours = generate_genome([], g_mom.genomeList[:], g_dad.genomeList[:], sub_tour_length)
        sister.genomeList = connect_sub_tours(sub_tours)

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        sub_tours = generate_genome([], g_dad.genomeList[:], g_mom.genomeList[:], sub_tour_length)
        brother.genomeList = connect_sub_tours(sub_tours)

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
    return sum(distance_matrix_list[tour[i - 1]][tour[i]] for i in range(len(tour)))


def G1DListCrossoverCSOX(genome, **kwargs):
    """
        The Complete Sub tour Order Crossover for Traveling Salesman Problem Solving

        Toathom, T. and Champrasert, P., ITC-CSCC 2022, pp. 904-907, <https://ieeexplore.ieee.org/abstract/document/9895081>

        Two random cut points ``r1 <= r2`` (``1 <= r1``, ``r2 <= N - 2``) split the tour into three sub-tours:
        ``[0, r1 - 1]``, ``[r1, r2]`` and ``[r2 + 1, N - 1]``. Each sub-tour gives two OX children (mom's sub-tour
        filled in dad's order and the other way round), six children in all. The two shortest are returned,
        so the genome needs ``distance_matrix_list`` (``genome.setParams``). Choosing the two shortest of the six
        is this implementation's choice; the paper's abstract only states that one operation yields six solutions.
    """
    g_mom, g_dad = kwargs["mom"], kwargs["dad"]
    g_mom_len = len(g_mom)

    distance_matrix_list = g_mom.internalParams.get("distance_matrix_list", None)
    if distance_matrix_list is None:
        raise ValueError("Distance matrix list is required for Complete Subtour Order Crossover CSOX")

    r1, r2 = rand_randint(1, g_mom_len - 2), rand_randint(1, g_mom_len - 2)
    if r1 > r2:
        r1, r2 = r2, r1

    mom_list, dad_list = g_mom.genomeList, g_dad.genomeList
    children = []
    for pos1, pos2 in ((r1, r2), (0, r1 - 1), (r2 + 1, g_mom_len - 1)):
        children.append(_ox_child(mom_list, dad_list, pos1, pos2))
        children.append(_ox_child(dad_list, mom_list, pos1, pos2))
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
        Novel Crossover Operator for Genetic Algorithm for Permutation Problems
        <https://citeseerx.ist.psu.edu/document?repid=rep1&type=pdf&doi=a3cba4955512230e4a8314d4bbd8b3aa5bf85b53>
    """
    sister1, brother1 = G1DListCrossoverPMX(genome, **kwargs)
    sister2, brother2 = G1DListCrossoverOX(genome, **kwargs)

    return sister1, brother2


def _uniform_order_child(keep_parent, order_parent, mask):
    """Keep ``keep_parent``'s cities where ``mask`` is 0; fill the other positions in ``order_parent``'s order."""
    kept = {city for city, bit in zip(keep_parent, mask) if bit == 0}
    fill = iter([city for city in order_parent if city not in kept])
    return [city if bit == 0 else next(fill) for city, bit in zip(keep_parent, mask)]


def G1DListCrossoverUX(genome, **kwargs):
    """
        The UX Crossover for G1DList  (uniform order-based crossover for permutations)

        A random 0/1 mask keeps one parent's cities at the positions where it is 0; the remaining cities fill the
        other positions in the order they have in the other parent, so every child is a valid tour. This is the
        order-based uniform crossover of Syswerda, "Schedule optimization using genetic algorithms", Handbook of
        Genetic Algorithms, 1991.

        Uniform crossover in genetic algorithms
        <https://www.researchgate.net/profile/Gilbert-Syswerda-3/publication/201976488_Uniform_Crossover_in_Genetic_Algorithms/links/5f84cf27299bf1b53e22ee7c/Uniform-Crossover-in-Genetic-Algorithms.pdf>

        Ccgdc: A new crossover operator for genetic data clustering
        <https://scholar.archive.org/work/yxts2ace4rcxfjugvhdjby2o3a/access/wayback/https://www.isr-publications.com/jmcs/691/download-ccgdc-a-new-crossover-operator-for-genetic-data-clustering>
    """

    g_mom, g_dad = kwargs["mom"], kwargs["dad"]
    sister, brother = None, None

    g_mom_length = len(g_mom)
    mask = [rand_randint(0, 1) for _ in range(g_mom_length)]

    if kwargs["count"] >= 1:
        sister = g_mom.clone()
        sister.resetStats()
        sister.genomeList = _uniform_order_child(g_mom.genomeList, g_dad.genomeList, mask)

    if kwargs["count"] == 2:
        brother = g_dad.clone()
        brother.resetStats()
        brother.genomeList = _uniform_order_child(g_dad.genomeList, g_mom.genomeList, mask)

    return sister, brother
