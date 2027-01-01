from random import randint as rand_randint
from random import random as rand_random
from random import uniform as rand_uniform
import math
from .. import Util
from ._blocks import _block_groups, _block_size, _gene_values, _matched_genes


# 1D List


def G1DListCrossoverSinglePoint(genome, **args):
    """
        The crossover of G1DList, Single Point

        ::: {.callout-warning}
        You can't use this crossover method for lists with just one element.
        :::
    """
    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]

    if len(gMom) == 1:
        Util.raiseException("The 1D List have one element, can't use the Single Point Crossover method !", TypeError)

    cut = rand_randint(1, len(gMom) - 1)

    if args["count"] >= 1:
        sister = gMom.clone()
        sister.resetStats()
        sister[cut:] = gDad[cut:]

    if args["count"] == 2:
        brother = gDad.clone()
        brother.resetStats()
        brother[cut:] = gMom[cut:]

    return (sister, brother)


def G1DListCrossoverTwoPoint(genome, **args):
    """
        The G1DList crossover, Two Point

        ::: {.callout-warning}
        You can't use this crossover method for lists with just one element.
        :::
    """
    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]

    if len(gMom) == 1:
        Util.raiseException("The 1D List have one element, can't use the Two Point Crossover method !", TypeError)

    cuts = [rand_randint(1, len(gMom) - 1), rand_randint(1, len(gMom) - 1)]

    if cuts[0] > cuts[1]:
        Util.listSwapElement(cuts, 0, 1)

    if args["count"] >= 1:
        sister = gMom.clone()
        sister.resetStats()
        sister[cuts[0]:cuts[1]] = gDad[cuts[0]:cuts[1]]

    if args["count"] == 2:
        brother = gDad.clone()
        brother.resetStats()
        brother[cuts[0]:cuts[1]] = gMom[cuts[0]:cuts[1]]

    return (sister, brother)


def G1DListCrossoverUniform(genome, **args):
    """ The G1DList Uniform Crossover

    Each gene has a 50% chance of being swapped between mom and dad

    """
    from .. import Consts
    sister = None
    brother = None
    gMom = args["mom"]
    gDad = args["dad"]

    sister = gMom.clone()
    brother = gDad.clone()
    sister.resetStats()
    brother.resetStats()

    for i in range(len(gMom)):
        if Util.randomFlipCoin(Consts.CDefG1DListCrossUniformProb):
            temp = sister[i]
            sister[i] = brother[i]
            brother[i] = temp

    return (sister, brother)


def G1DListCrossoverUniformBlock(genome, **args):
    """ The G1DList uniform crossover for blocks of genes

    A block is a group of *block_size* neighbouring genes that describe one object, e.g. `x1, y1, x2, y2, ...` with *block_size* 2.
    Each block has a 50% chance (`Consts.CDefG1DListCrossUniformProb`) of being swapped between mom and dad, always as a whole, so a child never gets the x of one parent and the y of the other.

    The blocks are matched by their index: block 5 of mom is swapped with block 5 of dad.
    With *block_size* 1 it makes the same random draws and the same children as `G1DListCrossoverUniform`, except that `count=1` gives only the sister.
    The parents are not changed.

    Genome parameter, optional:

    - *block_size*: number of genes in a block (default `Consts.CDefG1DListBlockSize`, 1); `ValueError` if it is below 1 or the genome length is not a multiple of it

    ::: {.callout-note title="Added in version 0.10"}
    The *G1DListCrossoverUniformBlock* crossover.
    :::
    """  # noqa: E501
    from .. import Consts
    gMom = args["mom"]
    gDad = args["dad"]
    block_size = _block_size(gMom)

    sister = gMom.clone()
    sister.resetStats()
    brother = None
    if args["count"] == 2:
        brother = gDad.clone()
        brother.resetStats()

    for start in range(0, len(gMom), block_size):
        if Util.randomFlipCoin(Consts.CDefG1DListCrossUniformProb):
            block = slice(start, start + block_size)
            sister[block] = gDad[block]
            if brother is not None:
                brother[block] = gMom[block]

    return (sister, brother)


def G1DListCrossoverMatchedBlock(genome, **args):
    """ A G1DList crossover that matches the interchangeable blocks of the parents before another crossover

    A block is a group of *block_size* neighbouring genes that describe one object, e.g. `x1, y1, x2, y2, ...` with *block_size* 2.
    If objects of one kind are interchangeable, their order in the genome has no meaning: object 5 of mom and object 5 of dad can be in opposite corners of a map, although dad has another object right next to mom's.

    This crossover first rearranges a copy of dad: the blocks change places so that the sum of the Euclidean distances to mom's blocks with the same index is minimal.
    That is still the same solution.
    Then it calls the crossover *matched_crossover* with mom and the rearranged dad.
    The matching is exact (Hungarian method, cubic in the number of blocks of a kind) and draws no random numbers.
    The parents are not changed.

    The method is the normalization "MINDIST" of Yoon and Kim (2013), [doi 10.1109/TCYB.2013.2250955](https://doi.org/10.1109/TCYB.2013.2250955), who used it with BLX-0.5 to place sensors.

    Genome parameters, all optional:

    - *block_size*: number of genes in a block (default `Consts.CDefG1DListBlockSize`, 1)
    - *block_groups*: number of blocks of each kind, in genome order, e.g. `[75, 100]`; only blocks of one kind change places (default: all blocks are of one kind)
    - *matched_crossover*: the crossover function to call after the matching (default `G1DListCrossoverUniformBlock`)

    It raises `ValueError` if *block_size* does not divide the genome length or *block_groups* does not add up to the number of blocks.

    ::: {.callout-warning}
    Do not use it if the order of the blocks matters in your problem.
    All genes of a block count in the distance, so they should have similar scales.
    :::

    ::: {.callout-note title="Added in version 0.10"}
    The *G1DListCrossoverMatchedBlock* crossover.
    :::
    """  # noqa: E501
    gMom = args["mom"]
    gDad = args["dad"]
    crossover = gMom.getParam("matched_crossover", G1DListCrossoverUniformBlock)

    matched_dad = gDad.clone()
    matched_dad[:] = _matched_genes(gMom, gDad, _block_size(gMom))
    return crossover(genome, **{**args, "dad": matched_dad})


def G1DListCrossoverRegion(genome, **args):
    """ A G1DList crossover that exchanges the blocks on one side of a random line on the map

    A block is a group of *block_size* neighbouring genes that describe one object, and its first two genes are the coordinates of the object on a map, e.g. `x1, y1, x2, y2, ...` with *block_size* 2.
    The crossover chooses the blocks by their place and not by their index, so it is for objects whose order in the genome has no meaning.

    A random point in the range of the coordinates and a random angle, the direction of the line's normal, define a line.
    The sister gets mom's blocks on one side of it and dad's on the other, the brother gets the rest.
    Every kind of block (*block_groups*) keeps its number: for each kind with `n` blocks, the sister gets the `n` best of the `2 n` blocks of both parents, scored by the signed distance to the line for mom's blocks and by minus this distance for dad's.
    So only blocks near the line are added or left out if the numbers do not fit.
    In a child, mom's blocks come before dad's in every group, each in their old order.

    It is the cut and splice crossover of Deaven and Ho (1995, Physical Review Letters 75:288, [arXiv](https://arxiv.org/abs/mtrl-th/9506004)) for clusters of atoms, in two dimensions, for each kind of block and with both children; taking the `n` best is the same as their shift of the parents in opposite directions.
    Drezner et al. (2015), [doi 10.1016/j.cor.2014.05.010](https://doi.org/10.1016/j.cor.2014.05.010), use a similar crossover to place facilities.
    The parents are not changed.

    Genome parameters; those marked with * are one number or a list with one value per gene of the block:

    - *block_size*: number of genes in a block, at least 2 (required, since the default is 1)
    - *block_groups*: number of blocks of each kind, in genome order, e.g. `[75, 100]` (default: all blocks are of one kind)
    - *rangemin* *, *rangemax* *: limits of the genes, for the random point (default `Consts.CDefRangeMin`, `Consts.CDefRangeMax`)

    It raises `ValueError` if *block_size* is below 2 or does not divide the genome length, *block_groups* does not add up to the number of blocks or a list has not *block_size* values.

    ::: {.callout-note title="Added in version 0.10"}
    The *G1DListCrossoverRegion* crossover.
    :::
    """  # noqa: E501
    from .. import Consts
    gMom = args["mom"]
    gDad = args["dad"]
    block_size = _block_size(gMom)
    if block_size < 2:
        Util.raiseException("G1DListCrossoverRegion needs a block_size of at least 2: the first two genes of a block "
                            "are its coordinates", ValueError)
    block_count = len(gMom) // block_size
    groups = _block_groups(gMom, block_count) or [block_count]
    lows = _gene_values("rangemin", gMom.getParam("rangemin", Consts.CDefRangeMin), block_size)
    highs = _gene_values("rangemax", gMom.getParam("rangemax", Consts.CDefRangeMax), block_size)

    point_x, point_y = rand_uniform(lows[0], highs[0]), rand_uniform(lows[1], highs[1])
    angle = rand_uniform(0.0, 2.0 * math.pi)
    normal_x, normal_y = math.cos(angle), math.sin(angle)

    sister_genes, brother_genes = [], []
    first = 0
    for count in groups:
        blocks, scores = [], []
        for parent, sign in ((gMom, 1.0), (gDad, -1.0)):
            for start in range(first * block_size, (first + count) * block_size, block_size):
                block = parent[start:start + block_size]
                blocks.append(block)
                scores.append(sign * ((block[0] - point_x) * normal_x + (block[1] - point_y) * normal_y))
        # the sort is stable: ties go to the block that comes first, mom's before dad's
        chosen = set(sorted(range(2 * count), key=lambda index: -scores[index])[:count])
        for index, block in enumerate(blocks):
            (sister_genes if index in chosen else brother_genes).extend(block)
        first += count

    children = [None, None]
    for index, (parent, genes) in enumerate(((gMom, sister_genes), (gDad, brother_genes))[:args["count"]]):
        children[index] = parent.clone()
        children[index].resetStats()
        children[index][:] = genes
    return tuple(children)


def _sbx_settings(genome):
    """The distribution index and the probability per gene of SBX, checked"""
    from .. import Consts
    eta = genome.getParam("sbx_eta", Consts.CDefG1DListSBXEtac)
    # Deb and Agrawal (1995): "in the case of single-variable functions [...] the SBX is performed with probability 1.0"
    gene_rate = genome.getParam("sbx_gene_rate", Consts.CDefG1DListSBXGeneRate if len(genome) > 1 else 1.0)
    if eta < 0:
        Util.raiseException(f"sbx_eta must be 0 or larger, not {eta}", ValueError)
    if not 0 <= gene_rate <= 1:
        Util.raiseException(f"sbx_gene_rate must be between 0 and 1, not {gene_rate}", ValueError)
    return eta, gene_rate


def G1DListCrossoverRealSBX(genome, **args):  # noqa: C901, PLR0912
    """
        The G1DList simulated binary crossover (SBX), for real values

        It is the crossover of Deb and Agrawal (1995), [Simulated Binary Crossover for Continuous Search Space](https://www.complex-systems.com/abstracts/v09_i02_a02/), with the limits *rangemin* and *rangemax* as in NSGA-II.
        Each gene is crossed with the probability *sbx_gene_rate*, and otherwise the sister keeps the gene of mom and the brother the gene of dad.
        The two new values of a crossed gene lie near the values of the two parents, with the same distance to their middle if no limit is near.

        Genome parameters, all optional:

        - *sbx_gene_rate*: the probability per gene (default `Consts.CDefG1DListSBXGeneRate`, 0.5 as in the paper; a genome with one gene is always crossed, also as in the paper)
        - *sbx_eta*: the distribution index, 0 or larger (default `Consts.CDefG1DListSBXEtac`, 10); a larger one keeps the children closer to the parents
        - *rangemin*, *rangemax*: the limits of the genes

        ::: {.callout-warning}
        This crossover method is Data Type Dependent, which means that
        must be used for 1D genome of real values.
        :::

        ::: {.callout-warning title="Changed in version 0.10 (changes results)"}
        Up to version 0.9 every gene was crossed, so the children were further from their parents.
        `genome.setParams(sbx_gene_rate=1.0)` gives the old children with the old random draws.
        The parameters *sbx_gene_rate* and *sbx_eta* are new.
        :::

        ::: {.callout-note title="Changed in version 0.9"}
        Up to version 0.8 it swapped the genes of the parents in place where `mom[i] > dad[i]`, so the selected individuals of the current population had other genes than their scores.
        The parents are now left unchanged; the children and the random draws of one call are the same as before, but the runs of a GA that uses this crossover are not.
        :::
    """  # noqa: E501
    from .. import Consts

    EPS = Consts.CDefG1DListSBXEPS

    gMom = args["mom"]
    gDad = args["dad"]
    eta_c, gene_rate = _sbx_settings(gMom)

    # Get the variable bounds ('gDad' could have been used; but I love Mom:-))
    lb = gMom.getParam("rangemin", Consts.CDefRangeMin)
    ub = gMom.getParam("rangemax", Consts.CDefRangeMax)

    sister = gMom.clone()
    brother = gDad.clone()

    sister.resetStats()
    brother.resetStats()

    for i in range(0, len(gMom)):
        # a rate of 1 draws no random number, so it repeats the runs of version 0.9
        if math.fabs(gMom[i] - gDad[i]) > EPS and (gene_rate >= 1 or rand_random() < gene_rate):
            # The smaller and the larger of the two genes.
            # Local copies: the parents are individuals of the current population and must not change.
            low, high = sorted((gMom[i], gDad[i]))

            # random number betwn. 0 & 1
            u = rand_random()

            beta = 1.0 + 2 * (low - lb) / (1.0 * (high - low))
            alpha = 2.0 - beta ** (-(eta_c + 1.0))

            if u <= (1.0 / alpha):
                beta_q = (u * alpha) ** (1.0 / ((eta_c + 1.0) * 1.0))
            else:
                beta_q = (1.0 / (2.0 - u * alpha)) ** (1.0 / (1.0 * (eta_c + 1.0)))

            brother[i] = 0.5 * ((low + high) - beta_q * (high - low))

            beta = 1.0 + 2.0 * (ub - high) / (1.0 * (high - low))
            alpha = 2.0 - beta ** (-(eta_c + 1.0))

            if u <= (1.0 / alpha):
                beta_q = (u * alpha) ** (1.0 / ((eta_c + 1) * 1.0))
            else:
                beta_q = (1.0 / (2.0 - u * alpha)) ** (1.0 / (1.0 * (eta_c + 1.0)))

            sister[i] = 0.5 * ((low + high) + beta_q * (high - low))

            if brother[i] > ub:
                brother[i] = ub
            if brother[i] < lb:
                brother[i] = lb

            if sister[i] > ub:
                sister[i] = ub
            if sister[i] < lb:
                sister[i] = lb

            if rand_random() > 0.5:
                # Swap
                temp = sister[i]
                sister[i] = brother[i]
                brother[i] = temp
        else:
            sister[i] = gMom[i]
            brother[i] = gDad[i]

    return (sister, brother)


def G1DListCrossoverRealArithmetic(genome, **args):
    """ The G1DList whole arithmetic crossover, for real values

    Each child is `w * mom + (1 - w) * dad`, gene by gene, with one weight `w` drawn from U(0, 1) for all genes of that child.
    Every child draws its own `w`, the sister first, so each child lies on the line segment between its parents.
    With `count=1` only the sister is made and only one `w` is drawn.

    The children stay between their parents, so they need no clipping to *rangemin* and *rangemax*.
    The parents are not changed.

    ::: {.callout-warning}
    This crossover method is Data Type Dependent, which means that must be used for 1D genome of real values.
    :::

    ::: {.callout-note title="Added in version 0.9"}
    The *G1DListCrossoverRealArithmetic* crossover.
    :::
    """  # noqa: E501
    gMom = args["mom"]
    gDad = args["dad"]

    children = [None, None]
    for index, parent in enumerate((gMom, gDad)[:args["count"]]):
        child = parent.clone()
        child.resetStats()
        w = rand_random()
        child[:] = [w * m + (1.0 - w) * d for m, d in zip(gMom, gDad)]
        children[index] = child

    return tuple(children)
