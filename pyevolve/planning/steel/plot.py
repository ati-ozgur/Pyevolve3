"""Coffin-shape figures of rolling campaigns (needs matplotlib: the ``graph`` extra).

Every slab is drawn as a horizontal line as wide as the slab, in rolling order from a roll change at the top down to the next roll change, so a good campaign looks like a coffin: a short warm-up that may widen, then a long body whose width comes down.
The phases are the campaign model's own (:func:`~pyevolve.planning.steel.sequencing.campaign_profiles`): the warm-up ends at the first narrowing or at the first order starting after ``warmup_length`` slabs, and every widening in the body is a coffin violation.

- :func:`draw_campaign`: one campaign, with brackets for the warm-up and the body and the roll changes
- :func:`draw_schedule`: every campaign of a sequence side by side
- :func:`draw_comparison`: one campaign of several runs side by side (e.g. the best run of every crossover)

Options shared by all three:

- ``color_by``: what the line color shows, one of :data:`COLOR_OPTIONS`: ``carbon`` (carbon content, the default; slabs without a carbon content, such as the external datasets, are colored by ``grade`` instead), ``hardness`` (as-cast Brinell hardness; for slabs without a carbon content their hardness class, if they have one), ``thickness``, ``weight``, ``grade`` (one color per heat key value, the model's ``grade``), ``heat`` (alternating colors per heat), ``order`` (alternating colors per order), ``phase`` (warm-up / body) or ``none``
- ``y``: ``"slab"`` (one row per slab) or ``"tonnes"`` (row height = slab weight, the y axis is rolled tonnage)
- ``mark_violations``: coffin violations get a red edge and a red marker on their left
- ``heat_lines``: a dashed line between heats, a solid dark one where a heat starts because the carbon content changes
- ``outline``: the grey outline of the coffin
- ``warmup_line``: a dotted line where the body starts
- ``zoom`` (default ``True``): exaggerate the width differences (the narrowest slab is drawn at 40 % of the widest, as in the hand-drawn coffin figures); ``False`` draws true widths

matplotlib is imported inside the functions, so importing this module does not need it.
"""  # noqa: E501

import math

from pyevolve.planning.steel.sequencing import BODY, WARMUP, campaign_profiles

__all__ = [
    "COLOR_OPTIONS",
    "draw_campaign",
    "draw_comparison",
    "draw_schedule",
]

VIOLATION_COLOR = "#d62728"
PHASE_COLORS = {WARMUP: "#f28e2b", BODY: "#4e79a7"}
PLAIN_COLOR = "#3b3b3b"
OUTLINE_COLOR = "0.45"
#: ``color_by`` -> (label, ProfileSlab attribute, colormap) of the continuous colorings
CONTINUOUS_COLORS = {
    "carbon": ("carbon content (%)", "carbon_content", "viridis"),
    "hardness": ("as-cast hardness (HB)", "hardness", "plasma"),
    "thickness": ("thickness (mm)", "thickness", "cividis"),
    "weight": ("slab weight (t)", "weight", "YlOrBr"),
}
#: ``color_by`` -> (label, ProfileSlab attribute) of the categorical colorings
CATEGORICAL_COLORS = {
    "grade": ("grade", "grade"),
    "heat": ("heat", "heat"),
    "order": ("order", "order"),
    "phase": ("phase", "phase"),
}
COLOR_OPTIONS = tuple(CONTINUOUS_COLORS) + tuple(CATEGORICAL_COLORS) + ("none",)
Y_OPTIONS = ("slab", "tonnes")
BAR_SHARE = 0.7  # share of a row the slab's line fills; the rest is the gap between lines


class _Colors:
    """The colors of ``color_by`` for a set of slabs (shared by all panels of a figure) and their key."""

    def __init__(self, color_by, slabs):
        if color_by not in COLOR_OPTIONS:
            raise ValueError(f"color_by must be one of {COLOR_OPTIONS}, got {color_by!r}")
        from matplotlib import colormaps, colors

        hardness_classes = False
        if color_by in ("carbon", "hardness") and any(getattr(slab, "carbon_content", 0) is None for slab in slabs):
            if color_by == "carbon":
                color_by = "grade"  # no carbon content (external datasets): their grade labels instead
            elif any(slab.hardness is None for slab in slabs):
                raise ValueError("color_by='hardness' needs slabs with a carbon content or a hardness class; use "
                                 "'grade'")
            else:
                hardness_classes = True  # the hardness class of the data (WRoKS-SMC)
        self.color_by = color_by
        self.norm = self.cmap = None
        self.categories = {}
        if color_by in CONTINUOUS_COLORS:
            self.label, self.attribute, cmap = CONTINUOUS_COLORS[color_by]
            if hardness_classes:
                self.label = "hardness class"
            values = [getattr(slab, self.attribute) for slab in slabs]
            low, high = min(values), max(values)
            self.norm = colors.Normalize(low, high if high > low else low + 1)
            self.cmap = colormaps[cmap]
        elif color_by == "phase":
            self.label, self.attribute = CATEGORICAL_COLORS[color_by]
            self.categories = dict(PHASE_COLORS)
        elif color_by == "grade":
            self.label, self.attribute = CATEGORICAL_COLORS[color_by]
            palette = colormaps["tab10"].colors
            grades = sorted({slab.grade for slab in slabs}, key=str)
            self.categories = {grade: palette[index % len(palette)] for index, grade in enumerate(grades)}
        elif color_by in CATEGORICAL_COLORS:
            self.label, self.attribute = CATEGORICAL_COLORS[color_by]
            self.palette = colormaps["tab10"].colors  # heat / order: neighbours differ, the numbers mean nothing
        else:
            self.label, self.attribute = None, None

    def __call__(self, slab):
        if self.cmap is not None:
            return self.cmap(self.norm(getattr(slab, self.attribute)))
        if self.categories:
            return self.categories[getattr(slab, self.attribute)]
        if self.attribute is not None:
            return self.palette[getattr(slab, self.attribute) % len(self.palette)]
        return PLAIN_COLOR

    def add_key(self, fig, axes, mark_violations, heat_lines, warmup_line):
        """Add a colorbar (continuous colors) and a legend of the categories and line styles to ``fig``."""
        from matplotlib.cm import ScalarMappable
        from matplotlib.lines import Line2D
        from matplotlib.patches import Patch

        if self.cmap is not None:
            fig.colorbar(ScalarMappable(self.norm, self.cmap), ax=axes, shrink=0.6, label=self.label)
        handles = [Patch(color=color, label=key) for key, color in list(self.categories.items())[:20]]
        if self.color_by in ("heat", "order"):
            handles.append(Patch(color=self.palette[0], label=f"colors alternate per {self.color_by}"))
        if warmup_line:
            handles.append(Line2D([], [], color="0.35", linestyle=":", label="body starts (end of warm-up)"))
        if heat_lines:
            handles.append(Line2D([], [], color="0.55", linestyle="--", linewidth=0.7, label="new heat"))
            handles.append(Line2D([], [], color="0.1", linewidth=1.0, label="new heat: carbon change"))
        if mark_violations:
            handles.append(Line2D([], [], color=VIOLATION_COLOR, marker=">", linestyle="",
                                  label="coffin violation (widening in the body)"))
        if handles:
            fig.legend(handles=handles, loc="outside lower center", ncol=min(4, len(handles)), fontsize=8,
                       frameon=False)


def _rows(profile, y):
    """Return the top of every slab's row, the row heights and the campaign's total height."""
    if y not in Y_OPTIONS:
        raise ValueError(f"y must be one of {Y_OPTIONS}, got {y!r}")
    tops, heights, top = [], [], 0.0
    for slab in profile.slabs:
        size = 1.0 if y == "slab" else slab.weight
        tops.append(top)
        heights.append(size)
        top += size
    return tops, heights, top


def _height(profile, y):
    return _rows(profile, y)[2]


ZOOM_SHARE = 0.4  # with zoom, the narrowest slab is drawn this share of the widest


def _width_offset(slabs, zoom):
    """The width subtracted before drawing: 0 (true scale) or, with ``zoom``, the offset that draws the narrowest slab at :data:`ZOOM_SHARE` of the widest, so small width steps become visible."""  # noqa: E501
    low, high = min(slab.width for slab in slabs), max(slab.width for slab in slabs)
    if not zoom or high <= low:
        return 0.0
    return max(0.0, (low - ZOOM_SHARE * high) / (1 - ZOOM_SHARE))


class _Layout:
    """Where the slabs of one campaign go: row ``tops``, ``heights`` and ``centers``, drawn ``widths`` (``offset`` taken off), the ``total`` height, where the body starts (``warmup_end``) and the figure's widest drawn width."""  # noqa: E501

    def __init__(self, profile, y, max_width, offset):
        self.tops, self.heights, self.total = _rows(profile, y)
        self.centers = [top + height / 2 for top, height in zip(self.tops, self.heights)]
        self.widths = [slab.width - offset for slab in profile.slabs]
        warmup = profile.warmup_slabs
        self.warmup_end = self.tops[warmup] if warmup < len(profile.slabs) else self.total
        self.max_width = max_width


def _draw(ax, profile, colors, options, scale):
    """Draw one campaign into ``ax`` (no title, no limits on y).
    ``scale`` is ``(max_width, offset)``: ``offset`` is subtracted from every width and ``max_width`` is the widest drawn width of the figure; ``options["annotate"]`` adds the brackets and roll change labels."""  # noqa: E501
    max_width, offset = scale
    annotate = options.get("annotate", False)
    slabs, layout = profile.slabs, _Layout(profile, options["y"], max_width, offset)
    widths = layout.widths
    edges = [VIOLATION_COLOR if options["mark_violations"] and slab.violation else "none" for slab in slabs]
    ax.barh(layout.centers, widths, left=[-width / 2 for width in widths],
            height=[height * BAR_SHARE for height in layout.heights], color=[colors(slab) for slab in slabs],
            edgecolor=edges, linewidth=1.0)
    if options["outline"]:
        left = [-widths[0] / 2] + [-width / 2 for width in widths] + [-widths[-1] / 2]
        ys = [0.0] + layout.centers + [layout.total]
        xs = left + [-x for x in reversed(left)] + [left[0]]
        ax.plot(xs, ys + list(reversed(ys)) + [ys[0]], color=OUTLINE_COLOR, linewidth=0.8, zorder=0.5)
    if options["heat_lines"]:
        _draw_heat_lines(ax, slabs, layout)
    if options["warmup_line"] and 0 < profile.warmup_slabs < len(slabs):
        ax.plot([-max_width * 0.58, max_width * 0.58], [layout.warmup_end] * 2, color="0.35", linestyle=":",
                linewidth=0.9)
    if options["mark_violations"]:
        for slab, width, center in zip(slabs, widths, layout.centers):
            if slab.violation:
                ax.plot(-width / 2 - 0.04 * max_width, center, marker=">", color=VIOLATION_COLOR, markersize=5,
                        linestyle="")
    ax.set_xlim(-max_width * (1.2 if annotate else 0.62), max_width * (1.45 if annotate else 0.55))
    ax.set_xticks([])
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    if annotate:
        _annotate(ax, profile, layout)


def _draw_heat_lines(ax, slabs, layout):
    """A dashed line where a heat starts, a solid dark one where it starts because the carbon content changes."""
    for index, slab in enumerate(slabs):
        if index and slab.heat_start:
            half = max(layout.widths[index - 1], layout.widths[index]) / 2
            style = {"color": "0.1", "linewidth": 1.0} if slab.carbon_change else \
                {"color": "0.55", "linestyle": "--", "linewidth": 0.7}
            ax.plot([-half, half], [layout.tops[index]] * 2, **style)


def _bracket(ax, x, span, text, color="0.15"):
    start, end = span
    tick = 0.04 * (ax.get_xlim()[1] - ax.get_xlim()[0])
    ax.plot([x - tick, x, x, x - tick], [start, start, end, end], color=color, linewidth=1.0, clip_on=False)
    ax.text(x + tick, (start + end) / 2, text, va="center", ha="left", fontsize=9, color=color)


def _annotate(ax, profile, layout):
    """Brackets for the warm-up and the body on the right, the roll changes on the left (like Fig. 2 of the coffin-shape literature)."""  # noqa: E501
    x = layout.max_width * 0.62
    warmup = profile.warmup_slabs
    if warmup:
        _bracket(ax, x, (0, layout.warmup_end), f"Warm-up\n{warmup} slab{'s' * (warmup != 1)}, may widen")
    body = len(profile.slabs) - warmup
    if body:
        text = f"Body\n{body} slab{'s' * (body != 1)}, width comes down"
        if profile.violations:
            text += f"\n{profile.violations} violation{'s' * (profile.violations != 1)}"
        _bracket(ax, x, (layout.warmup_end, layout.total), text, VIOLATION_COLOR if profile.violations else "0.15")
    for y, width in ((0, layout.widths[0]), (layout.total, layout.widths[-1])):
        ax.annotate("Roll change", xy=(-width / 2, y), xytext=(-layout.max_width * 1.18, y), va="center", ha="left",
                    fontsize=9, fontweight="bold", arrowprops={"arrowstyle": "->", "color": "0.15"})


def _y_label(y):
    return "slabs in rolling order" if y == "slab" else "rolled tonnes"


def _width_label(slabs, offset):
    widths = [slab.width for slab in slabs]
    label = f"slab width {min(widths):.0f}-{max(widths):.0f} mm"
    if offset:
        label += f" (zoomed: {offset:.0f} mm taken off every width)"
    return label


def _save(fig, filename):
    if filename:
        import matplotlib.pyplot as plt

        fig.savefig(filename, dpi=150)
        plt.close(fig)


def draw_campaign(profile, ax=None, color_by="carbon", y="slab", mark_violations=True, heat_lines=True,  # noqa: PLR0913
                  outline=True, warmup_line=True, annotate=True, zoom=True, title=None, filename=None):
    """Draw one :class:`~pyevolve.planning.steel.sequencing.CampaignProfile` like the classic coffin figure.

    ``zoom`` (default) exaggerates the width differences: the narrowest slab is drawn at 40 % of the widest (the x label says how much was taken off); ``zoom=False`` draws true widths.
    Without ``ax`` a new figure gets the color key; with ``filename`` it is saved there (the extension sets the format) and closed.
    Returns the figure.
    """  # noqa: E501
    import matplotlib.pyplot as plt

    colors = _Colors(color_by, profile.slabs)
    own = ax is None
    if own:
        fig, ax = plt.subplots(figsize=(8, 8), layout="constrained")
    else:
        fig = ax.figure
    offset = _width_offset(profile.slabs, zoom)
    max_width = max(slab.width for slab in profile.slabs) - offset
    options = {"y": y, "mark_violations": mark_violations, "heat_lines": heat_lines, "outline": outline,
               "warmup_line": warmup_line, "annotate": annotate}
    _draw(ax, profile, colors, options, (max_width, offset))
    ax.set_ylim(_height(profile, y), 0)
    ax.set_ylabel(_y_label(y))
    ax.set_xlabel(_width_label(profile.slabs, offset))
    ax.set_title(title if title is not None else
                 f"Campaign {profile.index + 1}: {len(profile.slabs)} slabs, {profile.weight:,.0f} t, "
                 f"{profile.heats} heats, {profile.violations} violations")
    if own:
        colors.add_key(fig, [ax], mark_violations, heat_lines, warmup_line)
        _save(fig, filename)
    return fig


def _grid(panels, columns, panel_size):
    import matplotlib.pyplot as plt

    columns = max(1, min(columns, len(panels)))
    rows = math.ceil(len(panels) / columns)
    width = max(10.0, columns * panel_size[0] + 1.5)  # room for the titles and the legend
    fig, axes = plt.subplots(rows, columns, figsize=(width, rows * panel_size[1] + 1.6),
                             sharex=True, sharey=True, squeeze=False, layout="constrained")
    axes = [ax for row in axes for ax in row]
    for ax in axes[len(panels):]:
        ax.set_visible(False)
    return fig, axes[:len(panels)]


def _draw_panels(fig, axes, panels, titles, options):
    """Draw ``panels`` (campaign profiles) into ``axes`` with one shared color key; return the width label."""
    slabs = [slab for profile in panels for slab in profile.slabs]
    colors = _Colors(options["color_by"], slabs)
    offset = _width_offset(slabs, options["zoom"])
    max_width = max(slab.width for slab in slabs) - offset
    for ax, profile, title in zip(axes, panels, titles):
        _draw(ax, profile, colors, options, (max_width, offset))
        ax.set_title(title, fontsize=8)
    axes[0].set_ylim(max(_height(profile, options["y"]) for profile in panels), 0)
    for ax in axes:
        if ax.get_subplotspec().is_first_col():
            ax.set_ylabel(_y_label(options["y"]))
    colors.add_key(fig, axes, options["mark_violations"], options["heat_lines"], options["warmup_line"])
    return _width_label(slabs, offset)


def _options(**options):
    """The drawing options shared by the panels: ``color_by``, ``y``, ``mark_violations``, ``heat_lines``, ``outline``, ``warmup_line`` and ``zoom``."""  # noqa: E501
    return options


def draw_schedule(model, sequence, filename=None, color_by="carbon", y="slab", columns=10, max_campaigns=None,  # noqa: PLR0913
                  title=None, mark_violations=True, heat_lines=True, outline=True, warmup_line=True, zoom=True):
    """Draw every campaign of ``sequence`` (a :class:`SlabCampaignModel` slab permutation or an :class:`OrderCampaignModel` order permutation) side by side, ``columns`` per row, with one shared color key.

    ``max_campaigns`` draws only the first ones.
    With ``filename`` the figure is saved and closed.
    Returns it.
    """  # noqa: E501
    profiles = campaign_profiles(model, sequence)
    shown = profiles[:max_campaigns] if max_campaigns else profiles
    fig, axes = _grid(shown, columns, (1.6, 3.6))
    titles = [f"campaign {p.index + 1}\n{p.weight:,.0f} t, {p.violations} viol." for p in shown]
    width_label = _draw_panels(fig, axes, shown, titles, _options(
        color_by=color_by, y=y, mark_violations=mark_violations, heat_lines=heat_lines, outline=outline,
        warmup_line=warmup_line, zoom=zoom))
    if title is None:
        result = model.details(sequence)
        title = (f"cost {result.total:,.0f}: {len(result.campaigns)} campaigns, {result.violations} violations, "
                 f"{result.heats} heats, {result.carbon_changes} carbon changes")
        if len(shown) < len(profiles):
            title += f" (first {len(shown)} campaigns shown)"
    fig.suptitle(f"{title}\n{width_label}")
    _save(fig, filename)
    return fig


def _pick(profiles, campaign):
    if campaign == "worst":  # most violations, the first one on ties
        return max(profiles, key=lambda profile: (profile.violations, -profile.index))
    if campaign == "longest":
        return max(profiles, key=lambda profile: (len(profile.slabs), -profile.index))
    return profiles[min(campaign, len(profiles) - 1)]


def draw_comparison(model, runs, filename=None, campaign=0, color_by="carbon", y="slab", columns=8, title=None,  # noqa: PLR0913
                    mark_violations=True, heat_lines=True, outline=True, warmup_line=True, zoom=True):
    """Draw one campaign of every run side by side: ``runs`` is a list of ``(label, sequence)`` (e.g. the best run of every crossover), all scored by ``model``.

    ``campaign`` picks the campaign of each run: an index (the last one when a run has fewer), ``"worst"`` (most violations) or ``"longest"`` (most slabs).
    With ``filename`` the figure is saved and closed.
    Returns it.
    """  # noqa: E501
    if not runs:
        raise ValueError("draw_comparison needs at least one run")
    panels, titles = [], []
    for label, sequence in runs:
        result = model.details(sequence)
        profile = _pick(campaign_profiles(model, sequence), campaign)
        panels.append(profile)
        titles.append(f"{label}\ncost {result.total:,.0f}, {result.violations} viol.\n"
                      f"campaign {profile.index + 1}/{len(result.campaigns)}")
    fig, axes = _grid(panels, columns, (1.9, 3.8))
    width_label = _draw_panels(fig, axes, panels, titles, _options(
        color_by=color_by, y=y, mark_violations=mark_violations, heat_lines=heat_lines, outline=outline,
        warmup_line=warmup_line, zoom=zoom))
    which = {"worst": "the campaign with the most violations", "longest": "the longest campaign"}.get(
        campaign, f"campaign {campaign + 1}" if isinstance(campaign, int) else str(campaign))
    fig.suptitle(f"{title if title is not None else f'Coffin shapes: {which} of each run'}\n{width_label}")
    _save(fig, filename)
    return fig
