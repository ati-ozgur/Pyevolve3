import importlib.util
import io
import random
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipIf

from pyevolve.planning.steel import (
    BODY,
    COLOR_OPTIONS,
    WARMUP,
    OrderCampaignModel,
    SlabCampaignModel,
    campaign_profiles,
    list_steel_datasets,
    load_steel_orders,
    split_into_heats,
)

from .test_steel import free_rules, heat_slabs, slab_orders
from pyevolve.planning.steel import comparison, comparison_report

try:
    import matplotlib

    matplotlib.use("Agg")
except ImportError:  # the graph extra is not installed
    matplotlib = None

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "pyevolve_ex_tsp_14_steel_crossover_comparison.py"


def dataset_80():
    return next(name for name in list_steel_datasets() if "orders_80_" in name)


def shuffled_orders(orders, seed):
    """A slab sequence with every order as one block, orders in a random order."""
    order_sequence = list(range(len(orders)))
    random.Random(seed).shuffle(order_sequence)
    return order_sequence, orders.expand(order_sequence)


class CampaignProfileTestCase(TestCase):
    def test_phases_and_violations(self):
        orders = slab_orders()  # order 0: slabs 0-1 (1600), order 1: slabs 2-3 (1500), order 2: slab 4 (1700)
        model = SlabCampaignModel(orders, free_rules(max_weight=1000, warmup_length=2))
        # 1500 | 1600 1600 (warm-up widening) | 1500 (order starts at slab 3 >= 2: body) | 1700 (violation)
        [profile] = campaign_profiles(model, [2, 0, 1, 3, 4])
        self.assertEqual([slab.slab for slab in profile.slabs], [2, 0, 1, 3, 4])
        self.assertEqual([slab.phase for slab in profile.slabs], [WARMUP, WARMUP, WARMUP, BODY, BODY])
        self.assertEqual([slab.violation for slab in profile.slabs], [False, False, False, False, True])
        self.assertEqual((profile.warmup_slabs, profile.violations, profile.weight), (3, 1, 50.0))
        self.assertEqual([slab.width for slab in profile.slabs], [1500.0, 1600.0, 1600.0, 1500.0, 1700.0])
        self.assertEqual([slab.position for slab in profile.slabs], list(range(5)))

    def test_first_narrowing_ends_the_warmup(self):
        orders = slab_orders()
        model = SlabCampaignModel(orders, free_rules(max_weight=1000, warmup_length=None))
        [profile] = campaign_profiles(model, [0, 1, 2, 3, 4])  # 1600 1600 1500 (narrows) 1500 1700 (violation)
        self.assertEqual(profile.warmup_slabs, 2)
        self.assertEqual(profile.violations, 1)

    def test_campaigns_and_heats(self):
        orders = heat_slabs()  # 3 x 60 t (0.05), 2 x 60 t (0.05), 3 x 50 t (0.10)
        model = SlabCampaignModel(orders, free_rules(max_weight=300, heat_size=200))
        sequence = list(range(8))
        profiles = campaign_profiles(model, sequence)
        result = model.details(sequence)
        self.assertEqual([[slab.slab for slab in profile.slabs] for profile in profiles], result.campaigns)
        campaign_starts = {len(result.campaigns[0])}
        heats = split_into_heats(orders.slabs, sequence, heat_size=200, campaign_starts=campaign_starts)
        heat_numbers = [slab.heat for profile in profiles for slab in profile.slabs]
        self.assertEqual(heat_numbers, [number for number, heat in enumerate(heats) for _ in heat])
        self.assertEqual(sum(profile.heats for profile in profiles), result.heats)
        changes = [slab.slab for profile in profiles for slab in profile.slabs if slab.carbon_change]
        self.assertEqual(len(changes), result.carbon_changes)

    def test_profiles_agree_with_the_models(self):
        orders = load_steel_orders(dataset_80())
        for warmup_length in (1, 5, None):
            rules = free_rules(warmup_length=warmup_length, heat_waste_penalty=5)
            slab_model, order_model = SlabCampaignModel(orders, rules), OrderCampaignModel(orders, rules)
            for seed in range(3):
                order_sequence, slab_sequence = shuffled_orders(orders, seed)
                split = slab_sequence[:]
                random.Random(seed).shuffle(split)  # orders split anywhere
                for model, sequence in ((slab_model, slab_sequence), (slab_model, split),
                                        (order_model, order_sequence)):
                    result = model.details(sequence)
                    profiles = campaign_profiles(model, sequence)
                    self.assertEqual(sum(profile.violations for profile in profiles), result.violations)
                    self.assertEqual(sum(profile.heats for profile in profiles), result.heats)
                    self.assertEqual(sum(slab.carbon_change for profile in profiles for slab in profile.slabs),
                                     result.carbon_changes)
                    self.assertEqual(len(profiles), len(result.campaigns))
                    for profile in profiles:  # the warm-up is a prefix of the campaign
                        phases = [slab.phase for slab in profile.slabs]
                        self.assertEqual(phases, [WARMUP] * profile.warmup_slabs
                                         + [BODY] * (len(phases) - profile.warmup_slabs))


@skipIf(matplotlib is None, "matplotlib is not installed")
class CoffinPlotTestCase(TestCase):
    def setUp(self):
        from pyevolve.planning.steel import draw_campaign, draw_comparison, draw_schedule

        self.draw_campaign, self.draw_comparison, self.draw_schedule = draw_campaign, draw_comparison, draw_schedule
        self.orders = load_steel_orders(dataset_80())
        self.model = SlabCampaignModel(self.orders, free_rules())
        self.sequence = shuffled_orders(self.orders, 1)[1]

    def test_every_color_option(self):
        profile = campaign_profiles(self.model, self.sequence)[0]
        with TemporaryDirectory() as directory:
            for color_by in COLOR_OPTIONS:
                for y in ("slab", "tonnes"):
                    filename = Path(directory) / f"{color_by}_{y}.png"
                    self.draw_campaign(profile, color_by=color_by, y=y, filename=filename)
                    self.assertGreater(filename.stat().st_size, 0)

    def test_schedule_and_comparison(self):
        with TemporaryDirectory() as directory:
            schedule = Path(directory) / "schedule.svg"
            self.draw_schedule(self.model, self.sequence, filename=schedule, max_campaigns=4, zoom=False,
                               heat_lines=False, outline=False, warmup_line=False, mark_violations=False)
            self.assertIn("<svg", schedule.read_text())
            comparison = Path(directory) / "comparison.png"
            other = shuffled_orders(self.orders, 2)[1]
            for campaign in (0, 99, "worst", "longest"):
                self.draw_comparison(self.model, [("a", self.sequence), ("b", other)], filename=comparison,
                                     campaign=campaign, color_by="phase")
                self.assertGreater(comparison.stat().st_size, 0)

    def test_invalid_options(self):
        profile = campaign_profiles(self.model, self.sequence)[0]
        with self.assertRaises(ValueError):
            self.draw_campaign(profile, color_by="nope")
        with self.assertRaises(ValueError):
            self.draw_campaign(profile, y="metres")
        with self.assertRaises(ValueError):
            self.draw_comparison(self.model, [])

    def test_example_draws_the_coffins_of_csv_rows(self):
        spec = importlib.util.spec_from_file_location("steel_comparison_example", EXAMPLE)
        example = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(example)
        settings = {"plant_rules": comparison.format_settings(comparison.PLANT_RULE_DEFAULTS),
                    "costs": comparison.format_settings(comparison.COST_DEFAULTS)}
        rows = [{"dataset": dataset_80(), "slabs": "800", "setup": "sorted start", "mode": mode,
                 "crossover": crossover, "seed": "1", "cost": cost,
                 "sequence": " ".join(map(str, shuffled_orders(self.orders, seed)[1])), **settings}
                for mode, crossover, cost, seed in (("direct", "heat", "10", 1), ("order", "OX", "20", 2),
                                                    ("order", "OX", "30", 3))]
        rows.append({**rows[0], "sequence": ""})  # a row without a sequence (an old CSV) is skipped
        with TemporaryDirectory() as directory:
            out = io.StringIO()
            written = comparison_report.draw_coffins(rows, directory, out=out)
            self.assertEqual(sorted(Path(name).name for name in written),
                             ["csp_80orders_sorted_start_best_campaign.png",
                              "csp_80orders_sorted_start_best_schedule.png",
                              "csp_80orders_sorted_start_crossovers.png"])
            self.assertIn("best run of each of the 2 mode + crossover combinations", out.getvalue())
            out = io.StringIO()
            self.assertEqual(comparison_report.draw_coffins([rows[-1]], directory, out=out), [])
            self.assertIn("no coffin figures", out.getvalue())
