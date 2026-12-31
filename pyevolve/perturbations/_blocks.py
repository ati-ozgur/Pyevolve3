"""Helpers for the block operators of `G1DList`; none of them draws random numbers.

A block is a group of `block_size` neighbouring genes that describe one object, e.g. the (x, y) of a sensor.
"""

from .. import Consts, Util


def _block_size(genome):
    """Return the *block_size* parameter of the genome, checked against its length."""
    size = genome.getParam("block_size", Consts.CDefG1DListBlockSize)
    if size < 1:
        Util.raiseException(f"block_size must be at least 1, got {size}", ValueError)
    if len(genome) % size != 0:
        Util.raiseException(f"the genome length {len(genome)} is not a multiple of block_size {size}", ValueError)
    return size
