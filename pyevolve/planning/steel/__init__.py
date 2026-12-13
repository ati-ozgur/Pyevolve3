"""Steel slab sequencing: datasets, transition costs, TSPLIB conversion and GA sequencing tools.

- :mod:`~pyevolve.planning.steel.slabs`: reading slab CSV files, the bundled datasets, grouping slabs into orders
- :mod:`~pyevolve.planning.steel.generator`: synthetic backlog generator (random orders split into slabs, also the ``pyevolve_steel_generate`` command)
- :mod:`~pyevolve.planning.steel.costs`: transition costs ``cost(from_slab, to_slab)``, including the penalty tables of Kosiba, Wright & Cobbs (1992)
- :mod:`~pyevolve.planning.steel.tsp`: conversion into TSPLIB ``.tsp`` files (also ``python -m pyevolve.planning.steel``)
- :mod:`~pyevolve.planning.steel.sequencing`: GA evaluators, rolling campaigns with the coffin shape and operators for slab permutations
- :mod:`~pyevolve.planning.steel.plot`: coffin-shape figures of the campaigns of a sequence (needs matplotlib, imported only when drawing)
- :mod:`~pyevolve.planning.steel.external`: external datasets (Torres et al. 2024), downloaded from their authors' repositories with checked SHA-256, never shipped; converted into slabs with a ``grade`` label (also ``python -m pyevolve.planning.steel download torres2024``)

Every public name is re-exported here, e.g. ``from pyevolve.planning.steel import SlabCampaignModel``.
"""  # noqa: E501

from pyevolve.planning.steel import costs, external, generator, plot, sequencing, slabs, tsp
from pyevolve.planning.steel.costs import *  # noqa: F403
from pyevolve.planning.steel.external import *  # noqa: F403
from pyevolve.planning.steel.generator import *  # noqa: F403
from pyevolve.planning.steel.plot import *  # noqa: F403
from pyevolve.planning.steel.sequencing import *  # noqa: F403
from pyevolve.planning.steel.slabs import *  # noqa: F403
from pyevolve.planning.steel.tsp import *  # noqa: F403

__all__ = (slabs.__all__ + generator.__all__ + costs.__all__ + tsp.__all__ + sequencing.__all__ + plot.__all__
           + external.__all__)
