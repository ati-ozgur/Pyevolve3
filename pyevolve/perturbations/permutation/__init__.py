"""Permutation crossovers and mutators for G1DList, for the TSP and related routing problems.

One module per family: `order` (OX, OX2, OX6, POS, MPX, HX, TPX, cut and crossfill, PPX, UPPX, PBX), `mapping` (PMX, EPMX, UPMX, PropMC), `cycle` (CX, CX1, ICX, CX2), `edge` (ERX), `assembly` (EAX), `partition` (GPX2), `greedy` (GX, IGX, UHX, SCX, DPX) and `subtour` (SRX, CSOX, CSRX, GSX); the mutators are in `mutation` (EM, ISM, DM, SIM, IVM, SM).
Every crossover and mutator is re-exported here, so ``from pyevolve.perturbations.permutation import G1DListCrossoverPMX`` works.
To mock an operator's random draws, patch the ``rand_*`` names of its module, e.g. ``pyevolve.perturbations.permutation.order.rand_randint``.

A crossover reads the parents' tours from ``genomeList`` and returns ``(sister, brother)``, clones of the parents whose ``genomeList`` holds the child tour:

    g_mom.genomeList = [27, 30, 36, 50, 39, 6, 24, 9, 13, 43, 10, 20, 29, 22, 40, 7, 33, 1, 34, 28, 31, 26, 16, 25, 12, 8,
                        45, 4, 2, 49, 0, 44, 17, 41, 32, 21, 48, 19, 37, 35, 42, 47, 15, 46, 3, 23, 11, 38, 14, 5, 18]
    sister = g_mom.clone()
    sister.genomeList = [22, 40, 7, 31, 26, 16, 45, 2, 49, 44, 47, 15, 3, 23, 19, 48, 14, 8, 5, 1, 27, 29, 11, 4, 21, 9,
                         18, 24, 34, 25, 42, 39, 38, 37, 33, 10, 30, 17, 46, 6, 28, 36, 43, 12, 41, 32, 35, 13, 0, 50, 20]
"""  # noqa: E501

from .assembly import EAX_DEFAULT_CHILDREN, G1DListCrossoverEAX
from .cycle import G1DListCrossoverCX1, G1DListCrossoverCX2, G1DListCrossoverCycle, G1DListCrossoverICX
from .edge import G1DListCrossoverEdge
from .greedy import (
    G1DListCrossoverDPX,
    G1DListCrossoverGreedy,
    G1DListCrossoverIGX,
    G1DListCrossoverSequentialConstructive,
    G1DListCrossoverUHX,
)
from .mapping import (
    UPMX_DEFAULT_U,
    G1DListCrossoverEPMX,
    G1DListCrossoverPMX,
    G1DListCrossoverPropMC,
    G1DListCrossoverUPMX,
)
from .order import (
    UPPX_DEFAULT_U,
    G1DListCrossoverCutCrossfill,
    G1DListCrossoverHX,
    G1DListCrossoverMPX,
    G1DListCrossoverOX,
    G1DListCrossoverOX2,
    G1DListCrossoverOX6,
    G1DListCrossoverPBX,
    G1DListCrossoverPOS,
    G1DListCrossoverPPX,
    G1DListCrossoverTPX,
    G1DListCrossoverUPPX,
)
from .mutation import (
    G1DListMutatorDisplacement,
    G1DListMutatorExchange,
    G1DListMutatorInsertion,
    G1DListMutatorInversion,
    G1DListMutatorScramble,
    G1DListMutatorSimpleInversion,
)
from .partition import GPX2_DEFAULT_FUSIONS, GPX2_DEFAULT_SCANS, G1DListCrossoverGPX2
from .subtour import GSX_VERSIONS, G1DListCrossoverCSOX, G1DListCrossoverCSRX, G1DListCrossoverGSX, G1DListCrossoverSRX

__all__ = [
    "UPMX_DEFAULT_U",
    "UPPX_DEFAULT_U",
    "GSX_VERSIONS",
    "EAX_DEFAULT_CHILDREN",
    "GPX2_DEFAULT_FUSIONS",
    "GPX2_DEFAULT_SCANS",
    "G1DListCrossoverCSOX",
    "G1DListCrossoverCSRX",
    "G1DListCrossoverCX1",
    "G1DListCrossoverCX2",
    "G1DListCrossoverCutCrossfill",
    "G1DListCrossoverCycle",
    "G1DListCrossoverDPX",
    "G1DListCrossoverEAX",
    "G1DListCrossoverEPMX",
    "G1DListCrossoverEdge",
    "G1DListCrossoverGPX2",
    "G1DListCrossoverGSX",
    "G1DListCrossoverGreedy",
    "G1DListCrossoverHX",
    "G1DListCrossoverICX",
    "G1DListCrossoverIGX",
    "G1DListCrossoverMPX",
    "G1DListCrossoverOX",
    "G1DListCrossoverOX2",
    "G1DListCrossoverOX6",
    "G1DListCrossoverPBX",
    "G1DListCrossoverPMX",
    "G1DListCrossoverPOS",
    "G1DListCrossoverPPX",
    "G1DListCrossoverPropMC",
    "G1DListCrossoverSRX",
    "G1DListCrossoverSequentialConstructive",
    "G1DListCrossoverTPX",
    "G1DListCrossoverUHX",
    "G1DListCrossoverUPMX",
    "G1DListCrossoverUPPX",
    "G1DListMutatorDisplacement",
    "G1DListMutatorExchange",
    "G1DListMutatorInsertion",
    "G1DListMutatorInversion",
    "G1DListMutatorScramble",
    "G1DListMutatorSimpleInversion",
]
