"""Chapter 4: the representation lessons and their solutions, in short seeded runs."""
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

EXAMPLES = str(Path(__file__).resolve().parents[1] / "examples")
with patch.object(sys, "path", [EXAMPLES] + sys.path):
    thief = importlib.import_module("pyevolve_ex04_1_thief_in_the_shop")
    matching = importlib.import_module("pyevolve_ex04_2_text_matching")
    solutions = importlib.import_module("pyevolve_ex04_solutions")


class ThiefTestCase(unittest.TestCase):
    def test_a_bag_that_is_too_heavy_scores_zero(self):
        everything = [1] * len(thief.ITEMS)
        self.assertGreater(thief.weight(everything), thief.LIMIT)
        self.assertEqual(thief.score(everything), 0)
        self.assertEqual(thief.score([0, 1] + [0] * 13), 950)

    def test_there_is_one_best_bag_and_the_ga_finds_it(self):
        bags = sorted(thief.all_bags(), key=thief.score, reverse=True)
        self.assertEqual([thief.score(bag) for bag in bags[:2]], [5050, 4900])
        self.assertEqual(thief.weight(bags[0]), 20)
        self.assertEqual(tuple(thief.run(seed=1)), bags[0])

    def test_the_simple_rules_are_worse(self):
        self.assertEqual(thief.score(solutions.most_valuable_first()), 3450)
        self.assertEqual(thief.score(solutions.most_value_per_kilo_first()), 4600)

    def test_without_the_limit_the_thief_takes_everything(self):
        self.assertEqual(sum(thief.run(seed=1, evaluator=thief.value)), len(thief.ITEMS))


class TextMatchingTestCase(unittest.TestCase):
    def test_the_scores(self):
        self.assertEqual(matching.distance(matching.TARGET), 0)
        self.assertEqual(solutions.wrong_letters(matching.TARGET), 0)
        genome = [matching.TARGET[0] + 2, matching.TARGET[1] - 3] + matching.TARGET[2:]
        self.assertEqual(matching.distance(genome), 5)
        self.assertEqual(solutions.wrong_letters(genome), 2)

    def test_the_ga_writes_the_sentence(self):
        generations, best = matching.run(seed=1)
        self.assertEqual(matching.text(best), matching.SENTENCE)
        self.assertLess(generations, 1000)

    def test_a_score_and_a_mutator_that_do_not_fit_fail(self):
        _, solved, wrong = solutions.try_matching(
            matching.distance, solutions.G1DListMutatorIntegerRange, seeds=[1])
        self.assertEqual(solved, 0)
        self.assertGreater(wrong, 10)
