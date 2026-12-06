"""The comment rules of tools/reflow_md.py: `#` comments break lines after `.`, `?`, `!`, `;` or a connecting word."""

import sys
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import reflow_md  # noqa: E402


def reflow(*lines):
    return reflow_md.reflow_comments("\n".join(lines)).split("\n")


class ReflowCommentsTestCase(TestCase):
    def test_wrapped_prose_is_joined_and_split_at_sentence_ends(self):
        self.assertEqual(
            reflow("# This is wrapped", "# in the middle. Then a second", "# sentence follows."),
            ["# This is wrapped in the middle.", "# Then a second sentence follows."],
        )

    def test_a_long_sentence_breaks_after_a_semicolon(self):
        head = "# " + "x" * 60 + " when no neighbour is left; we could not get"
        self.assertEqual(
            reflow(head, "# the paper and so on."),
            ["# " + "x" * 60 + " when no neighbour is left;", "# we could not get the paper and so on."],
        )

    def test_a_long_sentence_breaks_before_a_connecting_word(self):
        words = "word " * 20
        self.assertEqual(
            reflow("    # " + words + "and more", "    # " + words.strip()),
            ["    # " + words.strip(), "    # and more " + words.strip()],
        )

    def test_breaks_after_punctuation_capitals_and_labels_are_kept(self):
        kept = ["# a note;", "# the next note:", "# then a list", "# Capital start", "# brother: a label"]
        self.assertEqual(reflow(*kept), kept)

    def test_code_lists_separators_and_directives_are_left_alone(self):
        kept = [
            "# Best individual",
            "# print ga.bestIndividual()  # noqa",
            "# x = compute(a, b)",
            "# - a list item",
            "# ---------------",
            "# todo: carry the parameters",
            "# todo: add a getter",
        ]
        self.assertEqual(reflow(*kept), kept)

    def test_a_comment_that_would_not_fit_is_left_as_it_is(self):
        kept = ["# " + "x" * 100, "# " + "y" * 30]
        self.assertEqual(reflow(*kept), kept)

    def test_strings_and_inline_comments_are_not_comments(self):
        source = ['x = 1  # an inline', '# comment line', 's = """', "# not a comment", 'wrapped"""']
        self.assertEqual(reflow(*source), source)

    def test_reflowing_twice_changes_nothing(self):
        once = reflow("# " + "word " * 25 + "and the rest; more", "# words after it")
        self.assertEqual(reflow(*once), once)
