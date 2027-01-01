"""Sequencing steel slabs with a GA, without a TSP file.

- evaluators for permutation genomes (``G1DList``): :func:`make_slab_sequence_cost` (slab permutation), :func:`make_order_sequence_cost` (order permutation), both summing a transition cost along an open path
- rolling campaigns with the coffin shape: :class:`CampaignRules`, :class:`OrderCampaignModel` (order permutation) and :class:`SlabCampaignModel` (slab permutation, orders may be split); :func:`campaign_profiles` lists every campaign slab by slab (warm-up / body phase, violations, heats) for the coffin plots of :mod:`~pyevolve.planning.steel.plot`
- operators for slab permutations that keep orders together: :func:`make_order_block_initializator`, :func:`make_block_move_mutator`
- :func:`make_order_crossover`: any permutation crossover (OX by default) applied to the parents' order sequences; the children keep every order as one block
- heats: :func:`split_into_heats` cuts a slab sequence into heats (one carbon content, at most ``heat_size`` tonnes); :func:`make_heat_crossover` recombines whole heats, :func:`make_order_heat_crossover` whole runs of one carbon content without splitting orders, :func:`make_heat_mutator` fills underfilled heats
- :func:`make_sorted_initializator` seeds part of the population with coffin-friendly sorted sequences (carbon contents in a random order, descending width inside one carbon content), for order or slab permutations
- the heat key (what one heat must share) is the exact carbon content by default (:func:`carbon_content_of`); data with grade labels and no carbon content (the external datasets) use :func:`grade_of`: pass it as ``grade=`` to the campaign models and pass the model's ``grade`` on to the heat operators and the sorted initializator, so they all cut the same heats
"""  # noqa: E501

from collections import OrderedDict
from dataclasses import dataclass
from random import randint as rand_randint
from random import random as rand_random
from random import randrange as rand_randrange
from random import sample as rand_sample
from typing import Optional

from pyevolve.perturbations.MutationRate import mutation_unit
from pyevolve.perturbations.permutation import G1DListCrossoverOX, G1DListMutatorInsertion
from pyevolve.perturbations.permutation.greedy import _igx_child
from pyevolve.planning.steel.slabs import order_attributes
from pyevolve.planning.steel.costs import (
    COFFIN_VIOLATION_PENALTY,
    HEAT_WASTE_PENALTY,
    ROLL_CHANGE_COST,
    CostBreakdown,
    brinell_hardness,
    campaign_cost,
    carbon_change_pair_cost,
    carbon_change_penalty,
    coffin_transition_cost,
    combined_penalty_transition_cost,
    cost_components,
    describe_cost,
    resolve_cost,
)
from pyevolve.representations import G1DList
from pyevolve.Util import randomFlipCoin

__all__ = [
    "ScoreCache",
    "make_cached_evaluator",
    "campaign_starts",
    "carbon_content_of",
    "grade_of",
    "make_heat_crossover",
    "make_order_heat_crossover",
    "make_heat_mutator",
    "split_into_heats",
    "make_order_crossover",
    "order_sequence_of",
    "descending_width",
    "make_sorted_initializator",
    "BODY",
    "WARMUP",
    "CampaignProfile",
    "ProfileSlab",
    "campaign_profiles",
    "CampaignResult",
    "CampaignRules",
    "OrderCampaignModel",
    "SlabCampaignModel",
    "make_block_move_mutator",
    "make_run_mutator",
    "make_order_block_initializator",
    "make_order_sequence_cost",
    "make_slab_sequence_cost",
    "sequence_cost",
]


# ---------------------------------------------------------------------------------------------------------------
# Evaluators for permutation genomes (G1DList)
# ---------------------------------------------------------------------------------------------------------------


def sequence_cost(slabs, cost, slab_sequence):
    """Summed transition cost along a slab sequence (an open path: no cost back to the first slab)."""
    return sum(cost(slabs[a], slabs[b]) for a, b in zip(slab_sequence, slab_sequence[1:]))


def make_slab_sequence_cost(slabs, cost=combined_penalty_transition_cost):
    """Return an evaluator for a permutation of slab indexes: :func:`sequence_cost` computed on the fly.

    No matrix is built, so memory stays O(n) and ``cost`` may be any ``cost(from_slab, to_slab)`` function.
    """
    cost = resolve_cost(cost)

    def slab_sequence_cost(chromosome):
        return sequence_cost(slabs, cost, chromosome.getInternalList())

    return slab_sequence_cost


def make_order_sequence_cost(slab_orders, cost=combined_penalty_transition_cost):
    """Return an evaluator for a permutation of order indexes (each order keeps its pieces in file order).

    The cost inside the orders is a constant, the order-to-order costs (last piece -> first piece) are precomputed, so the score equals :func:`sequence_cost` of the expanded slab sequence even when the pieces of an order differ.
    """  # noqa: E501
    cost = resolve_cost(cost)
    slabs, orders = slab_orders.slabs, slab_orders.orders
    internal = sum(sequence_cost(slabs, cost, members) for members in orders)
    between = [[cost(slabs[a[-1]], slabs[b[0]]) for b in orders] for a in orders]

    def order_sequence_cost(chromosome):
        sequence = chromosome.getInternalList()
        return internal + sum(between[a][b] for a, b in zip(sequence, sequence[1:]))

    return order_sequence_cost


# ---------------------------------------------------------------------------------------------------------------
# Rolling campaigns with the coffin shape
# ---------------------------------------------------------------------------------------------------------------

def carbon_content_of(slab):
    """Steel grade of a slab for heats: its exact ``carbon_content`` (one carbon content per heat); the default heat key."""  # noqa: E501
    return slab["carbon_content"]


def grade_of(slab):
    """Steel grade of a slab for heats: its ``grade`` label (one grade per heat); the heat key of data without a carbon content, such as the external datasets."""  # noqa: E501
    return slab["grade"]


@dataclass
class CampaignRules:
    """Rolling campaign rules used by :class:`OrderCampaignModel` and :class:`SlabCampaignModel`.

    - ``max_weight``: a new campaign starts when the next order/slab would push the campaign above it (same unit as the CSV ``weight`` column)
    - ``roll_change_cost``: paid once per campaign; there is no transition penalty across a roll change (default :data:`~pyevolve.planning.steel.costs.ROLL_CHANGE_COST`)
    - ``coffin_violation_penalty``: paid for every widening in the campaign body, on top of its transition penalty (default :data:`~pyevolve.planning.steel.costs.COFFIN_VIOLATION_PENALTY`)
    - ``warmup_length``: the first ``warmup_length`` **slabs** of a campaign may widen (the warm-up ends early at the first narrowing step); ``None`` = unlimited
    - ``heat_size``: tonnes of liquid steel per heat (default 200); the slab sequence is cut into heats by :func:`split_into_heats`: one carbon content per heat, at most ``heat_size`` tonnes, and a roll change (new campaign) always starts a new heat
    - ``heat_waste_penalty``: paid per unused tonne of heat capacity (``heat_size`` minus the heat's tonnage, summed over all heats); 0 = heats are only reported, not scored (default :data:`~pyevolve.planning.steel.costs.HEAT_WASTE_PENALTY`)
    - ``carbon_change_penalty``: paid for every carbon change between consecutive heats of a campaign (a heat cannot mix carbon contents, so each one starts a new heat); ``None`` (default) = one full heat of waste, ``heat_size * heat_waste_penalty``, recomputed from the current values (:func:`~pyevolve.planning.steel.costs.carbon_change_penalty`)
    """  # noqa: E501

    max_weight: float = 2000
    roll_change_cost: float = ROLL_CHANGE_COST
    coffin_violation_penalty: float = COFFIN_VIOLATION_PENALTY
    warmup_length: Optional[int] = 5
    heat_size: float = 200
    heat_waste_penalty: float = HEAT_WASTE_PENALTY
    carbon_change_penalty: Optional[float] = None

    def __post_init__(self):
        if self.warmup_length is not None and self.warmup_length < 1:
            raise ValueError(f"warmup_length must be at least 1 or None, got {self.warmup_length}")
        if self.heat_size <= 0:
            raise ValueError(f"heat_size must be positive, got {self.heat_size}")


@dataclass(repr=False)
class CampaignResult:
    """Details of a campaign walk: ``total`` cost, ``campaigns`` (lists of order or slab indexes), coffin ``violations``, extra order ``splits`` (reported, not scored: :meth:`SlabOrders.count_splits`; always 0 for :class:`OrderCampaignModel`), number of ``heats``, ``heat_waste`` (unused heat capacity in tonnes) and ``carbon_changes`` (heats started by a carbon change).

    ``breakdown`` is the measured :class:`~pyevolve.planning.steel.costs.CostBreakdown`, ``components`` the cost terms ``{name: (amount, weight, cost)}`` (:func:`~pyevolve.planning.steel.costs.cost_components`) and :meth:`describe` shows the formula with the numbers.
    """  # noqa: E501

    total: float
    campaigns: list
    violations: int
    splits: int = 0
    heats: int = 0
    heat_waste: float = 0
    breakdown: CostBreakdown = None
    components: dict = None
    description: str = ""
    carbon_changes: int = 0

    def describe(self):
        """Return the cost formula with this sequence's numbers, e.g. ``"transitions 4120 + ... = 9558"``."""
        return self.description

    def __repr__(self):
        return (f"CampaignResult(total={self.total}, campaigns={len(self.campaigns)}, violations={self.violations}, "
                f"splits={self.splits}, heats={self.heats}, heat_waste={self.heat_waste:.0f}, "
                f"carbon_changes={self.carbon_changes})")


class ScoreCache:
    """Remember the scores of the ``maxsize`` most recently seen sequences (least recently used are dropped).

    A GA scores many sequences it has seen in the last generations (elites, children without crossover and mutation, converged populations); a hit returns the stored score instead of evaluating again, so results are identical.
    ``maxsize=0`` disables the cache.
    ``hits`` and ``misses`` count the lookups.
    The key is a copy of the sequence, so later in-place changes of the genome's list do not affect it.
    """  # noqa: E501

    def __init__(self, maxsize=1024):
        self.maxsize = maxsize
        self.scores = OrderedDict()
        self.hits = 0
        self.misses = 0

    def score(self, sequence, compute):
        """Return the stored score of ``sequence`` or ``compute(sequence)`` (then stored)."""
        if not self.maxsize:
            return compute(sequence)
        key = tuple(sequence)
        scores = self.scores
        if key in scores:
            scores.move_to_end(key)
            self.hits += 1
            return scores[key]
        self.misses += 1
        value = compute(sequence)
        scores[key] = value
        if len(scores) > self.maxsize:
            scores.popitem(last=False)
        return value

    def clear(self):
        """Forget every stored score (e.g. after changing the rules of a model)."""
        self.scores.clear()


def make_cached_evaluator(evaluator, maxsize=1024):
    """Wrap a genome evaluator ``evaluator(chromosome)`` with a :class:`ScoreCache` (available as ``.cache``).

    The evaluator must depend only on the chromosome's list (true for the evaluators of this module).
    """
    cache = ScoreCache(maxsize)

    def cached_evaluator(chromosome):
        return cache.score(chromosome.getInternalList(), lambda _: evaluator(chromosome))

    cached_evaluator.cache = cache
    return cached_evaluator


class _CampaignModel:
    """Order-to-order transition penalties and width changes shared by the campaign models.

    The pieces of an order must be identical: an order is represented by its first piece.
    :meth:`evaluator` remembers the scores of the ``cache_size`` most recently seen sequences (:class:`ScoreCache`, available as ``score_cache``; 0 disables it); :meth:`walk` and :meth:`details` always evaluate.
    Call ``score_cache.clear()`` after changing ``rules``.

    ``grade(slab)`` is the heat key: a heat holds one value of it, and a change of it between consecutive heats is a carbon change.
    By default it is the exact carbon content (:func:`carbon_content_of`); for data with grade labels and no carbon content pass :func:`grade_of` (and a transition cost without the hardness part, e.g. ``make_combined_penalty_cost(width=..., weights={"hardness": 0})``, since hardness is estimated from carbon).
    The model keeps it as ``grade``; pass ``model.grade`` to the heat crossovers, the heat mutator and the sorted initializator so they cut the same heats.
    """  # noqa: E501

    def __init__(self, slab_orders, rules=None, transition_cost=coffin_transition_cost, cache_size=1024,  # noqa: PLR0913
                 grade=carbon_content_of):
        slab_orders.require_identical_pieces(order_attributes(slab_orders.slabs, grade))
        self.slab_orders = slab_orders
        self.grade = grade
        self.rules = rules if rules is not None else CampaignRules()
        transition_cost = resolve_cost(transition_cost)
        heads = slab_orders.heads
        self.width_delta = [[b["width"] - a["width"] for b in heads] for a in heads]
        self.transition = [[transition_cost(a, b) for b in heads] for a in heads]
        self.slab_weight = [slab["weight"] for slab in slab_orders.slabs]
        self.slab_grade = [grade(slab) for slab in slab_orders.slabs]
        # an unlimited warm-up never ends by length
        self._warmup = self.rules.warmup_length if self.rules.warmup_length is not None else float("inf")
        self.score_cache = ScoreCache(cache_size)

    def distance_matrix(self, carbon_aware=True):
        """Return order-to-order distances for the distance-aware crossovers (GX, IGX, SCX, CSOX, SRX, CSRX, DPX, UHX, EAX, GPX2) as a list of rows.

        The distances are the pairwise part of the evaluator's cost: the ``transition`` penalties, plus with ``carbon_aware`` the expected cost of a carbon change under the rules (:func:`~pyevolve.planning.steel.costs.carbon_change_pair_cost`: the carbon change penalty and half a heat of waste) between orders of different carbon content.
        Roll changes and coffin violations depend on the position in the sequence, so they are left out.
        The transition costs see carbon only through the hardness penalty (at most 90 points, nothing for a change of up to 0.03 % C), while every carbon change starts a new heat; without the penalty these crossovers chain orders of similar width and thickness and mostly ignore carbon, which is often the larger part of the cost.
        A roll change between the two orders would make the carbon change free, but a crossover cannot know where the campaigns end.
        """  # noqa: E501
        if not carbon_aware:
            return [list(row) for row in self.transition]
        penalty = carbon_change_pair_cost(self.rules)
        grades = [self.grade(head) for head in self.slab_orders.heads]
        return [[cost + (penalty if grades[a] != grades[b] else 0) for b, cost in enumerate(row)]
                for a, row in enumerate(self.transition)]

    def walk(self, sequence):
        """Return the total cost of ``sequence``."""
        return self._walk(sequence, details=False)

    def details(self, sequence):
        """Return the :class:`CampaignResult` of ``sequence``."""
        return self._walk(sequence, details=True)

    def evaluator(self, chromosome):
        """Genome evaluator (bind the model's method: ``genome.evaluator.set(model.evaluator)``); cached."""
        return self.score_cache.score(chromosome.getInternalList(), self.walk)

    def _walk(self, sequence, details):
        """Measure ``sequence`` and return its total cost (:func:`campaign_cost`) or its :class:`CampaignResult`."""
        breakdown, campaigns, campaign_starts = self._measure(sequence, details)
        rules = self.rules
        # heats cost time: only when they are scored or reported
        if details or rules.heat_waste_penalty or carbon_change_penalty(rules):
            breakdown.heats, breakdown.heat_waste, breakdown.carbon_changes = self._heats(
                self._slab_sequence(sequence), campaign_starts)
        total = campaign_cost(breakdown, rules)
        if not details:
            return total
        return CampaignResult(total, campaigns, breakdown.violations, self._splits(sequence), breakdown.heats,
                              breakdown.heat_waste, breakdown, cost_components(breakdown, rules),
                              describe_cost(breakdown, rules), carbon_changes=breakdown.carbon_changes)

    def _measure(self, sequence, details):
        """Return ``(CostBreakdown without heats, campaigns or None, campaign start positions in the slabs)``."""
        raise NotImplementedError

    def _slab_sequence(self, sequence):
        """Return the slab sequence of ``sequence`` (for the heats)."""
        raise NotImplementedError

    def _splits(self, sequence):
        """Return the number of extra order splits of ``sequence`` (reported only)."""
        return 0

    def _heats(self, slab_sequence, campaign_starts):
        """Return ``(number of heats, unused tonnes, carbon changes)`` of a slab sequence; heats restart at ``campaign_starts``."""  # noqa: E501
        heat_size = self.rules.heat_size
        return _heat_stats(slab_sequence, self.slab_weight, self.slab_grade, heat_size, campaign_starts)


class OrderCampaignModel(_CampaignModel):
    """Campaign/coffin walk over a permutation of **order** indexes; campaigns break between orders.

    The pieces of an order share one width, so the warm-up (counted in slabs) is checked where an order starts.
    ``grade`` is the heat key (see :class:`_CampaignModel`).
    """

    def _slab_sequence(self, sequence):
        return self.slab_orders.expand(sequence)

    def _measure(self, sequence, details):
        rules, weights, pieces = self.rules, self.slab_orders.weights, self.slab_orders.pieces
        campaign_count, transitions = 1, 0
        campaigns = [[sequence[0]]] if details else None
        load = weights[sequence[0]]
        slabs = pieces[sequence[0]]  # slabs rolled so far in the current campaign
        position = slabs  # slabs rolled so far in the whole sequence
        campaign_starts = set()  # slab positions where a campaign starts
        in_body = False
        violations = 0
        for previous, current in zip(sequence, sequence[1:]):
            if load + weights[current] > rules.max_weight:
                campaign_count += 1
                load, slabs, in_body = weights[current], pieces[current], False
                campaign_starts.add(position)
                position += pieces[current]
                if details:
                    campaigns.append([current])
                continue
            position += pieces[current]
            load += weights[current]
            if details:
                campaigns[-1].append(current)
            if slabs >= self._warmup:
                in_body = True  # the current order starts after the warm-up slabs
            slabs += pieces[current]
            transitions += self.transition[previous][current]
            delta = self.width_delta[previous][current]
            if delta < 0:
                in_body = True
            elif delta > 0 and in_body:
                violations += 1
        return CostBreakdown(transitions, campaign_count, violations), campaigns, campaign_starts


class SlabCampaignModel(_CampaignModel):
    """Campaign/coffin walk over a permutation of **slab** indexes; orders may be split, campaigns break anywhere.

    Two consecutive slabs of the same order cost nothing (same width, thickness and carbon); splitting an order is not penalized, :meth:`details` only reports the number of splits.
    ``grade`` is the heat key (see :class:`_CampaignModel`).
    """  # noqa: E501

    def _slab_sequence(self, sequence):
        return sequence

    def _splits(self, sequence):
        return self.slab_orders.count_splits(sequence)

    def _measure(self, sequence, details):
        rules = self.rules
        order_of, weight = self.slab_orders.order_of_slab, self.slab_weight
        campaign_count, transitions = 1, 0
        campaigns = [[sequence[0]]] if details else None
        load = weight[sequence[0]]
        position = 1  # 0-based position in the campaign of the slab being added
        in_body = False
        violations = 0
        previous = order_of[sequence[0]]
        campaign_starts = set()  # positions in the sequence where a campaign starts
        for index, slab in enumerate(sequence[1:], start=1):
            current = order_of[slab]
            if load + weight[slab] > rules.max_weight:
                campaign_count += 1
                load, position, in_body = weight[slab], 1, False
                campaign_starts.add(index)
                if details:
                    campaigns.append([slab])
                previous = current
                continue
            load += weight[slab]
            if details:
                campaigns[-1].append(slab)
            if current != previous:
                if position >= self._warmup:
                    in_body = True
                transitions += self.transition[previous][current]
                delta = self.width_delta[previous][current]
                if delta < 0:
                    in_body = True
                elif delta > 0 and in_body:
                    violations += 1
            position += 1
            previous = current
        return CostBreakdown(transitions, campaign_count, violations), campaigns, campaign_starts


# ---------------------------------------------------------------------------------------------------------------
# Campaign profiles: the coffin shape of a sequence, slab by slab (for plots and reports)
# ---------------------------------------------------------------------------------------------------------------

WARMUP = "warm-up"
BODY = "body"


@dataclass
class ProfileSlab:
    """One slab of a :class:`CampaignProfile`.

    ``position`` is its 0-based place in the campaign, ``order`` its order index, ``heat`` the number of its heat in the whole sequence (0-based), ``phase`` :data:`WARMUP` or :data:`BODY` as the campaign model sees it, ``violation`` whether the model counts a coffin violation here (a widening in the body), ``heat_start`` whether a new heat starts with this slab and ``carbon_change`` whether that heat was started by a carbon change (a change of the model's heat key).
    ``grade`` is the slab's heat key (``model.grade``); ``carbon_content`` is ``None`` for a slab without a carbon content, and ``hardness`` is then its ``hardness_class`` if it has one (the WRoKS-SMC coils), else ``None``.
    """  # noqa: E501

    slab: int
    position: int
    order: int
    width: float
    thickness: float
    carbon_content: float
    weight: float
    hardness: float
    heat: int
    phase: str
    violation: bool = False
    heat_start: bool = False
    carbon_change: bool = False
    grade: object = None


@dataclass
class CampaignProfile:
    """One rolling campaign (between two roll changes): its ``slabs`` (:class:`ProfileSlab`, in rolling order), ``warmup_slabs`` (how many slabs are in the warm-up; the rest is the body, where widths must come down), ``violations``, ``weight`` (tonnes) and ``heats`` (heats in this campaign)."""  # noqa: E501

    index: int
    slabs: list
    warmup_slabs: int
    violations: int
    weight: float
    heats: int


def campaign_profiles(model, sequence):
    """Return the :class:`CampaignProfile` of every campaign of ``sequence`` under ``model``.

    ``model`` is a :class:`SlabCampaignModel` (``sequence`` = slab permutation) or an :class:`OrderCampaignModel` (``sequence`` = order permutation, expanded to slabs).
    The campaigns come from ``model.details(sequence)``; the warm-up / body phases and violations follow the model's own walk: a campaign starts in the warm-up, and enters the body at the first narrowing or when an order starts at or after ``rules.warmup_length`` slabs; from then on every widening is a violation.
    Heats are cut as in the evaluator (one carbon content, at most ``heat_size`` tonnes, a roll change starts a new heat).
    """  # noqa: E501
    result = model.details(sequence)
    slab_orders = model.slab_orders
    if isinstance(model, OrderCampaignModel):
        campaigns = [slab_orders.expand(campaign) for campaign in result.campaigns]
    else:
        campaigns = [list(campaign) for campaign in result.campaigns]
    slab_sequence = [slab for campaign in campaigns for slab in campaign]
    starts, position = [], 0
    for campaign in campaigns:
        starts.append(position)
        position += len(campaign)
    heat_of = [0] * len(slab_sequence)
    bounds = _heat_bounds(slab_sequence, model.slab_weight, model.slab_grade, model.rules.heat_size, set(starts[1:]))
    for number, (start, end, _) in enumerate(bounds):
        heat_of[start:end] = [number] * (end - start)

    slabs, order_of = slab_orders.slabs, slab_orders.order_of_slab
    profiles = []
    for index, (offset, campaign) in enumerate(zip(starts, campaigns)):
        records, in_body, previous = [], False, None
        for position, slab in enumerate(campaign):
            current, violation = order_of[slab], False
            if position and current != previous:  # the model only looks at order changes
                if position >= model._warmup:
                    in_body = True
                delta = model.width_delta[previous][current]
                if delta < 0:
                    in_body = True
                elif delta > 0 and in_body:
                    violation = True
            at = offset + position
            heat_start = position == 0 or heat_of[at] != heat_of[at - 1]
            carbon_change = position > 0 and heat_start and model.slab_grade[slab] != model.slab_grade[campaign[
                position - 1]]
            data = slabs[slab]
            carbon = data.get("carbon_content")
            records.append(ProfileSlab(
                slab=slab, position=position, order=current, width=data["width"], thickness=data["thickness_end"],
                carbon_content=carbon, weight=data["weight"],
                hardness=data.get("hardness_class") if carbon is None else brinell_hardness(data), heat=heat_of[at],
                phase=BODY if in_body else WARMUP, violation=violation, heat_start=heat_start,
                carbon_change=carbon_change, grade=model.slab_grade[slab]))
            previous = current
        profiles.append(CampaignProfile(
            index=index, slabs=records, warmup_slabs=sum(record.phase == WARMUP for record in records),
            violations=sum(record.violation for record in records), weight=sum(record.weight for record in records),
            heats=sum(record.heat_start for record in records)))
    return profiles


# ---------------------------------------------------------------------------------------------------------------
# GA operators for slab permutations that keep orders together
# ---------------------------------------------------------------------------------------------------------------


def _campaign_segments(length, campaign_starts):
    """Return ``(start, end)`` of the sequence parts between roll changes (every roll change starts a new heat)."""
    cuts = [0] + sorted(position for position in campaign_starts if 0 < position < length) + [length]
    return [(cuts[i], cuts[i + 1]) for i in range(len(cuts) - 1) if cuts[i] < cuts[i + 1]]


def _heat_bounds(slab_sequence, weight, grade, heat_size, campaign_starts=()):
    """Return the heats of a slab sequence as ``(start, end, tonnage)`` (positions, ``end`` exclusive).

    ``weight`` and ``grade`` are indexed by slab; see :func:`split_into_heats` for the rule.
    Only one tuple per heat is built, so this is the fast core used by the heat operators.
    """
    bounds = []
    append = bounds.append
    for segment_start, segment_end in _campaign_segments(len(slab_sequence), campaign_starts):
        heat_start = segment_start
        first = slab_sequence[segment_start]
        load, heat_grade = weight[first], grade[first]
        position = segment_start
        for slab in slab_sequence[segment_start + 1:segment_end]:
            position += 1
            slab_weight, slab_grade = weight[slab], grade[slab]
            if slab_grade != heat_grade or load + slab_weight > heat_size:
                append((heat_start, position, load))
                heat_start, load, heat_grade = position, slab_weight, slab_grade
            else:
                load += slab_weight
        append((heat_start, segment_end, load))
    return bounds


def _heat_stats(slab_sequence, weight, grade, heat_size, campaign_starts=()):
    """Return ``(number of heats, unused tonnes, carbon changes)`` of a slab sequence; the evaluator's lean version.

    A carbon change is a heat started because the grade changed (whether or not the previous heat was full); a heat started by a roll change (``campaign_starts``) is not one.
    The unused tonnes of every heat are collected and added with ``sum()`` (compensated float summation since Python 3.12), so the total does not depend on how the loop is written.
    """  # noqa: E501
    wastes = []
    append = wastes.append
    changes = 0
    for segment_start, segment_end in _campaign_segments(len(slab_sequence), campaign_starts):
        first = slab_sequence[segment_start]
        load, heat_grade = weight[first], grade[first]
        for slab in slab_sequence[segment_start + 1:segment_end]:
            slab_weight, slab_grade = weight[slab], grade[slab]
            if slab_grade != heat_grade:
                changes += 1
                append(heat_size - load if load < heat_size else 0.0)
                load, heat_grade = slab_weight, slab_grade
            elif load + slab_weight > heat_size:
                append(heat_size - load if load < heat_size else 0.0)
                load = slab_weight
            else:
                load += slab_weight
        append(heat_size - load if load < heat_size else 0.0)
    return len(wastes), sum(wastes), changes


def split_into_heats(slabs, slab_sequence, heat_size=200, grade=carbon_content_of, campaign_starts=()):
    """Cut a slab sequence into heats and return them as lists of slab indexes.

    Slabs are added to the current heat while they have the same ``grade(slab)`` (exact carbon content by default) and the heat stays at or below ``heat_size`` tonnes (the CSV ``weight`` column); otherwise a new heat starts.
    ``campaign_starts`` holds positions in the sequence where a roll change forces a new heat.
    A heat therefore never mixes carbon contents; a grade change only leaves the current heat underfilled.
    """  # noqa: E501
    weight = {slab: slabs[slab]["weight"] for slab in slab_sequence}
    grades = {slab: grade(slabs[slab]) for slab in slab_sequence}
    return [slab_sequence[start:end]
            for start, end, _ in _heat_bounds(slab_sequence, weight, grades, heat_size, campaign_starts)]


def make_heat_crossover(slab_orders, heat_size=200, grade=carbon_content_of, max_weight=None,  # noqa: PLR0913
                        distance_matrix=None, rest_sequence=None, insertion=None):
    """Return a heat-size aware crossover for slab permutations.

    For each child, the donor parent (mom for the sister, dad for the brother) is cut into heats (:func:`split_into_heats`) and a random run of consecutive heats is copied unchanged: the child inherits complete, single-grade, well-filled heats.
    The other slabs keep their sequence in the other parent, and the copied heats are inserted at a heat boundary of those slabs where the grade matches on both sides if possible, else on one side, else near the run's position in the donor.
    Heats are read off the child's sequence again by the evaluator, so a child never mixes carbon contents in a heat.
    With ``max_weight`` (the campaign tonnage of :class:`CampaignRules`) the donor's heats are cut at its roll changes like the evaluator cuts them (:func:`campaign_starts`), so a copied heat is a heat the evaluator also saw.
    The copied run usually cuts orders, so children have splits; :func:`make_order_heat_crossover` keeps every order whole.

    With a slab-to-slab ``distance_matrix`` (list of rows) the crossover also uses the costs (direct "heatIGX" in example 14, the slab version of :func:`make_order_heat_crossover` with a matrix).
    The other slabs are chained like IGX (``G1DListCrossoverIGX``): starting from the first of them in the other parent, always go to the nearest of the current slab's neighbours in either parent (copied heats left out).
    The copied heats go to the heat boundary where they add the least distance (``d(before, first) + d(last, after) - d(before, after)``); ties as above.

    The two steps can be chosen apart (the ablation of heatIGX): ``rest_sequence`` is ``"parent"`` (the sequence the rest has in the other parent) or ``"igx"`` (the IGX chain), ``insertion`` is ``"carbon"`` (the grade match decides, the distance is not looked at) or ``"distance"`` (the least added distance first).
    By default they follow ``distance_matrix``: ``("parent", "carbon")`` without it, ``("igx", "distance")`` with it; ``"igx"`` and ``"distance"`` raise ``ValueError`` without a matrix.
    The random draws are the same in every variant, so all four copy the same heats for the same seed.
    """  # noqa: E501
    sequence_rest, by_distance = _heat_variant(distance_matrix, rest_sequence, insertion)
    slabs = slab_orders.slabs
    weight = [slab["weight"] for slab in slabs]
    grade_of = [grade(slab) for slab in slabs]

    def child_of(donor, other):
        starts = _campaign_starts(donor, weight, max_weight) if max_weight is not None else ()
        heats = _heat_bounds(donor, weight, grade_of, heat_size, starts)
        if len(heats) < 2:
            return list(other)
        c1, c2 = rand_randint(0, len(heats)), rand_randint(0, len(heats))
        while c1 == c2:
            c2 = rand_randint(0, len(heats))
        c1, c2 = min(c1, c2), max(c1, c2)
        segment = donor[heats[c1][0]:heats[c2 - 1][1]]
        taken = set(segment)
        rest = [slab for slab in other if slab not in taken]
        if not rest:
            return segment
        rest = sequence_rest(rest, donor, taken, distance_matrix)
        target = min(heats[c1][0], len(rest))
        boundaries = {0, len(rest)}
        boundaries.update(end for _, end, _ in _heat_bounds(rest, weight, grade_of, heat_size))
        first, last = grade_of[segment[0]], grade_of[segment[-1]]

        def preference(boundary):
            matches = ((boundary > 0 and grade_of[rest[boundary - 1]] == first)
                       + (boundary < len(rest) and grade_of[rest[boundary]] == last))
            if not by_distance:
                return (-matches, abs(boundary - target), boundary)
            added = _added_distance(distance_matrix, rest[boundary - 1] if boundary > 0 else None, segment[0],
                                    segment[-1], rest[boundary] if boundary < len(rest) else None)
            return (added, -matches, abs(boundary - target), boundary)

        boundary = min(boundaries, key=preference)
        return rest[:boundary] + segment + rest[boundary:]

    def heat_crossover(genome, **args):
        mom, dad = args["mom"], args["dad"]
        mom_sequence, dad_sequence = mom.getInternalList(), dad.getInternalList()
        children = []
        for count, (parent, donor, other) in enumerate(((mom, mom_sequence, dad_sequence),
                                                        (dad, dad_sequence, mom_sequence)), start=1):
            if args["count"] < count:
                children.append(None)
                continue
            child = parent.clone()
            child.resetStats()
            child.setInternalList(child_of(donor, other))
            children.append(child)
        return tuple(children)

    return heat_crossover


def _grade_runs(order_sequence, grade_of_order):
    """Return the maximal runs of consecutive orders of one grade as ``(start, end)`` (``end`` exclusive)."""
    runs, start = [], 0
    for position in range(1, len(order_sequence) + 1):
        if (position == len(order_sequence)
                or grade_of_order[order_sequence[position]] != grade_of_order[order_sequence[start]]):
            runs.append((start, position))
            start = position
    return runs


def _heat_variant(distance_matrix, rest_sequence, insertion):
    """Check and default the ``rest_sequence`` and ``insertion`` of a heat crossover; return ``(sequence the rest, insert by distance)``.

    Without a matrix the defaults are ``("parent", "carbon")`` (heat), with one ``("igx", "distance")`` (heatIGX); ``"igx"`` and ``"distance"`` need the matrix.
    """  # noqa: E501
    if rest_sequence is None:
        rest_sequence = "parent" if distance_matrix is None else "igx"
    if insertion is None:
        insertion = "carbon" if distance_matrix is None else "distance"
    if rest_sequence not in ("parent", "igx"):
        raise ValueError(f"rest_sequence must be 'parent' or 'igx', got {rest_sequence!r}")
    if insertion not in ("carbon", "distance"):
        raise ValueError(f"insertion must be 'carbon' or 'distance', got {insertion!r}")
    if distance_matrix is None and (rest_sequence == "igx" or insertion == "distance"):
        raise ValueError("rest_sequence='igx' and insertion='distance' need a distance_matrix")
    return _chain_rest if rest_sequence == "igx" else _keep_rest, insertion == "distance"


def _keep_rest(rest, donor, taken, distance_matrix):
    """The rest of a heat crossover's child in its sequence in the other parent (``rest_sequence="parent"``)."""
    return rest


def _chain_rest(rest, donor, taken, distance_matrix):
    """The rest of a heat crossover's child chained like IGX (``rest_sequence="igx"``): from its first element, always to the nearest of the current one's neighbours in either parent (``taken`` left out)."""  # noqa: E501
    if len(rest) < 2:
        return rest
    return _igx_child(rest[0], [item for item in donor if item not in taken], rest, distance_matrix)


def _added_distance(distance_matrix, before, first, last, after):
    """Return the distance added by putting the run ``first`` ...
    ``last`` between ``before`` and ``after`` (``None`` = sequence end; 0 without a matrix).
    """
    if distance_matrix is None:
        return 0
    added = 0
    if before is not None:
        added += distance_matrix[before][first]
    if after is not None:
        added += distance_matrix[last][after]
    if before is not None and after is not None:
        added -= distance_matrix[before][after]
    return added


def make_order_heat_crossover(slab_orders, grade=carbon_content_of, distance_matrix=None, rest_sequence=None,
                              insertion=None):
    """Return a heat-aware crossover for slab permutations that never splits an order.

    Each parent is reduced to its order sequence (:func:`order_sequence_of`) and cut into carbon runs: maximal runs of consecutive orders of one ``grade(head slab)`` (the exact carbon content by default), the orders cast in a row of heats of one carbon content.
    For each child, a random run of consecutive carbon runs of the donor parent (mom for the sister, dad for the brother) is copied unchanged; the other orders keep their sequence in the other parent.
    The copied run is inserted between two orders of the rest where the grade matches on both sides if possible (inside a run of its own carbon content, so their heats merge), else on one side; ties go to the place where the width does not widen into or out of the run (the coffin body), then to the place nearest to the run's position in the donor.
    Children are expanded to slabs with every order as one block (its slabs in file order), so they have no splits, unlike :func:`make_heat_crossover`.

    With an order-to-order ``distance_matrix`` (list of rows, e.g. :meth:`OrderCampaignModel.distance_matrix`) the crossover also uses the costs (the "heatIGX" crossover of example 14).
    The other orders are chained like IGX (``G1DListCrossoverIGX``): starting from the first of them in the other parent, always go to the nearest of the current order's neighbours in either parent (copied run left out).
    The copied run goes where it adds the least distance (``d(before, first) + d(last, after) - d(before, after)``); ties as above.
    Without the matrix the rest keeps its sequence in the other parent and the grade match decides, so the costs of the links are never looked at.

    The two steps can be chosen apart (the ablation of heatIGX): ``rest_sequence`` is ``"parent"`` (the sequence the rest has in the other parent) or ``"igx"`` (the IGX chain), ``insertion`` is ``"carbon"`` (the grade match, then the width, decide; the distance is not looked at) or ``"distance"`` (the least added distance first).
    By default they follow ``distance_matrix``: ``("parent", "carbon")`` without it, ``("igx", "distance")`` with it; ``"igx"`` and ``"distance"`` raise ``ValueError`` without a matrix.
    The random draws are the same in every variant, so all four copy the same run for the same seed.
    """  # noqa: E501
    sequence_rest, by_distance = _heat_variant(distance_matrix, rest_sequence, insertion)
    heads = slab_orders.heads
    grade_of = [grade(head) for head in heads]
    width = [head["width"] for head in heads]

    def child_of(donor, other):
        runs = _grade_runs(donor, grade_of)
        if len(runs) < 2:
            return list(other)
        c1, c2 = rand_randint(0, len(runs)), rand_randint(0, len(runs))
        while c1 == c2:
            c2 = rand_randint(0, len(runs))
        c1, c2 = min(c1, c2), max(c1, c2)
        segment = donor[runs[c1][0]:runs[c2 - 1][1]]
        taken = set(segment)
        rest = [order for order in other if order not in taken]
        if not rest:
            return segment
        rest = sequence_rest(rest, donor, taken, distance_matrix)
        target = min(runs[c1][0], len(rest))
        first, last = segment[0], segment[-1]

        def preference(boundary):
            before = rest[boundary - 1] if boundary > 0 else None
            after = rest[boundary] if boundary < len(rest) else None
            matches = ((before is not None and grade_of[before] == grade_of[first])
                       + (after is not None and grade_of[after] == grade_of[last]))
            narrowing = ((before is None or width[before] >= width[first])
                         + (after is None or width[last] >= width[after]))
            if not by_distance:
                return (-matches, -narrowing, abs(boundary - target), boundary)
            added = _added_distance(distance_matrix, before, first, last, after)
            return (added, -matches, -narrowing, abs(boundary - target), boundary)

        boundary = min(range(len(rest) + 1), key=preference)
        return rest[:boundary] + segment + rest[boundary:]

    def order_heat_crossover(genome, **args):
        mom, dad = args["mom"], args["dad"]
        mom_orders = order_sequence_of(slab_orders, mom.getInternalList())
        dad_orders = order_sequence_of(slab_orders, dad.getInternalList())
        children = []
        for count, (parent, donor, other) in enumerate(((mom, mom_orders, dad_orders),
                                                        (dad, dad_orders, mom_orders)), start=1):
            if args["count"] < count:
                children.append(None)
                continue
            child = parent.clone()
            child.resetStats()
            child.setInternalList(slab_orders.expand(child_of(donor, other)))
            children.append(child)
        return tuple(children)

    return order_heat_crossover


def _move_behind(sequence, moving, anchor):
    """Move the slabs ``moving`` (in that order) right behind slab ``anchor``, in place."""
    taken = set(moving)
    rest = [slab for slab in sequence if slab not in taken]
    position = rest.index(anchor) + 1
    sequence[:] = rest[:position] + moving + rest[position:]


def campaign_starts(slabs, slab_sequence, max_weight):
    """Return the positions in a slab sequence where a new campaign starts (position 0 excluded).

    Same rule as :class:`SlabCampaignModel`: a new campaign starts when the next slab would push the campaign's tonnage above ``max_weight``.
    """  # noqa: E501
    return _campaign_starts(slab_sequence, {slab: slabs[slab]["weight"] for slab in slab_sequence}, max_weight)


def _campaign_starts(slab_sequence, weight, max_weight):
    """:func:`campaign_starts` with ``weight`` indexed by slab."""
    starts = set()
    load = None
    for position, slab in enumerate(slab_sequence):
        slab_weight = weight[slab]
        if load is not None and load + slab_weight > max_weight:
            starts.add(position)
            load = 0
        load = (load or 0) + slab_weight
    return starts


def _heat_context(sequence, settings):
    """Cut ``sequence`` into heats and describe them for the heat mutator moves."""
    weight, max_weight = settings["weight"], settings["max_weight"]
    starts = _campaign_starts(sequence, weight, max_weight) if max_weight is not None else set()
    bounds = _heat_bounds(sequence, weight, settings["grade_of"], settings["heat_size"], starts)
    heats = [sequence[start:end] for start, end, _ in bounds]
    loads = [load for _, _, load in bounds]
    campaign, campaign_load, current = [], {}, 0
    for start, _, load in bounds:
        if start in starts:
            current += 1
        campaign.append(current)
        campaign_load[current] = campaign_load.get(current, 0) + load
    slack = None
    if max_weight is not None:
        slack = {index: max_weight - load for index, load in campaign_load.items()}
    return {"heats": heats, "loads": loads, "campaign": campaign, "slack": slack}


def _top_up_heat(sequence, context, settings):
    """Top up a random underfilled heat with same-grade slabs; return success.

    Donor slabs come from the same campaign first, then from the lightest other heats; with campaign rules a slab from another campaign is only taken while the target campaign stays within ``max_weight``.
    """  # noqa: E501
    heats, loads, campaign, slack = context["heats"], context["loads"], context["campaign"], context["slack"]
    weight, grade_of, heat_size = settings["weight"], settings["grade_of"], settings["heat_size"]
    lightest = {}
    for heat in heats:
        heat_grade = grade_of[heat[0]]
        lightest[heat_grade] = min(lightest.get(heat_grade, heat_size), min(weight[slab] for slab in heat))
    underfilled = [index for index, heat in enumerate(heats) if heat_size - loads[index] >= lightest[grade_of[heat[0]]]]
    if not underfilled:
        return False
    target = underfilled[rand_randrange(len(underfilled))]
    target_grade, capacity = grade_of[heats[target][0]], heat_size - loads[target]
    room = slack[campaign[target]] if slack is not None else float("inf")  # for slabs from other campaigns
    donors = [index for index, heat in enumerate(heats) if index != target and grade_of[heat[0]] == target_grade]
    donors.sort(key=lambda index: (campaign[index] != campaign[target], loads[index]))
    moved = []
    for index in donors:
        same_campaign = campaign[index] == campaign[target]
        for slab in heats[index]:
            if weight[slab] <= capacity and (same_campaign or weight[slab] <= room):
                moved.append(slab)
                capacity -= weight[slab]
                if not same_campaign:
                    room -= weight[slab]
    if moved:
        _move_behind(sequence, moved, heats[target][-1])
    return bool(moved)


def _move_heat_to_partner(sequence, context, grade_of):
    """Move a random heat right behind a random other heat of the same grade, in the same campaign if possible."""
    heats, campaign = context["heats"], context["campaign"]
    moving = rand_randrange(len(heats))
    partners = [index for index, heat in enumerate(heats)
                if index != moving and grade_of[heat[0]] == grade_of[heats[moving][0]]]
    same_campaign = [index for index in partners if campaign[index] == campaign[moving]]
    partners = same_campaign or partners
    if not partners:
        return False
    _move_behind(sequence, heats[moving], heats[partners[rand_randrange(len(partners))]][-1])
    return True


def make_heat_mutator(slab_orders, heat_size=200, grade=carbon_content_of, move_share=0.5, campaign_rules=None):
    """Return a heat-aware mutator for slab permutations that tries to fill underfilled heats.

    With probability ``pmut`` it cuts the sequence into heats (:func:`split_into_heats`) and applies one move:

    - **top up** (probability ``1 - move_share``): pick a random underfilled heat (one more slab of its grade would still fit) and move same-grade slabs from other heats right behind it while it stays at or below ``heat_size``; the slabs come from the same campaign first, then from the lightest other heats, so small leftover heats disappear
    - **move heat** (probability ``move_share``): move a random heat right behind a random other heat of the same grade (in the same campaign if there is one), so the two can merge

    With ``campaign_rules`` (the evaluator's :class:`CampaignRules`) the mutator is campaign-aware: it cuts heats at roll changes like the evaluator (:func:`campaign_starts`), takes ``heat_size`` from the rules, prefers moves inside a campaign (they keep every campaign's tonnage, so roll changes stay where they are) and takes slabs from another campaign only while the target campaign stays within ``max_weight``.

    Returns the number of mutations (0 or 1); the evaluator decides whether a move pays off (it may split orders or break the coffin shape).
    """  # noqa: E501
    slabs = slab_orders.slabs
    settings = {
        "weight": [slab["weight"] for slab in slabs],
        "grade_of": [grade(slab) for slab in slabs],
        "heat_size": campaign_rules.heat_size if campaign_rules is not None else heat_size,
        "max_weight": campaign_rules.max_weight if campaign_rules is not None else None,
    }

    @mutation_unit("genome")
    def heat_mutator(genome, **args):
        if not randomFlipCoin(args["pmut"]):
            return 0
        sequence = genome.genomeList
        context = _heat_context(sequence, settings)
        if rand_random() < move_share:
            return int(_move_heat_to_partner(sequence, context, settings["grade_of"]))
        return int(_top_up_heat(sequence, context, settings))

    return heat_mutator


def descending_width(slab):
    """Default sort key inside a group of :func:`make_sorted_initializator`: wide slabs first."""
    return -slab["width"]


def make_sorted_initializator(slab_orders, sorted_share=0.2, unit="order", group=carbon_content_of,
                              key=descending_width):
    """Return an initializator that seeds a share of the population with sorted sequences.

    With probability ``sorted_share`` an individual is sorted: the orders are grouped by ``group(head slab)`` (by default the exact carbon content, the grade of the heats, so a sorted individual has few carbon changes), the groups are put in a random order (so sorted individuals differ), and inside a group the orders are sorted by ``key(head slab)`` (descending width by default, the coffin's body; ties keep a random order).
    Otherwise the orders are put in a random order.

    ``unit`` is the genome's alphabet: ``"order"`` for a permutation of order indexes (:class:`OrderCampaignModel`, :func:`make_order_sequence_cost`), ``"slab"`` for a permutation of slab indexes with every order as one block (:class:`SlabCampaignModel`).
    Use a ``sorted_share`` below 1, or every individual of the same group order is identical.
    """  # noqa: E501
    if unit not in ("order", "slab"):
        raise ValueError(f"unit must be 'order' or 'slab', got {unit!r}")
    heads = slab_orders.heads
    groups = {}
    for order, head in enumerate(heads):
        groups.setdefault(group(head), []).append(order)
    group_names = list(groups)

    def sorted_order_sequence():
        sequence = []
        for name in rand_sample(group_names, len(group_names)):
            members = rand_sample(groups[name], len(groups[name]))  # random tie order; sorted() is stable
            sequence.extend(sorted(members, key=lambda order: key(heads[order])))
        return sequence

    def sorted_initializator(genome, **args):
        if randomFlipCoin(sorted_share):
            orders = sorted_order_sequence()
        else:
            orders = rand_sample(range(len(heads)), len(heads))
        genome.setInternalList(orders if unit == "order" else slab_orders.expand(orders))

    return sorted_initializator


def make_order_block_initializator(slab_orders):
    """Return an initializator for a slab permutation: the orders in a random order, each as one block."""
    orders = slab_orders.orders

    def order_block_initializator(genome, **args):
        shuffled = rand_sample(orders, len(orders))
        genome.setInternalList([slab for members in shuffled for slab in members])

    return order_block_initializator


def make_block_move_mutator(slab_orders):
    """Return a mutator for a slab permutation that moves a run of same-order slabs to another position.

    With probability ``pmut`` it takes the run around a random position and reinserts it at a random position; returns the number of mutations (0 or 1).
    """  # noqa: E501
    order_of_slab = slab_orders.order_of_slab

    @mutation_unit("genome")
    def block_move_mutator(genome, **args):
        if not randomFlipCoin(args["pmut"]):
            return 0
        sequence = genome.genomeList
        start = end = rand_randrange(len(sequence))
        order = order_of_slab[sequence[start]]
        while start > 0 and order_of_slab[sequence[start - 1]] == order:
            start -= 1
        while end + 1 < len(sequence) and order_of_slab[sequence[end + 1]] == order:
            end += 1
        block = sequence[start:end + 1]
        del sequence[start:end + 1]
        target = rand_randint(0, len(sequence))
        sequence[target:target] = block
        return 1

    return block_move_mutator


class _RunList:
    """The list of runs that :func:`make_run_mutator` hands to a permutation mutator in place of the genome."""

    def __init__(self, length):
        self.genomeList = list(range(length))

    def __len__(self):
        return len(self.genomeList)

    def __getitem__(self, key):
        return self.genomeList[key]

    def __setitem__(self, key, value):
        self.genomeList[key] = value


def make_run_mutator(slab_orders, mutator=G1DListMutatorInsertion):
    """Return a mutator for a slab permutation that applies a permutation mutator to its runs of one order.

    The slab sequence is cut into runs of consecutive slabs of one order (:meth:`SlabOrders.runs`), ``mutator`` (any permutation mutator of ``pyevolve.perturbations.permutation``, by default ISM, ``G1DListMutatorInsertion``) permutes the runs, and the runs are joined back into slabs.
    It therefore never splits an order, and it keeps the splits a sequence already has (a split order is two runs), so it acts the same way in direct and order mode.
    With ISM it moves one run between two others: :func:`make_block_move_mutator` without the moves that put the run inside another order.
    Returns the mutator's count (0 or 1); a sequence of a single run is left unchanged.
    """  # noqa: E501

    @mutation_unit("genome")
    def run_mutator(genome, **args):
        runs = slab_orders.runs(genome.genomeList)
        if len(runs) < 2:
            return 0
        permuted = _RunList(len(runs))
        mutations = mutator(permuted, **args)
        if mutations:
            genome.genomeList[:] = [slab for run in permuted.genomeList for slab in runs[run]]
        return mutations

    return run_mutator


def order_sequence_of(slab_orders, slab_sequence):
    """Return the orders of a slab sequence in the order of their first slab (each order once)."""
    order_of_slab = slab_orders.order_of_slab
    seen = set()
    sequence = []
    for slab in slab_sequence:
        order = order_of_slab[slab]
        if order not in seen:
            seen.add(order)
            sequence.append(order)
    return sequence


def make_order_crossover(slab_orders, crossover=G1DListCrossoverOX, distance_matrix=None):
    """Return a crossover for slab permutations that never splits an order.

    Each parent is reduced to its order sequence (an order sits where its first slab is, see :func:`order_sequence_of`), the order sequences are recombined by ``crossover`` (any permutation crossover for ``G1DList``, e.g. ``G1DListCrossoverOX``, ``G1DListCrossoverPMX``, ``G1DListCrossoverEdge``), and the children are expanded back to slabs with every order as one block (its slabs in file order).
    Children therefore have no splits, even if a parent had some; splits only come from mutators such as ``G1DListMutatorInsertion``.

    Distance-aware crossovers (``G1DListCrossoverGreedy``, ``G1DListCrossoverIGX``, ``G1DListCrossoverSequentialConstructive``) need an order-to-order ``distance_matrix`` (list of rows), e.g. the ``transition`` matrix of a campaign model; it is set as ``distance_matrix_list`` on the order genomes.
    """  # noqa: E501
    order_count = len(slab_orders)

    def as_order_genome(slab_genome):
        order_genome = G1DList.G1DList(order_count)
        order_genome.setInternalList(order_sequence_of(slab_orders, slab_genome.getInternalList()))
        if distance_matrix is not None:
            order_genome.setParams(distance_matrix_list=distance_matrix)
        return order_genome

    def order_crossover(genome, **args):
        mom, dad = args["mom"], args["dad"]
        order_mom, order_dad = as_order_genome(mom), as_order_genome(dad)
        order_children = crossover(order_mom, **{**args, "mom": order_mom, "dad": order_dad})
        children = []
        for order_child, parent in zip(order_children, (mom, dad)):
            if order_child is None:
                children.append(None)
                continue
            child = parent.clone()
            child.resetStats()
            child.setInternalList(slab_orders.expand(order_child.getInternalList()))
            children.append(child)
        return tuple(children)

    return order_crossover
