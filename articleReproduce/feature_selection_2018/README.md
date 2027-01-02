# Feature selection and classifier fusion (2018)

This program repeats the method of Özgür and Erdem (2018), [Feature selection and multiple classifier fusion using genetic algorithms in intrusion detection systems](https://doi.org/10.17341/gazimmfd.406781).
The results and the differences to the article are on the page `docs/source/articles/feature_selection_2018.qmd` of the web site.

- `run.py` has the GA, the three votes and the tables.
- `results.csv` has the 24 runs of the page: 4 groups of classifiers with 6 seeds.

The dataset NSL-KDD is downloaded into a cache folder and is not part of this repository.
