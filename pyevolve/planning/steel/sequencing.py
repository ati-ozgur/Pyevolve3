"""Sequencing steel slabs with a GA, without a TSP file.

- evaluators for permutation genomes (``G1DList``): :func:`make_slab_sequence_cost` (slab permutation),
  :func:`make_order_sequence_cost` (order permutation), both summing a transition cost along an open path
- rolling campaigns with the coffin shape: :class:`CampaignRules`, :class:`OrderCampaignModel` (order permutation)
  and :class:`SlabCampaignModel` (slab permutation, orders may be split)
- operators for slab permutations that keep orders together: :func:`make_order_block_initializator`,
  :func:`make_block_move_mutator`
- :func:`make_order_crossover`: any permutation crossover (OX by default) applied to the parents' order sequences;
  the children keep every order as one block
- :func:`make_sorted_initializator` seeds part of the population with coffin-friendly sorted sequences (carbon
  groups in a random order, descending width inside a group), for order or slab permutations
"""

from random import randint as rand_randint
from random import randrange as rand_randrange
from random import sample as rand_sample

from pyevolve.perturbations.CrossoverG1DListTspPermutations import G1DListCrossoverOX
from pyevolve.planning.steel.costs import (
    combined_penalty_transition_cost,
    make_combined_penalty_cost,
    make_width_penalty_cost,
    resolve_cost,
)
from pyevolve.representations import G1DList
from pyevolve.Util import randomFlipCoin

__all__ = [
    "make_order_crossover",
    "order_sequence_of",
    "carbon_group_of",
    "descending_width",
    "make_sorted_initializator",
    "CampaignResult",
    "CampaignRules",
    "OrderCampaignModel",
    "SlabCampaignModel",
    "coffin_transition_cost",
    "make_block_move_mutator",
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

    The cost inside the orders is a constant, the order-to-order costs (last piece -> first piece) are precomputed,
    so the score equals :func:`sequence_cost` of the expanded slab sequence even when the pieces of an order differ.
    """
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

#: Transition penalty inside a campaign: the article's tables, with widening looked up like narrowing because the
#: coffin rule of :class:`CampaignRules` decides when widening is acceptable.
coffin_transition_cost = make_combined_penalty_cost(width=make_width_penalty_cost(outward_factor=1))


class CampaignRules:
    """Rolling campaign rules used by :class:`OrderCampaignModel` and :class:`SlabCampaignModel`.

    - ``max_weight``: a new campaign starts when the next order/slab would push the campaign above it (same unit as
      the CSV ``weight`` column)
    - ``roll_change_cost``: paid once per campaign; there is no transition penalty across a roll change
    - ``coffin_violation_penalty``: paid for every widening in the campaign body, on top of its transition penalty
    - ``warmup_length``: the first ``warmup_length`` **slabs** of a campaign may widen (the warm-up ends early at
      the first narrowing step); ``None`` = unlimited
    - ``split_penalty``: paid by :class:`SlabCampaignModel` every time an order that already appeared earlier in
      the sequence starts a new run of slabs (the splits counted by :meth:`SlabOrders.count_splits`; an order that
      continues right after a campaign break is still one run); 0 = splitting is free
    """

    def __init__(self, max_weight=2000, roll_change_cost=200, coffin_violation_penalty=1000, warmup_length=5,
                 split_penalty=0):
        if warmup_length is not None and warmup_length < 1:
            raise ValueError(f"warmup_length must be at least 1 or None, got {warmup_length}")
        self.max_weight = max_weight
        self.roll_change_cost = roll_change_cost
        self.coffin_violation_penalty = coffin_violation_penalty
        self.warmup_length = warmup_length
        self.split_penalty = split_penalty

    def __repr__(self):
        return (f"CampaignRules(max_weight={self.max_weight}, roll_change_cost={self.roll_change_cost}, "
                f"coffin_violation_penalty={self.coffin_violation_penalty}, warmup_length={self.warmup_length}, "
                f"split_penalty={self.split_penalty})")


class CampaignResult:
    """Details of a campaign walk: ``total`` cost, ``campaigns`` (lists of order or slab indexes), coffin
    ``violations`` and extra order ``splits`` (always 0 for :class:`OrderCampaignModel`)."""

    def __init__(self, total, campaigns, violations, splits=0):
        self.total = total
        self.campaigns = campaigns
        self.violations = violations
        self.splits = splits

    def __repr__(self):
        return (f"CampaignResult(total={self.total}, campaigns={len(self.campaigns)}, violations={self.violations}, "
                f"splits={self.splits})")


class _CampaignModel:
    """Order-to-order transition penalties and width changes shared by the campaign models.

    The pieces of an order must be identical: an order is represented by its first piece.
    """

    def __init__(self, slab_orders, rules=None, transition_cost=coffin_transition_cost):
        slab_orders.require_identical_pieces()
        self.slab_orders = slab_orders
        self.rules = rules if rules is not None else CampaignRules()
        transition_cost = resolve_cost(transition_cost)
        heads = slab_orders.heads
        self.width_delta = [[b["width"] - a["width"] for b in heads] for a in heads]
        self.transition = [[transition_cost(a, b) for b in heads] for a in heads]
        self.slab_weight = [slab["weight"] for slab in slab_orders.slabs]
        # an unlimited warm-up never ends by length
        self._warmup = self.rules.warmup_length if self.rules.warmup_length is not None else float("inf")

    def walk(self, sequence):
        """Return the total cost of ``sequence``."""
        return self._walk(sequence, details=False)

    def details(self, sequence):
        """Return the :class:`CampaignResult` of ``sequence``."""
        return self._walk(sequence, details=True)

    def evaluator(self, chromosome):
        """Genome evaluator (bind the model's method: ``genome.evaluator.set(model.evaluator)``)."""
        return self._walk(chromosome.getInternalList(), details=False)

    def _walk(self, sequence, details):
        raise NotImplementedError


class OrderCampaignModel(_CampaignModel):
    """Campaign/coffin walk over a permutation of **order** indexes; campaigns break between orders.

    The pieces of an order share one width, so the warm-up (counted in slabs) is checked where an order starts.
    """

    def _walk(self, sequence, details):
        rules, weights, pieces = self.rules, self.slab_orders.weights, self.slab_orders.pieces
        total = rules.roll_change_cost
        campaigns = [[sequence[0]]] if details else None
        load = weights[sequence[0]]
        slabs = pieces[sequence[0]]  # slabs rolled so far in the current campaign
        in_body = False
        violations = 0
        for previous, current in zip(sequence, sequence[1:]):
            if load + weights[current] > rules.max_weight:
                total += rules.roll_change_cost
                load, slabs, in_body = weights[current], pieces[current], False
                if details:
                    campaigns.append([current])
                continue
            load += weights[current]
            if details:
                campaigns[-1].append(current)
            if slabs >= self._warmup:
                in_body = True  # the current order starts after the warm-up slabs
            slabs += pieces[current]
            total += self.transition[previous][current]
            delta = self.width_delta[previous][current]
            if delta < 0:
                in_body = True
            elif delta > 0 and in_body:
                total += rules.coffin_violation_penalty
                violations += 1
        return CampaignResult(total, campaigns, violations) if details else total


class SlabCampaignModel(_CampaignModel):
    """Campaign/coffin walk over a permutation of **slab** indexes; orders may be split, campaigns break anywhere.

    Two consecutive slabs of the same order cost nothing (same width, thickness and carbon).
    Every extra run of an already seen order costs ``rules.split_penalty``.
    """

    def _walk(self, sequence, details):  # noqa: C901 - one pass, kept flat for speed
        rules = self.rules
        order_of, weight = self.slab_orders.order_of_slab, self.slab_weight
        total = rules.roll_change_cost
        campaigns = [[sequence[0]]] if details else None
        load = weight[sequence[0]]
        position = 1  # 0-based position in the campaign of the slab being added
        in_body = False
        violations = 0
        splits = 0
        previous = order_of[sequence[0]]
        seen = [False] * len(self.slab_orders)
        seen[previous] = True
        for slab in sequence[1:]:
            current = order_of[slab]
            if current != previous:  # a new run of slabs starts
                if seen[current]:
                    splits += 1
                    total += rules.split_penalty
                else:
                    seen[current] = True
            if load + weight[slab] > rules.max_weight:
                total += rules.roll_change_cost
                load, position, in_body = weight[slab], 1, False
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
                total += self.transition[previous][current]
                delta = self.width_delta[previous][current]
                if delta < 0:
                    in_body = True
                elif delta > 0 and in_body:
                    total += rules.coffin_violation_penalty
                    violations += 1
            position += 1
            previous = current
        return CampaignResult(total, campaigns, violations, splits) if details else total


# ---------------------------------------------------------------------------------------------------------------
# GA operators for slab permutations that keep orders together
# ---------------------------------------------------------------------------------------------------------------


def carbon_group_of(slab):
    """Default sort group of :func:`make_sorted_initializator`: the slab's ``carbon_group``."""
    return slab["carbon_group"]


def descending_width(slab):
    """Default sort key inside a group of :func:`make_sorted_initializator`: wide slabs first."""
    return -slab["width"]


def make_sorted_initializator(slab_orders, sorted_share=0.2, unit="order", group=carbon_group_of,
                              key=descending_width):
    """Return an initializator that seeds a share of the population with sorted sequences.

    With probability ``sorted_share`` an individual is sorted: the orders are grouped by ``group(head slab)``, the
    groups are put in a random order (so sorted individuals differ), and inside a group the orders are sorted by
    ``key(head slab)`` (descending width by default, the coffin's body; ties keep a random order).
    Otherwise the orders are put in a random order.

    ``unit`` is the genome's alphabet: ``"order"`` for a permutation of order indexes (:class:`OrderCampaignModel`,
    :func:`make_order_sequence_cost`), ``"slab"`` for a permutation of slab indexes with every order as one block
    (:class:`SlabCampaignModel`).
    Use a ``sorted_share`` below 1, or every individual of the same group order is identical.
    """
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

    With probability ``pmut`` it takes the run around a random position and reinserts it at a random position;
    returns the number of mutations (0 or 1).
    """
    order_of_slab = slab_orders.order_of_slab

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

    Each parent is reduced to its order sequence (an order sits where its first slab is, see
    :func:`order_sequence_of`), the order sequences are recombined by ``crossover`` (any permutation crossover for
    ``G1DList``, e.g. ``G1DListCrossoverOX``, ``G1DListCrossoverPMX``, ``G1DListCrossoverEdge``), and the children
    are expanded back to slabs with every order as one block (its slabs in file order).
    Children therefore have no splits, even if a parent had some; splits only come from mutators such as
    ``G1DListMutatorInsertion`` and survive only when they pay off (see ``CampaignRules.split_penalty``).

    Distance-aware crossovers (``G1DListCrossoverGreedy``, ``G1DListCrossoverIGX``,
    ``G1DListCrossoverSequentialConstructive``) need an order-to-order ``distance_matrix`` (list of rows), e.g. the
    ``transition`` matrix of a campaign model; it is set as ``distance_matrix_list`` on the order genomes.
    """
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
