# New mutations to-do

Permutation mutations from the literature that Pyevolve3 does not implement yet, and checks of the ones it has.
For each one, follow the usual process: get the original paper (ask for the PDF if it cannot be downloaded), implement it as the paper describes in `pyevolve/perturbations/permutation/mutation.py` with module-level `rand_*` imports so tests can mock them, re-export it from `pyevolve/perturbations/permutation/__init__.py`, add it to `PERMUTATION_MUTATORS` in `pyevolve/planning/tsp_helper.py`, and add tests for the paper's worked examples.

## Larrañaga et al. (1999): what is left

The six permutation mutators (EM, ISM, DM, SIM, IVM, SM) carry the names of the review of Larrañaga, Kuijpers, Murga, Inza and Dizdarevic, "Genetic algorithms for the travelling salesman problem: a review of representations and operators", *Artificial Intelligence Review* 13(2), 129-170, 1999 (`larranaga1999` in `docs/source/references.bib`, doi [10.1023/A:1006529012972](https://doi.org/10.1023/A:1006529012972)), but they were matched to it from the operator names only.

- [ ] Get the PDF of the paper (ask the user for it, e.g. a Google Drive link, if it cannot be downloaded).
- [ ] Check every mutator against the paper's definition, e.g. whether DM and IVM may put the segment back where it was and how the segment is chosen.
- [ ] Reproduce the paper's worked examples on `docs/source/permutation_mutations.qmd` and add a test for each in `tests/test_crossovers_literature.py`.

## From Chips-n-Salsa (Cicirello)

The permutation mutations of Cicirello's Java library Chips-n-Salsa (package `org.cicirello.search.operators.permutations`, <https://chips-n-salsa.cicirello.org/>; the crossovers of the same package are all implemented, see `todo-new-crossovers.md`).
The matches below were made from the class names and one-line summaries only (December 2026), not from the papers or the Java source.

### Already implemented, to check against their definitions

- **SwapMutation**: `G1DListMutatorExchange`.
- **InsertionMutation**: `G1DListMutatorInsertion`.
- **ReversalMutation**: `G1DListMutatorSimpleInversion`.
- **ScrambleMutation**: `G1DListMutatorScramble`.
- **BlockMoveMutation**: probably `G1DListMutatorDisplacement`.
  Ours can pick an empty block or put the block back where it was, so it sometimes changes nothing; check what the library does.

`G1DListMutatorInversion` (move a block and reverse it) has no counterpart in the library.

### Not implemented

- **CycleMutation**, Cycle(kmax), and **CycleAlphaMutation**, Cycle(α): cycle mutation, which induces a random permutation cycle; Cicirello, "Cycle Mutation: Evolving Permutations via Cycle Induction", *Applied Sciences* 12(11), 5506, 2022.
  Suggested first, with block interchange and uniform scramble: they are the furthest from what Pyevolve3 has.
- **BlockInterchangeMutation**: swaps two random non-overlapping blocks.
- **UniformScrambleMutation**: scrambles a random set of positions that need not be next to each other.
- **AdjacentSwapMutation**: swaps two neighbouring elements.
- **RotationMutation**: a random circular rotation of the whole permutation.
- **TwoChangeMutation**: the classic 2-change (2-opt move) as a mutation; close to `G1DListMutatorSimpleInversion`, but it always changes two edges of the cyclic tour.
- **ThreeOptMutation**: the classic 3-opt neighbourhood as a mutation.
- **Window-limited versions** of swap, insertion, reversal, scramble and block move (`WindowLimitedSwapMutation`, `WindowLimitedInsertionMutation`, `WindowLimitedReversalMutation`, `WindowLimitedScrambleMutation`, `WindowLimitedBlockMoveMutation`): the positions they change must lie within a window; Cicirello, "On the effects of window-limits on the distance profiles of permutation neighborhood operators", BICT 2014, 28-35.
  These would be a window parameter of the existing mutators rather than new ones.

### Not needed

- **UndoableScrambleMutation**, **UndoableUniformScrambleMutation** and **WindowLimitedUndoableScrambleMutation**: the same mutations with an undo, for simulated annealing in that library.
- **PermutationInitializer**: random initial permutations, which `pyevolve/initializations/InitializationPermutations.py` already gives.

## Distance-aware mutators

None of the permutation mutators uses distances yet.
Like the distance-aware crossovers, these would read `distance_matrix_list` from the genome and raise `ValueError` without it.
They are a step towards the 2-opt and Or-opt local search of `todo.md`.

- **Heuristic mutation**, from Vahdati, Yaghoubi, Poostchi and Naghibi (2009, `vahdati2009` in `docs/source/references.bib`, doi [10.1109/SoCPaR.2009.33](https://doi.org/10.1109/SoCPaR.2009.33); the PDF is with the user): choose a random city c, find the city nearest to c, and reverse the cities from c to that city, clockwise.
  The paper gives no worked example.
- **Greedy 2-opt**: the best of k random reversals (2-opt moves); the random 2-opt move alone is `TwoChangeMutation` above.
- **Or-opt move**: move a segment of one to three cities to the position where it costs least.
- **Double-bridge**: the 4-opt move that iterated local search uses as its kick, which sequential 2-opt and 3-opt moves do not easily undo.
- **Greedy insertion**: remove a city and insert it where it costs least.

## Other sources

- **Linear mutation**, from Sharma, Chaudhary, Rathour and Mishra (2024): listed in `todo-new-crossovers.md`, where the survey puts it.
