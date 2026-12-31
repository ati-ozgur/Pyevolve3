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


def _gene_values(name, value, block_size):
    """Return a parameter as a list with one value per gene of a block; a single number counts for every gene."""
    if not isinstance(value, (list, tuple)):
        return [value] * block_size
    if len(value) != block_size:
        Util.raiseException(f"{name} has {len(value)} values, but block_size is {block_size}", ValueError)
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
