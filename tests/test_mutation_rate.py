import inspect
import random
import unittest
from statistics import mean

from pyevolve import GSimpleGA
from pyevolve.perturbations import MutatorBinary, MutatorG1DList, MutatorG2DList, MutatorTree
from pyevolve.perturbations.MutationRate import expected_mutations, mutation_unit
from pyevolve.perturbations.permutation import mutation as permutation_mutation
from pyevolve.planning.steel import SlabOrders, make_block_move_mutator, make_heat_mutator, make_run_mutator
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.representations.G1DList import G1DList
from tests.test_mutators_golden import GENES, MUTATORS, flat, make_engine

STEEL_SLABS = [{"piece_id": f"{order}-1", "order": order, "weight": 20, "width": 1000, "thickness": 200,
                "carbon_content": 0.1} for order in range(4)]


def mutate(mutator, seed, **args):
    """Mutate a seeded genome; return its genes before and after, and the returned number of mutations"""
    genome = MUTATORS[mutator](random.Random(seed))
    before = flat(genome)
    random.seed(seed)
    count = mutator(genome, **args)
    return before, flat(genome), count


def make_ga(genome, mutator=None, population_size=20):
    genome.evaluator.set(lambda _: 1)
    if mutator is not None:
        genome.mutator.set(mutator)
    ga = GSimpleGA.GSimpleGA(genome, seed=1)
    ga.setPopulationSize(population_size)
    ga.setGenerations(3)
    return ga


class GeneRateTestCase(unittest.TestCase):
    def setUp(self):
        self.engine = make_engine()

    def test_every_gene_gets_its_own_chance_above_the_switch(self):
        for mutator in MUTATORS:
            with self.subTest(mutator=mutator.__name__):
                counts = [mutate(mutator, seed, pmut=0.25, per_gene=True, ga_engine=self.engine)[2]
                          for seed in range(600)]
                self.assertAlmostEqual(mean(counts), 0.25 * GENES, delta=0.3)  # 5 standard errors
                self.assertIn(0, counts)  # 3% of the children do not change
                self.assertGreater(max(counts), 0.5 * GENES)

    def test_it_is_the_mixed_rate_below_the_switch(self):
        for mutator in MUTATORS:
            with self.subTest(mutator=mutator.__name__):
                for seed in range(5):
                    self.assertEqual(mutate(mutator, seed, pmut=0.05, per_gene=True, ga_engine=self.engine),
                                     mutate(mutator, seed, pmut=0.05, ga_engine=self.engine))

    def test_the_number_of_flipped_bits_is_binomial(self):
        for mutator in (MutatorBinary.G1DBinaryStringMutatorFlip, MutatorBinary.G2DBinaryStringMutatorFlip):
            with self.subTest(mutator=mutator.__name__):
                flipped = []
                for seed in range(4000):
                    before, after, count = mutate(mutator, seed, pmut=1 / GENES, per_gene=True)
                    flipped.append(sum(a != b for a, b in zip(before, after)))
                    self.assertEqual(flipped[-1], count)
                for number, share in ((0, 0.352), (1, 0.384), (2, 0.192)):  # binomial(12, 1/12)
                    self.assertAlmostEqual(flipped.count(number) / len(flipped), share, delta=0.04)

    def test_rates_0_and_1(self):
        for rate, expected in ((0, 0), (1, GENES)):
            _, _, count = mutate(MutatorBinary.G1DBinaryStringMutatorFlip, 1, pmut=rate, per_gene=True)
            self.assertEqual(count, expected)


class MutationCountTestCase(unittest.TestCase):
    def setUp(self):
        self.engine = make_engine()

    def test_every_child_gets_this_number_of_mutations(self):
        for mutator in MUTATORS:
            with self.subTest(mutator=mutator.__name__):
                for number in (1, 3, GENES + 2):
                    for seed in range(20):
                        before, after, count = mutate(mutator, seed, pmut=1.0, mutation_count=number,
                                                      ga_engine=self.engine)
                        self.assertEqual(count, number)
                        changed = sum(a != b for a, b in zip(before, after))
                        self.assertLessEqual(changed, 2 * number if "Swap" in mutator.__name__ else number)

    def test_it_is_the_mixed_rate_above_the_switch(self):
        for mutator in MUTATORS:
            with self.subTest(mutator=mutator.__name__):
                for seed in range(5):
                    self.assertEqual(mutate(mutator, seed, pmut=1.0, mutation_count=6, ga_engine=self.engine),
                                     mutate(mutator, seed, pmut=6 / GENES, ga_engine=self.engine))


class EngineTestCase(unittest.TestCase):
    def record_arguments(self, set_rate, population_size=5, unit=None):
        """Return the arguments that a mutator of a user gets"""
        calls = []

        def my_mutator(genome, **args):
            calls.append({name: value for name, value in args.items() if name != "ga_engine"})
            return 0

        if unit is not None:
            mutation_unit(unit)(my_mutator)
        ga = make_ga(G1DList(3), my_mutator, population_size)
        set_rate(ga)
        ga.initialize()
        ga.step()
        self.assertEqual(len(calls), population_size)
        self.assertTrue(all(call == calls[0] for call in calls))
        return calls[0]

    def test_the_arguments_of_the_mutator(self):
        self.assertEqual(self.record_arguments(lambda ga: None), {"pmut": 0.02})
        self.assertEqual(self.record_arguments(lambda ga: ga.setMutationRate(0.1)), {"pmut": 0.1})
        self.assertEqual(self.record_arguments(lambda ga: ga.setGeneMutationRate(0.1)), {"pmut": 0.1, "per_gene": True})

        self.assertEqual(self.record_arguments(lambda ga: ga.setGenomeMutationCount(2), unit="gene"),
                         {"pmut": 1.0, "mutation_count": 2})
        self.assertEqual(self.record_arguments(lambda ga: ga.setGenomeMutationCount(0), unit="gene"),
                         {"pmut": 0.0, "mutation_count": 0})

    def test_the_last_call_counts(self):
        def count_then_gene(ga):
            ga.setGenomeMutationCount(3)
            ga.setGeneMutationRate(0.2)

        def gene_then_count(ga):
            ga.setGeneMutationRate(0.2)
            ga.setGenomeMutationCount(3)
        self.assertEqual(self.record_arguments(count_then_gene), {"pmut": 0.2, "per_gene": True})
        self.assertEqual(self.record_arguments(gene_then_count, unit="gene"), {"pmut": 1.0, "mutation_count": 3})

        def gene_then_mixed(ga):
            ga.setGeneMutationRate(0.1)
            ga.setMutationRate(0.2)
        self.assertEqual(self.record_arguments(gene_then_mixed), {"pmut": 0.2})

    def test_the_rate_is_checked(self):
        ga = make_ga(G1DList(3))
        for rate in (-0.1, 1.1):
            self.assertRaises(ValueError, ga.setGeneMutationRate, rate)
        for count in (-1, 1.5, True, "1"):
            self.assertRaises(ValueError, ga.setGenomeMutationCount, count)

    def test_the_settings_are_printed(self):
        ga = make_ga(G1DList(3))
        self.assertIn("\tMutation Rate:\t\t 0.02", repr(ga))
        ga.setGeneMutationRate(0.005)
        self.assertIn("Gene Mutation Rate:\t 0.005", repr(ga))
        ga.setGenomeMutationCount(2)
        self.assertIn("Mutations per Child:\t 2", repr(ga))

    def test_every_child_changes_in_exactly_one_gene(self):
        genome = G1DBinaryString(20)
        genome.initializator.set(lambda genome, **args: setattr(genome, "genomeList", [0] * 20))
        genome.crossover.clear()
        ga = make_ga(genome, population_size=51)
        ga.setElitism(False)
        ga.setGenomeMutationCount(1)
        ga.initialize()
        ga.step()
        self.assertEqual([sum(individual) for individual in ga.getPopulation()], [1] * 51)

    def test_some_children_do_not_change(self):
        """With 1/length the mixed rate changes every child, and the gene rate does not"""
        unchanged = {}
        for name in ("setMutationRate", "setGeneMutationRate"):
            genome = G1DBinaryString(20)
            genome.initializator.set(lambda genome, **args: setattr(genome, "genomeList", [0] * 20))
            genome.crossover.clear()
            ga = make_ga(genome, population_size=100)
            ga.setElitism(False)
            getattr(ga, name)(1 / 20)
            ga.initialize()
            ga.step()
            unchanged[name] = sum(sum(individual) == 0 for individual in ga.getPopulation())
        self.assertEqual(unchanged["setMutationRate"], 0)
        self.assertTrue(20 <= unchanged["setGeneMutationRate"] <= 52, unchanged)  # expected: 36


class MutationUnitTestCase(unittest.TestCase):
    def test_every_mutator_has_a_unit(self):
        modules = (MutatorBinary, MutatorG1DList, MutatorG2DList, MutatorTree, permutation_mutation)
        mutators = {name: function for module in modules for name, function in vars(module).items()
                    if "Mutator" in name and inspect.isfunction(function)}
        missing = [name for name, function in mutators.items() if not hasattr(function, "mutation_unit")]
        self.assertEqual(missing, ["G1DListMutatorVirtualForceBlock"])  # it does not use pmut, only its own rate
        self.assertEqual({function for function in mutators.values()
                          if getattr(function, "mutation_unit", None) == "gene"}, set(MUTATORS))

    def test_unknown_unit(self):
        self.assertRaises(ValueError, mutation_unit, "chromosome")

    def assert_no_gene_rate(self, mutator, message="at most one move per genome"):
        ga = make_ga(G1DList(4), mutator)
        ga.setGeneMutationRate(0.1)
        ga.initialize()
        with self.assertRaisesRegex(ValueError, message):
            ga.step()

    def test_mutators_with_one_move_per_genome_have_no_gene_rate(self):
        slab_orders = SlabOrders(STEEL_SLABS)
        for mutator in (permutation_mutation.G1DListMutatorExchange, MutatorG1DList.G1DListMutatorRealGaussianSpread,
                        make_heat_mutator(slab_orders), make_block_move_mutator(slab_orders),
                        make_run_mutator(slab_orders)):
            with self.subTest(mutator=mutator.__name__):
                self.assert_no_gene_rate(mutator)

    def test_mutators_without_a_number_of_mutations(self):
        def my_mutator(genome, **args):
            return 0

        for mutator in (permutation_mutation.G1DListMutatorExchange, MutatorG1DList.G1DListMutatorRealGaussianBlock,
                        MutatorG1DList.G1DListMutatorVirtualForceBlock, MutatorTree.GTreeGPMutatorSubtree, my_mutator):
            with self.subTest(mutator=mutator.__name__):
                ga = make_ga(G1DList(4), mutator)
                ga.setGenomeMutationCount(1)
                ga.initialize()
                with self.assertRaisesRegex(ValueError, "cannot make a given number of mutations"):
                    ga.step()

    def test_expected_mutations(self):
        self.assertEqual(expected_mutations({"pmut": 0.5}, 10), 5)
        self.assertEqual(expected_mutations({"pmut": 0.5, "per_gene": True}, 10), 0)
        self.assertEqual(expected_mutations({"pmut": 1.0, "mutation_count": 2}, 10), 2)

    def test_block_mutators_need_their_own_rate(self):
        for mutator, rate in ((MutatorG1DList.G1DListMutatorRealRangeBlock, "block_range_rate"),
                              (MutatorG1DList.G1DListMutatorSwapBlock, "block_swap_rate")):
            with self.subTest(mutator=mutator.__name__):
                self.assert_no_gene_rate(mutator, rate)
                genome = G1DList(4)
                genome.setParams(**{rate: 0.5})
                ga = make_ga(genome, MutatorG1DList.G1DListMutatorRealGaussianBlock)
                genome.mutator.add(mutator)
                ga.setGeneMutationRate(0.1)
                ga.evolve(freq_stats=0)
                self.assertEqual(ga.getCurrentGeneration(), 3)
