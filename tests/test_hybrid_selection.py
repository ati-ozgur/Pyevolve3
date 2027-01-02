"""The limits of the hybrid selection (Dalkılıç, Özgür and Erdem 2026)"""
from unittest import TestCase

from pyevolve.planning.selector_helper import dict_selector_operators, selector_for


class SelectorForTestCase(TestCase):
    def test_the_limits_belong_to_the_lower_selector(self):
        for alpha, name in ((0, "EEBS"), (0.1 + 0.8 * 0.75, "EEBS"), (0.7, "EEBS"), (0.71, "NTS"), (0.8, "NTS"),
                            (0.81, "RPS"), (1, "RPS")):
            with self.subTest(alpha=alpha):
                self.assertEqual(selector_for(alpha), name)
                self.assertIn(name, dict_selector_operators)
