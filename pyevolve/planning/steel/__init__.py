"""Steel slab sequencing: datasets, transition costs, TSPLIB conversion and GA sequencing tools.

- :mod:`~pyevolve.planning.steel.slabs`: reading slab CSV files, the bundled datasets, grouping slabs into orders
- :mod:`~pyevolve.planning.steel.generator`: synthetic backlog generator (random orders split into slabs, also
  ``python -m pyevolve.planning.steel.generate``)
- :mod:`~pyevolve.planning.steel.costs`: transition costs ``cost(from_slab, to_slab)``, including the penalty
  tables of Kosiba, Wright & Cobbs (1992)
- :mod:`~pyevolve.planning.steel.tsp`: conversion into TSPLIB ``.tsp`` files (also ``python -m
  pyevolve.planning.steel``)
- :mod:`~pyevolve.planning.steel.sequencing`: GA evaluators, rolling campaigns with the coffin shape and
  operators for slab permutations
- :mod:`~pyevolve.planning.steel.plot`: coffin-shape figures of the campaigns of a sequence (needs matplotlib,
  imported only when drawing)

Every public name is re-exported here, e.g. ``from pyevolve.planning.steel import SlabCampaignModel``.
"""

from pyevolve.planning.steel import costs, generator, plot, sequencing, slabs, tsp
from pyevolve.planning.steel.costs import *  # noqa: F403
from pyevolve.planning.steel.generator import *  # noqa: F403
from pyevolve.planning.steel.plot import *  # noqa: F403
from pyevolve.planning.steel.sequencing import *  # noqa: F403
from pyevolve.planning.steel.slabs import *  # noqa: F403
from pyevolve.planning.steel.tsp import *  # noqa: F403

__all__ = slabs.__all__ + generator.__all__ + costs.__all__ + tsp.__all__ + sequencing.__all__ + plot.__all__
