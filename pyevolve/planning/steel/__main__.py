"""``python -m pyevolve.planning.steel``: convert steel slab CSV files into TSPLIB ``.tsp`` files.

``python -m pyevolve.planning.steel download DATASET`` downloads an external dataset instead (:mod:`~pyevolve.planning.steel.external`).
"""  # noqa: E501

import sys

if sys.argv[1:2] == ["download"]:
    from pyevolve.planning.steel.external import main

    main(sys.argv[2:])
else:
    from pyevolve.planning.steel.tsp import main

    main()
