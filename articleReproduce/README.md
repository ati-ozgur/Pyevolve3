# Repeating the experiments of articles

Every folder repeats the experiments of one article that used Pyevolve3, with the code of its time.

## `eebs_2025`

Dalkılıç, Özgür and Erdem (2025), [Balancing exploration and exploitation in genetic algorithm optimization: a novel selection operator](https://doi.org/10.1007/s12065-025-01028-8), *Evolutionary Intelligence* 18, 40.

The article compares seven selectors on 30 TSPLIB problems with three crossovers and 30 seeds.
Some selectors in the program of 2024 are different from the text of the article.
This folder shows how much the results change when every selector does what the text says.

### The runs can be repeated exactly

The program of 2024 is commit `8ee9c8c` of this repository, and it also contains the results of every run.
With the same seed (1001 to 1030), the old program gives the published tour length, so we know which code made the tables.
`published_results.csv` has the last tour length of all 18,900 runs, taken from the Excel files of that commit, in which FPS is called `RWS`.

### What is different between the program and the text

| Selector | Program of 2024 | Text of the article |
|---|---|---|
| SRS | multiplies by K + 2 and 3K + 2 | equation 6 divides by them |
| FPS | roulette wheel with the ranks | equation 1: roulette wheel with the fitness |
| LRS | the best individual gets 1.5 expected copies | n+ = 1.1 |
| TS | the two individuals are drawn with the roulette wheel | the two individuals are drawn at random |
| EEBS | starts with the best 80% of the population, and a run continues with the weights of the run before it | Algorithm 1: starts with the worst 80%, and the weights start with 0.2 and 0.8 |
| ERS, NTS | as in the article | |
| Equal individuals | all individuals that share the best tour length get the highest rank | every individual has a different rank (the text says this for SRS and LRS) |

Two decisions are ours, because the text leaves them open:

- FPS uses the fitness 1 / tour length.
- Every individual has its own rank in ERS and NTS too.

One more point for the discussion: for att532 the program used Euclidean distances, but the known optimum 27686 belongs to the ATT distances of TSPLIB.
So the percentage errors of att532 are not comparable with the optimum.
The comparison of the selectors is still fair, because all of them used the same distances.

### How to run it

On GitHub: **Actions**, then **Reproduce the EEBS article (2025)**, then **Run workflow**.
The report is on the summary page of the run, and the artifact `eebs-2025-report` has the report, `comparison.csv`, all runs and the critical difference diagrams.

On your computer, with the whole git history and Pyevolve3 installed (`pip install -e ".[graph]" numpy`; the code of 2024 imports numpy):

```bash
# a small part, about a minute
python articleReproduce/eebs_2025/run.py --problem gr21 ftv33 berlin52 --crossover PMX --seeds 1001-1010
python articleReproduce/eebs_2025/report.py eebs_2025_results.csv --output eebs_2025_report
# everything: 37,800 runs
python articleReproduce/eebs_2025/run.py
```

A run that is already in the results file is not repeated, so you can stop and start again.

### The files

- `run.py` runs the GAs: `--version code` is the program of 2024, `--version article` the text.
- `article_selectors.py` has the seven selectors of the text.
- `report.py` writes the comparison tables.

The report compares three scenarios: as published, only SRS and FPS as in the article, and all selectors as in the article.
