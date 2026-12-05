# Documentation to-do

## Incomplete references in `docs/source/references.bib`

- `propmc` (PropMC, CiteSeerX PDF): authors, venue and year unknown.
- `recentcrossovers` (ResearchGate "Study of Some Recent Crossovers Effects on Speed and Accuracy of Genetic Algorithm, using Symmetric Travelling Salesman Problem"): authors, venue and year unknown.
- `syswerda1991` (OX2, POS): pages 332–349 come from Wikipedia and are not checked against the book.

## Sources still to read

- CutCrossfill (`docs/source/crossovers/cutcrossfill.qmd`): the name comes from Eiben and Smith, *Introduction to Evolutionary Computing*, 2nd edition, chapter 3 "What Is an Evolutionary Algorithm?" (eight-queens example; [book](https://link.springer.com/book/10.1007/978-3-662-44874-8), [chapter](https://doi.org/10.1007/978-3-662-44874-8_3), [slides](https://www.evolutionarycomputation.org/slides/)).
  Check whether the second segment is filled by scanning the other parent from its start (as Davis 1985 and the code do) or from after the cut point, and add their example to `tests/test_crossovers_literature.py` if there is one.
- PropMC (`docs/source/crossovers/propmc.md`, `G1DListCrossoverPropMC`): the cited paper, "Novel Crossover Operator for Genetic Algorithm for Permutation Problems", could not be found (the [CiteSeerX link](https://citeseerx.ist.psu.edu/document?repid=rep1&type=pdf&doi=a3cba4955512230e4a8314d4bbd8b3aa5bf85b53) returns 404, and a search for the title finds nothing).
  Find the paper (authors, venue, year), check whether returning PMX's sister and OX's brother, each with its own cut points, is the published operator, then review the page as the other crossovers were (diagram and `.qmd`, references, a literature test).
