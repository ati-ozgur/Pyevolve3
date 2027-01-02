---
title: "4.8: Feature selection"
order: 8
---

Feature selection: which columns of a dataset should a machine learning model use?

**One gene means:** use this feature, yes or no, for the first 41 genes.
The other 12 genes are three numbers of 4 bits: how much the vote of each classifier counts, from 0 to 15.
So one genome has two parts with different meanings, and both are found at the same time.

**The problem.**
Every row of the dataset KDD Cup 99 describes a network connection with 41 features, and the model must say if it is an attack.
Features that do not help cost time, and they can even make the model worse.
There are 2^41 ways to choose them, so we cannot try them all.

**The idea.**
Three classifiers (a decision tree, logistic regression and the nearest neighbours) vote, and the genome says how.
The score is the share of right answers, and the data has three parts:

- the classifiers learn from 500 *training* connections,
- the GA gets its score from 2,000 *validation* connections,
- 5,000 *test* connections, which the GA never sees, tell us how good the result really is.

**What to look for.**
Average of 30 runs, each with other connections:

| Method | Validation | Test | Features |
|---|---|---|---|
| decision tree | 97.91% | 97.95% | 41 |
| logistic regression | 98.31% | 98.39% | 41 |
| nearest neighbours | 97.75% | 97.85% | 41 |
| equal votes | 98.40% | 98.46% | 41 |
| random search | 99.14% | 98.92% | 21.8 |
| GA | 99.34% | 99.04% | 21.6 |

- With about half of the features, the model makes fewer mistakes: 1.0% instead of 1.5%.
- The GA is better than random search with the same 600 evaluations, but on the test data this can still be luck (p = 0.08).
- For the GA the test result is worse than the validation result, and for the methods with all features it is not.
  The GA chose what works best on the validation data, and a part of this was luck: this is *overfitting*.
  So never report the score of the GA as the quality of the model.

**These settings are small, so that the program is fast.**
For better and more realistic results, increase `POPULATION`, `GENERATIONS` and `TRAINING`.

**The article behind this lesson.**
Özgür and Erdem (2018) use the same two-part genome with up to 8 classifiers, 80 individuals, 100 generations, and Pyevolve.
Their GA keeps 20.78 of the 41 features on average.
They use NSL-KDD, a version of this dataset without repeated rows, whose test data has new kinds of attacks.
So their problem is harder: their best accuracy is 91%.
We only remove the repeated rows, and our test data has the same kinds of attacks as the training data.
The dataset is old, so a model for it does not protect a network of today.

**To run it** you need scikit-learn (`pip install scikit-learn`).
The first run downloads the dataset into the folder `scikit_learn_data` of your home folder.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. Take 0.05 points off the score for every feature.
   How many features are left, and what happens to the accuracy on the test data?
2. Give the GA only 100 validation connections.
   What happens to the difference between validation and test?
3. Draw the genome for a dataset of your own project.
   What does your model lose if it chooses the features with the test data?

Filename: `examples/pyevolve_ex04_8_feature_selection.py`

```python
{{< include ../../../../examples/pyevolve_ex04_8_feature_selection.py >}}
```
