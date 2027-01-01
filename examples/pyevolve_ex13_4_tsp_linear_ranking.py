"""The travelling salesman problem with random cities, and with a selector that we choose.

**What to look for.**

- A `problem_name` with the word "random" makes random cities instead of loading an instance, so no optimum is known.
- `selection_method` takes any selector, here `SelectorLinearRanking`.
  It looks only at the rank of an individual and not at its score (lesson 6.1).
- The program draws the tour into the folder `tsp_img`.

Replace the selector by `SelectorTournament` from `pyevolve.selections.Selectors`, and compare several seeds (`random_seed`), not only one run.
"""  # noqa: E501
from pyevolve.planning import run_tsp
from pyevolve.selections import SelectionRank


if __name__ == "__main__":
    run_tsp(
        problem_name="tsp_random_cities_SelectorLinearRanking",
        selection_method=SelectionRank.SelectorLinearRanking,
    )
