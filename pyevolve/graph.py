# This code is part of Pyevolve.
# It requires matplotlib
from __future__ import print_function

from matplotlib.font_manager import FontProperties
import argparse
import math
import os
import os.path
import matplotlib
import pylab
import sqlite3


# Backends that cannot open a window (e.g. Google Colab / Jupyter when the tool
# is run as a shell command with "!pyevolve_graph", or any server without a display).
_NON_INTERACTIVE_BACKENDS = {"agg", "cairo", "pdf", "pgf", "ps", "svg", "template"}


def _show_or_save(filesave, default_name):
    """Save the current figure to *filesave*, or show it.

    When no file name is given but matplotlib has no way to display a window
    (headless backend), the figure is saved to ``pyevolve_<default_name>.png``
    instead of being silently discarded.
    """
    if not filesave and matplotlib.get_backend().lower() in _NON_INTERACTIVE_BACKENDS:
        filesave = "pyevolve_%s.png" % (default_name,)
        print("No display available, saving the graph instead (use -o to choose the file name).")

    if filesave:
        pylab.savefig(filesave)
        print("Graph saved to %s file !" % (filesave,))
    else:
        pylab.show()
    pylab.close()


def graph_pop_heatmap_raw(pop, minimize, colormap="jet", filesave=None):
    pylab.imshow(pop, aspect="auto", interpolation="gaussian", cmap=matplotlib.colormaps[colormap])
    pylab.title("Plot of pop. raw scores along the generations")
    pylab.xlabel('Population')
    pylab.ylabel('Generations')
    pylab.grid(True)
    pylab.colorbar()

    _show_or_save(filesave, "hm_raw")


def graph_pop_heatmap_fitness(pop, minimize, colormap="jet", filesave=None):
    pylab.imshow(pop, aspect="equal", interpolation="gaussian", cmap=matplotlib.colormaps[colormap])
    pylab.title("Plot of pop. fitness scores along the generations")
    pylab.xlabel('Population')
    pylab.ylabel('Generations')
    pylab.grid(True)
    pylab.colorbar()

    _show_or_save(filesave, "hm_fitness")


def graph_diff_raw(pop, minimize, filesave=None):
    x = []

    diff_raw_y = []
    diff_fit_y = []

    for it in pop:
        x.append(it["generation"])
        diff_raw_y.append(it["rawMax"] - it["rawMin"])
        diff_fit_y.append(it["fitMax"] - it["fitMin"])

    pylab.figure()
    pylab.subplot(211)

    pylab.plot(x, diff_raw_y, "g", label="Raw difference", linewidth=1.2)
    pylab.fill_between(x, diff_raw_y, color="g", alpha=0.1)

    diff_raw_max = max(diff_raw_y)
    gen_max_raw = x[diff_raw_y.index(diff_raw_max)]

    pylab.annotate("Maximum (%.2f)" % (diff_raw_max,), xy=(gen_max_raw, diff_raw_max), xycoords='data',
                   xytext=(-150, -20), textcoords='offset points',
                   arrowprops=dict(arrowstyle="->", connectionstyle="arc"))

    pylab.xlabel("Generation (#)")
    pylab.ylabel("Raw difference")
    pylab.title("Plot of evolution identified by '%s'" % (options.identify))

    pylab.grid(True)
    pylab.legend(prop=FontProperties(size="smaller"))

    pylab.subplot(212)

    pylab.plot(x, diff_fit_y, "b", label="Fitness difference", linewidth=1.2)
    pylab.fill_between(x, diff_fit_y, color="b", alpha=0.1)

    diff_fit_max = max(diff_fit_y)
    gen_max_fit = x[diff_fit_y.index(diff_fit_max)]

    pylab.annotate("Maximum (%.2f)" % (diff_fit_max,), xy=(gen_max_fit, diff_fit_max), xycoords='data',
                   xytext=(-150, -20), textcoords='offset points',
                   arrowprops=dict(arrowstyle="->", connectionstyle="arc"))

    pylab.xlabel("Generation (#)")
    pylab.ylabel("Fitness difference")

    pylab.grid(True)
    pylab.legend(prop=FontProperties(size="smaller"))

    _show_or_save(filesave, "diff")


def graph_maxmin_raw(pop, minimize, filesave=None):
    x = []
    max_y = []
    min_y = []
    std_dev_y = []
    avg_y = []

    for it in pop:
        x.append(it["generation"])
        max_y.append(it["rawMax"])
        min_y.append(it["rawMin"])
        std_dev_y.append(it["rawDev"])
        avg_y.append(it["rawAve"])

    pylab.figure()

    pylab.plot(x, max_y, "g", label="Max raw", linewidth=1.2)
    pylab.plot(x, min_y, "r", label="Min raw", linewidth=1.2)
    pylab.plot(x, avg_y, "b", label="Avg raw", linewidth=1.2)
    pylab.plot(x, std_dev_y, "k", label="Std Dev raw", linewidth=1.2)

    pylab.fill_between(x, min_y, max_y, color="g", alpha=0.1, label="Diff max/min")

    if minimize:
        raw_max = min(min_y)
    else:
        raw_max = max(max_y)

    if minimize:
        gen_max = x[min_y.index(raw_max)]
    else:
        gen_max = x[max_y.index(raw_max)]

    min_std = min(std_dev_y)
    gen_min_std = x[std_dev_y.index(min_std)]

    max_std = max(std_dev_y)
    gen_max_std = x[std_dev_y.index(max_std)]

    if minimize:
        annot_label = "Minimum (%.2f)" % (raw_max,)
    else:
        annot_label = "Maximum (%.2f)" % (raw_max,)

    pylab.annotate(annot_label, xy=(gen_max, raw_max), xycoords='data',
                   xytext=(8, 15), textcoords='offset points',
                   arrowprops=dict(arrowstyle="->", connectionstyle="arc"))

    pylab.annotate("Min StdDev (%.2f)" % (min_std,), xy=(gen_min_std, min_std), xycoords='data',
                   xytext=(8, 15), textcoords='offset points',
                   arrowprops=dict(arrowstyle="->", connectionstyle="arc"))

    pylab.annotate("Max StdDev (%.2f)" % (max_std,), xy=(gen_max_std, max_std), xycoords='data',
                   xytext=(8, 15), textcoords='offset points',
                   arrowprops=dict(arrowstyle="->", connectionstyle="arc"))

    pylab.xlabel("Generation (#)")
    pylab.ylabel("Raw score")
    pylab.title("Plot of evolution identified by '%s' (raw scores)" % (options.identify))

    pylab.grid(True)
    pylab.legend(prop=FontProperties(size="smaller"))

    _show_or_save(filesave, "stats_raw")


def graph_maxmin_fitness(pop, minimize, filesave=None):
    x = []
    max_y = []
    min_y = []
    avg_y = []

    for it in pop:
        x.append(it["generation"])
        max_y.append(it["fitMax"])
        min_y.append(it["fitMin"])
        avg_y.append(it["fitAve"])

    pylab.figure()
    pylab.plot(x, max_y, "g", label="Max fitness")
    pylab.plot(x, min_y, "r", label="Min fitness")
    pylab.plot(x, avg_y, "b", label="Avg fitness")

    pylab.fill_between(x, min_y, max_y, color="g", alpha=0.1, label="Diff max/min")

    if minimize:
        raw_max = min(min_y)
    else:
        raw_max = max(max_y)

    if minimize:
        gen_max = x[min_y.index(raw_max)]
    else:
        gen_max = x[max_y.index(raw_max)]

    if minimize:
        annot_label = "Minimum (%.2f)" % (raw_max,)
    else:
        annot_label = "Maximum (%.2f)" % (raw_max,)

    pylab.annotate(annot_label, xy=(gen_max, raw_max), xycoords='data',
                   xytext=(8, 15), textcoords='offset points',
                   arrowprops=dict(arrowstyle="->", connectionstyle="arc"))

    pylab.xlabel("Generation (#)")
    pylab.ylabel("Fitness score")
    pylab.title("Plot of evolution identified by '%s' (fitness scores)" % (options.identify))
    pylab.grid(True)
    pylab.legend(prop=FontProperties(size="smaller"))

    _show_or_save(filesave, "stats_fitness")


def graph_errorbars_raw(pop, minimize, filesave=None):
    x = []
    y = []
    yerr_max = []
    yerr_min = []

    for it in pop:
        x.append(it["generation"])
        y.append(it["rawAve"])
        ymax = it["rawMax"] - it["rawAve"]
        ymin = it["rawAve"] - it["rawMin"]

        yerr_max.append(ymax)
        yerr_min.append(ymin)

    pylab.figure()
    pylab.errorbar(x, y, [yerr_min, yerr_max], ecolor="g")
    pylab.xlabel('Generation (#)')
    pylab.ylabel('Raw score Min/Avg/Max')
    pylab.title("Plot of evolution identified by '%s' (raw scores)" % (options.identify))
    pylab.grid(True)

    _show_or_save(filesave, "errorbars_raw")


def graph_errorbars_fitness(pop, minimize, filesave=None):
    x = []
    y = []
    yerr_max = []
    yerr_min = []

    for it in pop:
        x.append(it["generation"])
        y.append(it["fitAve"])
        ymax = it["fitMax"] - it["fitAve"]
        ymin = it["fitAve"] - it["fitMin"]

        yerr_max.append(ymax)
        yerr_min.append(ymin)

    pylab.figure()
    pylab.errorbar(x, y, [yerr_min, yerr_max], ecolor="g")
    pylab.xlabel('Generation (#)')
    pylab.ylabel('Fitness score Min/Avg/Max')
    pylab.title("Plot of evolution identified by '%s' (fitness scores)" % (options.identify))

    pylab.grid(True)

    _show_or_save(filesave, "errorbars_fitness")


def graph_compare_raw(pop, minimize, id_list, filesave=None):
    colors_list = ["g", "b", "r", "k", "m", "y"]
    index = 0

    pylab.figure()

    for it_out in pop:
        x = []
        max_y = []
        min_y = []

        for it in it_out:
            x.append(it["generation"])
            max_y.append(it["rawMax"])
            min_y.append(it["rawMin"])

        if minimize:
            pylab.plot(x, max_y, colors_list[index], linewidth=0.05)
            pylab.plot(x, min_y, colors_list[index], label="Raw min (%s)" % (id_list[index],), linewidth=1.3)
        else:
            pylab.plot(x, max_y, colors_list[index], label="Raw max (%s)" % (id_list[index],), linewidth=1.3)
            pylab.plot(x, min_y, colors_list[index], linewidth=0.05)

        pylab.fill_between(x, min_y, max_y, color=colors_list[index], alpha=0.06,)

        index += 1

    pylab.xlabel("Generation (#)")
    pylab.ylabel("Raw score")
    pylab.title("Plot of evolution identified by '%s' (raw scores)" % ('many',))
    pylab.grid(True)
    pylab.legend(prop=FontProperties(size="smaller"))

    _show_or_save(filesave, "compare_raw")


def graph_compare_fitness(pop, minimize, id_list, filesave=None):
    colors_list = ["g", "b", "r", "k", "m", "y"]
    index = 0

    pylab.figure()

    for it_out in pop:
        x = []
        max_y = []
        min_y = []

        for it in it_out:
            x.append(it["generation"])
            max_y.append(it["fitMax"])
            min_y.append(it["fitMin"])

        if minimize:
            pylab.plot(x, max_y, colors_list[index], linewidth=0.05)
            pylab.plot(x, min_y, colors_list[index], label="Fitness min (%s)" % (id_list[index],), linewidth=1.3)
        else:
            pylab.plot(x, max_y, colors_list[index], label="Fitness max (%s)" % (id_list[index],), linewidth=1.3)
            pylab.plot(x, min_y, colors_list[index], linewidth=0.05)

        pylab.fill_between(x, min_y, max_y, color=colors_list[index], alpha=0.06,)

        index += 1

    pylab.xlabel("Generation (#)")
    pylab.ylabel("Fitness score")
    pylab.title("Plot of evolution identified by '%s' (fitness scores)" % ('many',))
    pylab.grid(True)
    pylab.legend(prop=FontProperties(size="smaller"))

    _show_or_save(filesave, "compare_fitness")


# Vertical positions (inches, growing downwards) of the CD diagram's rank axis and critical difference bar
_CD_AXIS_Y = 0.85
_CD_BAR_Y = 0.35


def _draw_cd_rank_axis(ax, x_of, low, high, cd):
    """Draw the rank axis of a CD diagram (ticks at whole and half ranks) and the critical difference bar."""
    axis_y, cd_y = _CD_AXIS_Y, _CD_BAR_Y
    # Rank axis with ticks at whole and half ranks
    ax.plot([x_of(low), x_of(high)], [axis_y, axis_y], color="black", linewidth=0.9)
    for tick in range(2 * low, 2 * high + 1):
        rank = tick / 2.0
        tick_length = 0.1 if tick % 2 == 0 else 0.05
        ax.plot([x_of(rank), x_of(rank)], [axis_y, axis_y - tick_length], color="black", linewidth=0.7)
        if tick % 2 == 0:
            ax.text(x_of(rank), axis_y - 0.14, str(int(rank)), ha="center", va="bottom", fontsize=9)

    # Critical difference scale bar
    if cd > 0:
        cd_end = min(low + cd, high)
        ax.plot([x_of(low), x_of(cd_end)], [cd_y, cd_y], color="black", linewidth=1.2)
        for rank in (low, cd_end):
            ax.plot([x_of(rank), x_of(rank)], [cd_y - 0.05, cd_y + 0.05], color="black", linewidth=1.2)
        ax.text((x_of(low) + x_of(cd_end)) / 2.0, cd_y - 0.08, "CD = %.2f" % cd,
                ha="center", va="bottom", fontsize=9)


def graph_cd_diagram(average_rank_dict, cd, groups=None, note=None, filesave=None):  # noqa: C901
    """Draw a critical difference diagram (Demšar 2006).

    The rank axis runs along the top with rank 1 (best) on the left. Every
    algorithm hangs off the axis at its average rank, the better half labelled
    on the left, the other half on the right. Thick bars join the groups of
    algorithms that are not significantly different, the bar above the axis
    shows the length of the critical difference.

    ### Parameters

    - `average_rank_dict`: ``{algorithm: average rank}``
    - `cd`: the critical difference, see ``pyevolve.cd_diagram.critical_difference``
    - `groups`: groups of not significantly different algorithms (``cd_diagram.cliques``);
      computed from *cd* when ``None``
    - `note`: optional text written under the diagram, e.g. a warning that the
      Friedman test did not reject
    - `filesave`: file to write; the figure is shown when ``None``
    """
    from pyevolve import cd_diagram

    if groups is None:
        groups = cd_diagram.cliques(average_rank_dict, cd)
    names = sorted(average_rank_dict, key=lambda name: (average_rank_dict[name], name))
    k = len(names)
    low, high = 1, max(k, int(math.ceil(max(average_rank_dict.values()))))

    # Layout in inches; y grows downwards
    labels = ["%s (%.2f)" % (name, average_rank_dict[name]) for name in names]
    half = (k + 1) // 2
    left_space = 0.4 + 0.07 * max(len(label) for label in labels[:half])
    right_space = 0.4 + 0.07 * max(len(label) for label in labels[half:])
    scale_width = max(3.5, 0.5 * (high - low))
    width = left_space + scale_width + right_space
    line_height = 0.22
    axis_y = _CD_AXIS_Y
    groups_y = axis_y + 0.2
    group_step = 0.12
    labels_y = groups_y + max(len(groups), 1) * group_step + 0.1
    height = labels_y + half * line_height + (0.45 if note else 0.15)

    def x_of(rank):
        return left_space + scale_width * (rank - low) / float(high - low)

    fig = pylab.figure(figsize=(width, height))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.set_axis_off()

    _draw_cd_rank_axis(ax, x_of, low, high, cd)

    # Algorithms: the better half on the left, closest to the axis is the best;
    # the worse half on the right, closest to the axis is the worst
    for i, name in enumerate(names):
        x = x_of(average_rank_dict[name])
        if i < half:
            y = labels_y + i * line_height
            x_label = left_space - 0.1
            ha = "right"
        else:
            y = labels_y + (k - 1 - i) * line_height
            x_label = left_space + scale_width + 0.1
            ha = "left"
        ax.plot([x, x, x_label], [axis_y, y, y], color="black", linewidth=0.7)
        ax.text(x_label + (-0.05 if ha == "right" else 0.05), y, labels[i], ha=ha, va="center", fontsize=9)

    # Groups of algorithms that are not significantly different
    for j, group in enumerate(groups):
        y = groups_y + j * group_step
        start = x_of(average_rank_dict[group[0]]) - 0.04
        end = x_of(average_rank_dict[group[-1]]) + 0.04
        ax.plot([start, end], [y, y], color="black", linewidth=3.5, solid_capstyle="butt")

    if note:
        ax.text(width / 2.0, height - 0.2, note, ha="center", va="center", fontsize=8, style="italic")

    _show_or_save(filesave, "cd_diagram")


def _main_cd_diagram(parser, options):
    """``pyevolve_graph --cd``: read the scores, print the statistics and draw the CD diagram."""
    from pyevolve import cd_diagram

    if not os.path.exists(options.dbfile):
        print("File '%s' not found !" % (options.dbfile,))
        return
    try:
        alpha = float(options.alpha)
    except ValueError:
        parser.error("--alpha must be a number, e.g. 0.05")
    if not 0.0 < alpha < 1.0:
        parser.error("--alpha must be between 0 and 1")

    patterns = [item.strip() for item in options.identify.split(",") if item.strip()] if options.identify else None
    print("Loading scores from '%s'..." % (options.dbfile,))
    try:
        records = cd_diagram.load_scores(options.dbfile, minimize=bool(options.minimize),
                                         separator=options.id_separator, patterns=patterns,
                                         score_column=options.score_column,
                                         algorithm_column=options.algorithm_column,
                                         problem_column=options.problem_column)
        if not records:
            print("No scores found !")
            return
        table = cd_diagram.build_score_table(records, options.aggregate)
        result = cd_diagram.compute_cd(table, minimize=bool(options.minimize), alpha=alpha)
    except (ValueError, sqlite3.Error) as error:
        print("Cannot create the CD diagram: %s" % (error,))
        return

    print("%d runs read." % (len(records),))
    print(cd_diagram.format_cd_report(result))

    note = None
    if result.friedman.f_pvalue > alpha:
        note = "Friedman test: no significant difference (p = %.3g > %g)" % (result.friedman.f_pvalue, alpha)
    filesave = options.outfile + "." + options.extension if options.outfile else None
    graph_cd_diagram(result.average_ranks, result.cd, result.cliques, note, filesave)


def _build_parser():
    """The ``argparse`` parser of the ``pyevolve_graph`` command."""
    parser = argparse.ArgumentParser(prog="pyevolve_graph")

    parser.add_argument("-f", "--file", dest="dbfile",
                      help="Database file to read (default is 'pyevolve.db').",
                      metavar="FILENAME", default="pyevolve.db")

    parser.add_argument("-i", "--identify", dest="identify",
                      help="The identify of evolution.", metavar="IDENTIFY")

    parser.add_argument("-o", "--outfile", dest="outfile",
                      help="""Write the graph image to a file (don't use extension,
                           just the filename, default is png format,
                           but you can change using --extension (-e) parameter).""",
                      metavar="OUTFILE")

    parser.add_argument("-e", "--extension", dest="extension",
                      help="""Graph image file format. Supported options (formats) are:
                           emf, eps, pdf, png, ps, raw, rgba, svg, svgz. Default is 'png'.""",
                      metavar="EXTENSION", default="png")

    parser.add_argument("-g", "--genrange", dest="genrange",
                      help="""This is the generation range of the graph,
                           ex: 1:30 (interval between 1 and 30).""",
                      metavar="GENRANGE")

    parser.add_argument("-l", "--lindrange", dest="lindrange",
                      help="""This is the individual range of the graph,
                           ex: 1:30 (individuals between 1 and 30), only applies to heatmaps.""",
                      metavar="LINDRANGE")

    parser.add_argument("-c", "--colormap", dest="colormap",
                      help="""Sets the Color Map for the heat maps (--hm-raw, --hm-fitness).
                           Some options are: summer, bone, gray, hot, jet, cooper, spectral. The default is 'jet'.""",
                      metavar="COLORMAP", default="jet")

    parser.add_argument("-m", "--minimize", action="store_true",
                      help="Sets the 'Minimize' mode, default is the Maximize mode. "
                           "This option makes sense if you are minimizing your evaluation function.", dest="minimize")

    group = parser.add_argument_group("Graph types", "The supported graph types")

    group.add_argument("--all", action="store_true", dest="all",
                       help="Show all the graphs of one evolution: --errorbars-raw, --errorbars-fitness, "
                            "--stats-raw, --stats-fitness and --diff.")
    group.add_argument("--all-files", action="store_true", dest="all_files",
                       help="Write the graphs of --all to files in the directory 'graphs_<identify>'.")
    group.add_argument("--errorbars-raw", action="store_true", dest="errorbars_raw",
                       help="Error bars graph (raw scores).")
    group.add_argument("--errorbars-fitness", action="store_true", dest="errorbars_fitness",
                       help="Error bars graph (fitness scores).")
    group.add_argument("--stats-raw", action="store_true", dest="stats_raw",
                       help="Max/min/avg/std. dev. graph (raw scores).")
    group.add_argument("--stats-fitness", action="store_true", dest="stats_fitness",
                       help="Max/min/avg graph (fitness scores).")
    group.add_argument("--diff", action="store_true", dest="diff",
                       help="Raw and fitness min/max difference graph.")
    group.add_argument("--compare-raw", action="store_true", dest="compare_raw",
                       help="Compare the best raw score of two or more evolutions (give a comma-separated "
                            "identify list with --identify (-i), like 'one, two, three'); at most 6 evolutions.")
    group.add_argument("--compare-fitness", action="store_true", dest="compare_fitness",
                       help="Compare the best fitness score of two or more evolutions (give a comma-separated "
                            "identify list with --identify (-i), like 'one, two, three'); at most 6 evolutions.")
    group.add_argument("--hm-raw", action="store_true", dest="hm_raw",
                       help="Heat map of the population raw score distribution between generations.")
    group.add_argument("--hm-fitness", action="store_true", dest="hm_fitness",
                       help="Heat map of the population fitness score distribution between generations.")

    group.add_argument("--cd", action="store_true", dest="cd_diagram",
                     help="Critical difference (CD) diagram comparing algorithms over several problems "
                          "(Friedman test with Nemenyi post-hoc test). Reads the SQLite database or a CSV "
                          "file given with -f. In a database or DBFileCSV file every identify is one run "
                          "named 'algorithm@problem' (optional '#run' suffix); a CSV file with a header "
                          "needs problem, algorithm and score columns. --identify (-i) is optional here: "
                          "a comma-separated list of glob patterns selecting the runs (or algorithms).")

    cd_group = parser.add_argument_group("CD diagram options", "Options of the --cd graph type")
    cd_group.add_argument("--alpha", dest="alpha", default="0.05", metavar="ALPHA",
                        help="Significance level of the Friedman and Nemenyi tests (default is 0.05).")
    cd_group.add_argument("--id-sep", dest="id_separator", default="@", metavar="SEP",
                        help="Separator between algorithm and problem in the identify (default is '@').")
    cd_group.add_argument("--aggregate", dest="aggregate", default="mean", choices=["mean", "median"],
                        help="How repeated runs of an algorithm on a problem are combined: mean or median "
                             "(default is mean).")
    cd_group.add_argument("--score-column", dest="score_column", metavar="COLUMN",
                        help="Column holding the score. Database / DBFileCSV: a statistics column such as "
                             "rawAve (default rawMin with -m, else rawMax). CSV with header: default 'score'.")
    cd_group.add_argument("--algorithm-column", dest="algorithm_column", default="algorithm", metavar="COLUMN",
                        help="CSV with header: the column naming the algorithm, e.g. crossover_method "
                             "(default is 'algorithm').")
    cd_group.add_argument("--problem-column", dest="problem_column", default="problem", metavar="COLUMN",
                        help="CSV with header: the column naming the problem (default is 'problem').")

    return parser


# Graph types of one evolution drawn by --all / --all-files, by option name (also the name of their files)
_SINGLE_GRAPHS = (("errorbars_raw", graph_errorbars_raw), ("errorbars_fitness", graph_errorbars_fitness),
                  ("stats_raw", graph_maxmin_raw), ("stats_fitness", graph_maxmin_fitness), ("diff", graph_diff_raw))

# Graph types by the data they read: statistics of one evolution, of several, or the population
_GRAPH_FAMILIES = {
    "single evolution": ("all", "all_files", "errorbars_raw", "errorbars_fitness", "stats_raw", "stats_fitness",
                         "diff"),
    "comparison": ("compare_raw", "compare_fitness"),
    "heat map": ("hm_raw", "hm_fitness"),
}
_GRAPH_TYPE_OPTIONS = tuple(name for names in _GRAPH_FAMILIES.values() for name in names)


def _select_by_identify(c, table, identify, genrange):
    """Run ``select * from <table>`` for one identify, restricted to the ``start:end`` generation range if given."""
    if genrange:
        genrange = genrange.split(":")
        return c.execute("select * from %s where identify = ? and generation between ? and ?" % (table,),
                         (identify, genrange[0], genrange[1]))
    return c.execute("select * from %s where identify = ?" % (table,), (identify,))


def _load_pop_heatmap(options):
    """Population scores per generation (``--hm-raw`` / ``--hm-fitness``), or ``None`` when nothing was found."""
    conn = sqlite3.connect(options.dbfile)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    if options.genrange:
        genrange = options.genrange.split(":")
        ret = c.execute(
            "select distinct generation from population where identify = ? and generation between ? and ?",
            (options.identify, genrange[0], genrange[1]))
    else:
        ret = c.execute("select distinct generation from population where identify = ?", (options.identify,))

    generations = ret.fetchall()
    if len(generations) <= 0:
        print("No generation data found for the identify '%s' !" % (options.identify,))
        return None

    score_column = "raw" if options.hm_raw else "fitness"
    pop = []
    for gen in generations:
        if options.lindrange:
            individual_range = options.lindrange.split(":")
            ret = c.execute("""
                         select *  from population
                         where identify = ?
                         and generation = ?
                         and individual between ? and ?
                         """, (options.identify, gen[0], individual_range[0], individual_range[1]))
        else:
            ret = c.execute("""
                         select *  from population
                         where identify = ?
                         and generation = ?
                         """, (options.identify, gen[0]))
        pop.append([it[score_column] for it in ret.fetchall()])

    ret.close()
    conn.close()

    if len(pop) <= 0:
        print("No statistic data found for the identify '%s' !" % (options.identify,))
        return None

    print("%d generations found !" % (len(pop),))
    return pop


def _load_statistics(parser, options, identify_list):
    """Statistics rows of one identify, or a list of them for several; ``None`` when nothing was found."""
    if len(identify_list) == 1:
        if options.compare_raw or options.compare_fitness:
            parser.error("You can't use this graph type with only one identify !")
    elif (not options.compare_raw) and (not options.compare_fitness):
        parser.error("You can't use many ids with this graph type !")

    conn = sqlite3.connect(options.dbfile)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    if len(identify_list) == 1:
        ret = _select_by_identify(c, "statistics", options.identify, options.genrange)
        pop = ret.fetchall()
    else:
        pop = []
        for item in identify_list:
            ret = _select_by_identify(c, "statistics", item, options.genrange)
            fetchall = ret.fetchall()
            if len(fetchall) > 0:
                pop.append(fetchall)
    ret.close()
    conn.close()

    if len(pop) <= 0:
        if len(identify_list) == 1:
            print("No statistic data found for the identify '%s' !" % (options.identify,))
        else:
            print("No statistic data found for the identify list '%s' !" % (options.identify,))
        return None

    if len(identify_list) == 1:
        print("%d generations found !" % (len(pop),))
    else:
        print("%d identify found !" % (len(pop),))
    return pop


def _write_all_graphs(parser, options, pop):
    """``--all-files``: write the graphs of ``--all`` into the directory ``graphs_<identify>``."""
    if options.outfile:
        parser.error("You can't specify one file to all graphs !")

    dirname = "graphs_" + options.identify
    if not os.path.isdir(dirname):
        os.mkdir(dirname)

    for name, graph in _SINGLE_GRAPHS:
        filename = dirname + "/"
        filename += options.identify + "_" + name
        filename += "." + options.extension
        graph(pop, options.minimize, filename)

    print("\n\tDone ! The graphs was saved in the directory '%s'" % (dirname))


def _draw_graphs(parser, options, pop, identify_list):
    """Draw every graph type chosen on the command line."""
    filesave = options.outfile + "." + options.extension if options.outfile else None

    for option, graph in _SINGLE_GRAPHS:
        if options.all or getattr(options, option):
            graph(pop, options.minimize, filesave)

    if options.all_files:
        _write_all_graphs(parser, options, pop)

    if options.compare_raw:
        graph_compare_raw(pop, options.minimize, identify_list, filesave)
    if options.compare_fitness:
        graph_compare_fitness(pop, options.minimize, identify_list, filesave)
    if options.hm_raw:
        graph_pop_heatmap_raw(pop, options.minimize, options.colormap, filesave)
    if options.hm_fitness:
        graph_pop_heatmap_fitness(pop, options.minimize, options.colormap, filesave)


def main(argv=None):
    """Command line entry point.

    ``argv`` is a list of arguments (without the program name); when ``None``
    the arguments are read from ``sys.argv``. This allows calling the tool from
    Python or a notebook, e.g. ``main(["-i", "ex1", "--errorbars-raw"])``.
    """
    global options
    from pyevolve import __version__ as pyevolve_version
    from pyevolve import __author__ as pyevolve_author

    print("Pyevolve %s - Graph Plot Tool" % (pyevolve_version,))
    print("By %s\n" % (pyevolve_author,))
    parser = _build_parser()
    options = parser.parse_args(argv)

    if options.cd_diagram:
        _main_cd_diagram(parser, options)
        return

    if options.identify and not any(getattr(options, option) for option in _GRAPH_TYPE_OPTIONS):
        parser.error("You must choose one graph type !")
    families = [family for family, names in _GRAPH_FAMILIES.items() if any(getattr(options, n) for n in names)]
    if len(families) > 1:
        parser.error("You can't combine %s graphs in one call !" % (" and ".join(families),))
    if options.all and options.outfile:
        parser.error("You can't specify one file to all graphs, use --all-files !")
    chosen = ["--" + name.replace("_", "-") for name in _GRAPH_TYPE_OPTIONS if getattr(options, name)]
    if options.outfile and len(chosen) > 1:
        parser.error("You can't write %s to one file (-o), choose one graph type !" % (" and ".join(chosen),))

    if (not options.identify) or (not options.dbfile):
        parser.print_help()
        return

    print("Loading modules....")

    if not os.path.exists(options.dbfile):
        print("Database file '%s' not found !" % (options.dbfile, ))
        return

    print("Loading database and creating graph...")

    identify_list = list(map(str.strip, options.identify.split(",")))

    if options.hm_raw or options.hm_fitness:
        pop = _load_pop_heatmap(options)
    else:
        pop = _load_statistics(parser, options, identify_list)
    if pop is None:
        return

    _draw_graphs(parser, options, pop, identify_list)


if __name__ == "__main__":
    main()
