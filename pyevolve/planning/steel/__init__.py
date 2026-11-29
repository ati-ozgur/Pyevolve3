"""Steel slab sequencing: datasets, transition costs, TSPLIB conversion and GA sequencing tools.

- :mod:`~pyevolve.planning.steel.slabs`: reading slab CSV files, the bundled datasets, grouping slabs into orders
- :mod:`~pyevolve.planning.steel.costs`: transition costs ``cost(from_slab, to_slab)``, including the penalty
  tables of Kosiba, Wright & Cobbs (1992)
- :mod:`~pyevolve.planning.steel.tsp`: conversion into TSPLIB ``.tsp`` files (also ``python -m
  pyevolve.planning.steel``)
- :mod:`~pyevolve.planning.steel.sequencing`: GA evaluators, rolling campaigns with the coffin shape and
  operators for slab permutations

Every public name is re-exported here, e.g. ``from pyevolve.planning.steel import SlabCampaignModel``.
"""

from pyevolve.planning.steel import costs, sequencing, slabs, tsp
from pyevolve.planning.steel.costs import *  # noqa: F403
from pyevolve.planning.steel.sequencing import *  # noqa: F403
from pyevolve.planning.steel.slabs import *  # noqa: F403
from pyevolve.planning.steel.tsp import *  # noqa: F403

__all__ = slabs.__all__ + costs.__all__ + tsp.__all__ + sequencing.__all__
