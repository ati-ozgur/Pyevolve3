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
    lake = importlib.import_module("pyevolve_ex04_3_deepest_point")
    trip = importlib.import_module("pyevolve_ex04_4_tour")
    smiley = importlib.import_module("pyevolve_ex04_5_smiley")
    computer = importlib.import_module("pyevolve_ex04_6_pc")
    dials = importlib.import_module("pyevolve_ex04_7_three_codings")
    solutions = importlib.import_module("pyevolve_ex04_solutions")


try:
    with patch.object(sys, "path", [EXAMPLES] + sys.path):
        selection = importlib.import_module("pyevolve_ex04_8_feature_selection")
except ImportError:
    selection = None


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


class DeepestPointTestCase(unittest.TestCase):
    def test_the_lake_has_a_basin_and_a_deeper_hole(self):
        self.assertAlmostEqual(lake.depth(7, 3), 60, places=1)
        self.assertGreater(lake.depth(2.5, 7.5), 90)
        self.assertFalse(lake.in_the_hole([7, 3]))
        self.assertTrue(lake.in_the_hole([2.5, 7.5]))

    def test_one_run_finds_the_hole_and_one_does_not(self):
        self.assertTrue(lake.in_the_hole(lake.run(seed=5)))
        self.assertFalse(lake.in_the_hole(lake.run(seed=1)))

    def test_without_mutation_only_the_first_coordinates_are_possible(self):
        first = lake.snapshots(seed=5, generations=[0])[0]
        ga = lake.make_ga(seed=5, mutation=0)
        ga.evolve(freq_stats=0)
        east, north = ga.bestIndividual()
        self.assertIn(east, [point[0] for point in first])
        self.assertIn(north, [point[1] for point in first])


class TourTestCase(unittest.TestCase):
    def test_the_distances(self):
        names = [city[0] for city in trip.CITIES]
        self.assertAlmostEqual(trip.KM[names.index("Ankara")][names.index("İstanbul")], 350, delta=10)
        self.assertEqual(trip.KM[0][0], 0)

    def test_the_ga_finds_the_best_tour(self):
        best = trip.best_tour()
        self.assertAlmostEqual(trip.length(best), 3073, delta=1)
        self.assertEqual(solutions.same_tour(trip.run(seed=2)), solutions.same_tour(best))

    def test_twenty_genomes_are_the_same_tour(self):
        tour = [3, 1, 4, 0, 5, 9, 2, 6, 8, 7]
        genomes = [turned[i:] + turned[:i] for turned in (tour, tour[::-1]) for i in range(10)]
        self.assertEqual(len(set(map(tuple, genomes))), 20)
        self.assertEqual({tuple(solutions.same_tour(genome)) for genome in genomes}, {(0, 4, 1, 3, 7, 8, 6, 2, 9, 5)})
        self.assertEqual(len({round(trip.length(genome), 6) for genome in genomes}), 1)

    def test_the_nearest_city_first(self):
        tours = [solutions.nearest_city_first(start) for start in range(10)]
        self.assertTrue(all(sorted(tour) == list(range(10)) for tour in tours))
        self.assertAlmostEqual(max(map(trip.length, tours)), 3775, delta=1)


class SmileyTestCase(unittest.TestCase):
    def test_the_target_is_a_symmetric_square(self):
        self.assertTrue(all(len(row) == smiley.SIZE for row in smiley.TARGET))
        self.assertEqual(smiley.right_pixels(smiley.TARGET), smiley.PIXELS)
        self.assertEqual(solutions.mirror_pixels(smiley.TARGET), smiley.PIXELS // 2)

    def test_the_ga_draws_the_smiley(self):
        pictures = smiley.stages(seed=1, generations=[0])
        self.assertLess(pictures[0][1], smiley.PIXELS)
        self.assertEqual(smiley.text(pictures[-1][2]), smiley.PICTURE.strip())

    def test_the_ga_draws_a_symmetric_picture(self):
        _, best = smiley.run(seed=1, evaluator=solutions.mirror_pixels, best=smiley.PIXELS // 2)
        self.assertTrue(all(list(row) == list(row)[::-1] for row in best))


class ComputerTestCase(unittest.TestCase):
    def test_the_ga_finds_the_best_pc(self):
        pcs = sorted(computer.all_pcs(), key=computer.score, reverse=True)
        self.assertEqual(len(pcs), 4800)
        self.assertEqual([computer.score(pc) for pc in pcs[:2]], [90, 89])
        best = computer.run(seed=1)
        self.assertEqual(tuple(best), pcs[0])
        self.assertLessEqual(computer.price(best), computer.BUDGET)

    def test_every_gene_is_a_part_of_its_own_list(self):
        for seed in range(5):
            self.assertTrue(all(part in parts for part, parts in zip(computer.run(seed), computer.PARTS.values())))

    def test_the_most_expensive_part_first_is_worse(self):
        names = list(computer.PARTS)
        self.assertEqual(computer.score(solutions.most_expensive_first(names)), 49)
        self.assertEqual(computer.score(solutions.most_expensive_first(names[1::-1] + names[2:])), 84)


class ThreeCodingsTestCase(unittest.TestCase):
    def test_the_codes(self):
        for number in range(dials.LARGEST + 1):
            self.assertEqual(dials.from_binary(map(int, dials.to_binary(number))), number)
            self.assertEqual(dials.from_gray(map(int, dials.to_gray(number))), number)

    def test_neighbours_differ_in_one_bit_of_the_gray_code(self):
        def changed(code, number):
            return sum(a != b for a, b in zip(code(number), code(number + 1)))
        self.assertEqual({changed(dials.to_gray, number) for number in range(dials.LARGEST)}, {1})
        self.assertEqual(changed(dials.to_binary, 511), 10)

    def test_a_run_of_every_coding_comes_close(self):
        for name, make_genome in dials.CODINGS.items():
            with self.subTest(coding=name):
                numbers, errors = dials.run(1, make_genome)
                self.assertEqual(len(numbers), dials.DIALS)
                self.assertEqual(len(errors), dials.GENERATIONS)
                self.assertLess(dials.error(numbers, dials.SECRET), 10)


@unittest.skipIf(selection is None, "needs scikit-learn")
class FeatureSelectionTestCase(unittest.TestCase):
    """With invented connections, so that the tests need no download"""

    def setUp(self):
        numbers = selection.numpy.random.default_rng(1)
        self.features = numbers.normal(size=(600, selection.FEATURES))
        self.attack = self.features[:, 3] + self.features[:, 7] > 0  # only two features matter
        sizes = {"TRAINING": 100, "VALIDATION": 200, "TEST": 300, "POPULATION": 10, "GENERATIONS": 4}
        settings = patch.multiple(selection, **sizes)
        settings.start()
        self.addCleanup(settings.stop)

    def test_the_two_parts_of_the_genome(self):
        genome = [0] * selection.length()
        genome[3] = genome[7] = 1
        genome[41:] = [0, 0, 0, 1, 1, 0, 1, 0, 1, 1, 1, 1]
        self.assertEqual(selection.read(genome), ([3, 7], [1, 10, 15]))

    def test_the_parts_of_the_data_are_different_connections(self):
        features = selection.numpy.arange(600.0).reshape(-1, 1)
        parts = [set(part[:, 0]) for part, _ in selection.split(features, self.attack, 1)]
        self.assertEqual([len(part) for part in parts], [100, 200, 300])
        self.assertEqual(len(set.union(*parts)), 600)

    def test_useless_features_make_the_model_worse(self):
        training, validation, _ = selection.split(self.features, self.attack, 1)
        useful = selection.accuracy([3, 7], [1, 1, 1], training, validation)
        self.assertGreater(useful, selection.accuracy(range(41), [1, 1, 1], training, validation) + 5)
        self.assertEqual(selection.accuracy([], [1, 1, 1], training, validation), 0)
        self.assertEqual(selection.accuracy([3], [0, 0, 0], training, validation), 0)

    def test_a_short_run_and_a_price_for_features(self):
        data = selection.split(self.features, self.attack, 1)
        result = selection.run(1, *data)
        self.assertEqual(result["all features, equal votes"][2], list(range(41)))
        self.assertGreater(result["GA"][0], result["all features, equal votes"][0])
        free, dear = (solutions.select_features(1, *data, price)[0] for price in (0, 5))
        self.assertLess(dear, free)
