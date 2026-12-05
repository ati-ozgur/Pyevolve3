# Documentation to-do

## Incomplete references in `docs/source/references.bib`

- `epmx_ieee4666932` (EPMX, [IEEE document 4666932](https://ieeexplore.ieee.org/stamp/stamp.jsp?arnumber=4666932)): title and authors unknown; the entry has only the link and a placeholder title.
- `propmc` (PropMC, CiteSeerX PDF): authors, venue and year unknown.
- `recentcrossovers` (ResearchGate "Study of Some Recent Crossovers Effects on Speed and Accuracy of Genetic Algorithm, using Symmetric Travelling Salesman Problem"): authors, venue and year unknown.
- `syswerda1991` (OX2, POS): pages 332–349 come from Wikipedia and are not checked against the book.

## Sources still to read

- CutCrossfill (`docs/source/crossovers/cutcrossfill.qmd`): the name comes from Eiben and Smith, *Introduction to Evolutionary Computing*, 2nd edition, chapter 3 "What Is an Evolutionary Algorithm?" (eight-queens example; [book](https://link.springer.com/book/10.1007/978-3-662-44874-8), [chapter](https://doi.org/10.1007/978-3-662-44874-8_3), [slides](https://www.evolutionarycomputation.org/slides/)).
  Check whether the second segment is filled by scanning the other parent from its start (as Davis 1985 and the code do) or from after the cut point, and add their example to `tests/test_crossovers_literature.py` if there is one.
