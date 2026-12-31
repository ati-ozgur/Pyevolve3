"""Helpers for the block operators of `G1DList`; none of them draws random numbers.

A block is a group of `block_size` neighbouring genes that describe one object, e.g. the (x, y) of a sensor.
"""

import math

from .. import Consts, Util


def _block_size(genome):
    """Return the *block_size* parameter of the genome, checked against its length."""
    size = genome.getParam("block_size", Consts.CDefG1DListBlockSize)
    if size < 1:
        Util.raiseException(f"block_size must be at least 1, got {size}", ValueError)
    if len(genome) % size != 0:
        Util.raiseException(f"the genome length {len(genome)} is not a multiple of block_size {size}", ValueError)
    return size


def _block_groups(genome, block_count):
    """Return the checked *block_groups* parameter (the number of blocks of each kind, in genome order) or `None`."""
    groups = genome.getParam("block_groups")
    if groups is None:
        return None
    if any(count < 0 for count in groups) or sum(groups) != block_count:
        Util.raiseException(f"block_groups {groups} must be counts that add up to the {block_count} blocks", ValueError)
    return groups


def _group_of(block, groups):
    """Return `(first block, number of blocks)` of the group that contains the block with this index."""
    first = 0
    for count in groups:
        if block < first + count:
            break
        first += count
    return first, count


def _min_cost_assignment(costs):
    """Return for every row of a square cost matrix its column, so that the sum of the costs is minimal.

    The Hungarian method with shortest augmenting paths, cubic in the number of rows.
    Row and column 0 of the internal lists are a sentinel.
    """
    size = len(costs)
    row_potential, column_potential = [0.0] * (size + 1), [0.0] * (size + 1)
    row_of = [0] * (size + 1)  # the row assigned to every column
    for row in range(1, size + 1):
        row_of[0] = row
        column = 0
        slack = [math.inf] * (size + 1)
        previous = [0] * (size + 1)
        free = list(range(1, size + 1))
        visited = [0]
        while row_of[column] != 0:
            current = row_of[column]
            current_costs, potential = costs[current - 1], row_potential[current]
            for other in free:
                reduced = current_costs[other - 1] - potential - column_potential[other]
                if reduced < slack[other]:
                    slack[other] = reduced
                    previous[other] = column
            column = min(free, key=slack.__getitem__)
            delta = slack[column]
            for other in visited:
                row_potential[row_of[other]] += delta
                column_potential[other] -= delta
            for other in free:
                slack[other] -= delta
            free.remove(column)
            visited.append(column)
        while column != 0:
            row_of[column] = row_of[previous[column]]
            column = previous[column]

    column_of = [0] * size
    for column in range(1, size + 1):
        column_of[row_of[column] - 1] = column - 1
    return column_of


def _matched_genes(mom, dad, block_size):
    """Return dad's genes with the blocks of every group rearranged to be as close as possible to mom's blocks.

    The sum of the Euclidean distances between mom's and dad's blocks with the same index is minimal.
    Without *block_groups*, all blocks are one group.
    """
    mom_blocks, dad_blocks = ([tuple(parent[i:i + block_size]) for i in range(0, len(parent), block_size)]
                              for parent in (mom, dad))
    groups = _block_groups(mom, len(mom_blocks)) or [len(mom_blocks)]
    genes = []
    first = 0
    for count in groups:
        candidates = dad_blocks[first:first + count]
        costs = [[math.dist(block, candidate) for candidate in candidates] for block in mom_blocks[first:first + count]]
        for column in _min_cost_assignment(costs):
            genes.extend(candidates[column])
        first += count
    return genes


def _gene_values(name, value, count, count_name="block_size"):
    """Return a parameter as a list with one value per gene of a block; a single number counts for every gene.

    `count` is the number of values, and `count_name` what the error message calls it.
    """
    if not isinstance(value, (list, tuple)):
        return [value] * count
    if len(value) != count:
        Util.raiseException(f"{name} has {len(value)} values, but {count_name} is {count}", ValueError)
    return list(value)


def _clip(value, low, high):
    """Set a value outside the limits to the nearest limit."""
    return min(high, max(low, value))


def _reflect(value, low, high):
    """Mirror a value outside the limits back inside, as often as needed: with limits 0 and 1, 1.2 becomes 0.8."""
    if low <= value <= high:
        return value
    width = high - low
    if width <= 0:
        return low
    if math.isinf(width):
        return 2 * low - value if value < low else 2 * high - value
    offset = (value - low) % (2 * width)
    # the clip only removes rounding errors
    return _clip(low + min(offset, 2 * width - offset), low, high)


_RANGE_MODES = {"clip": _clip, "reflect": _reflect}


def _range_function(genome):
    """Return the function `(value, low, high)` of the genome's *range_mode*, which keeps a value inside the limits."""
    mode = genome.getParam("range_mode", Consts.CDefG1DListRangeMode)
    if mode not in _RANGE_MODES:
        Util.raiseException(f"range_mode must be one of {sorted(_RANGE_MODES)}, got {mode!r}", ValueError)
    return _RANGE_MODES[mode]
