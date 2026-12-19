# =============================================================================
# scripts/27_make_charts.py  (Session 27, Dec 19, 2026)
#
# What this file is for:
#   Draws the two charts on the Results & Methods page from the locked-test
#   scores in results/locked_test/metrics_per_case.csv. Charts only: no scan
#   or brain picture is ever drawn here.
#     1. results/figures/chart_dice_per_case.svg: how many of the 399 cases
#        got each Dice score, one panel per region.
#     2. results/figures/chart_hd95_per_case.svg: the same for HD95, in mm.
#   The page loads these files straight from results/figures, so nothing on
#   the chart is typed by hand. Re-run this script if the results ever change.
#   Single cases far from the main peak would be bars about 1 pixel tall, so
#   each such case is also drawn as one dot below the axis (Dec 19, 2026, at
#   Debraj's request). The bars, bins and scale are unchanged. After saving,
#   the script counts the dots in each SVG file and stops if they differ from
#   the counts printed on the chart.
#
# Run: .\.venv\Scripts\python.exe scripts\27_make_charts.py
# =============================================================================

import os
import re

import matplotlib

matplotlib.use("Agg")  # draw to files only; no window opens
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCORES = os.path.join(PROJECT, "results", "locked_test", "metrics_per_case.csv")
OUT = os.path.join(PROJECT, "results", "figures")

# ---- Look: one hue for the bars (the first colour of the site's validated
# palette), dark grey text, a light grid. Text stays text in the SVG file
# (svg.fonttype "none"), and the file carries no date, so re-running the
# script on the same data gives the identical file.
BAR = "#338ced"
INK = "#2b2b2b"
MUTED = "#6b6b6b"
plt.rcParams.update({
    "svg.fonttype": "none",
    "svg.hashsalt": "brain-tumor-viewer",
    "font.family": "sans-serif",
    "font.size": 10,
    "text.color": INK,
    "axes.labelcolor": INK,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.edgecolor": MUTED,
})
REGIONS = [("WT", "Whole tumor"), ("TC", "Tumor core"), ("ET", "Enhancing tumor")]

scores = pd.read_csv(SCORES)
n_cases = len(scores)


def save(figure, name):
    """Write the chart as SVG with no date inside, so the file is repeatable."""
    figure.savefig(os.path.join(OUT, name), format="svg", metadata={"Date": None})
    plt.close(figure)
    print("wrote", os.path.join("results", "figures", name))


def mark_cases(axis, values, x_span, gid):
    """Draw one dot per case below the axis, so single cases can be seen.

    Dots that would touch (closer than 1.2% of the axis width) are stacked
    downwards instead of drawn on top of each other, so the number of dots
    you can see is the number of cases. Returns how many dots were drawn.
    """
    gap = 0.012 * x_span
    levels = []  # levels[k] = x positions already used on row k
    xs, rows = [], []
    for x in sorted(values):
        row = 0
        while row < len(levels) and any(abs(x - used) < gap for used in levels[row]):
            row += 1
        if row == len(levels):
            levels.append([])
        levels[row].append(x)
        xs.append(x)
        rows.append(row)
    top = axis.get_ylim()[1]
    step = top * 0.05
    ys = [-(row + 1) * step for row in rows]
    (dots,) = axis.plot(xs, ys, linestyle="none", marker="o", markersize=3.5,
                        color=BAR, markeredgewidth=0,
                        clip_on=False, zorder=5)  # a dot at 0 is drawn whole, over the axis line
    dots.set_gid(gid)  # names the group of dots in the SVG, for the count check
    axis.set_ylim(-(len(levels) + 1) * step, top)
    axis.axhline(0, color=MUTED, linewidth=0.8)
    axis.set_yticks([tick for tick in axis.get_yticks() if 0 <= tick <= top])
    return len(xs)


def dots_in_svg(name, gid):
    """Count the dots matplotlib wrote inside the SVG group named gid."""
    with open(os.path.join(OUT, name), encoding="utf-8") as file:
        svg = file.read()
    group = re.search(r'<g id="' + re.escape(gid) + r'">(.*?)</g>', svg, re.S)
    return len(re.findall(r"<use ", group.group(1))) if group else -1


expected_dots = {}  # (file, gid) -> the count printed on the chart


# ---- Chart 1: Dice per case ---------------------------------------------------
# Bars 0.025 wide from 0 to 1. A dashed line marks each region's median.
# Cases below 0.5 are also counted in words, because a bar one case tall is
# hard to see.
figure, axes = plt.subplots(3, 1, figsize=(7, 6.6), sharex=True, constrained_layout=True)
for axis, (region, name) in zip(axes, REGIONS):
    values = scores[f"dice_{region}"]
    axis.hist(values, bins=np.linspace(0, 1, 41), color=BAR, edgecolor="white", linewidth=1)
    median = values.median()
    axis.axvline(median, color=INK, linestyle="--", linewidth=1)
    axis.text(median - 0.01, axis.get_ylim()[1] * 0.9, f"median {median:.3f}", ha="right", va="top")
    low = int((values < 0.5).sum())
    axis.text(0.02, axis.get_ylim()[1] * 0.9, f"{low} cases below 0.5, one dot each below the axis", ha="left", va="top", color=MUTED)
    drawn = mark_cases(axis, values[values < 0.5], 1.0, f"dice-low-{region}")
    expected_dots[("chart_dice_per_case.svg", f"dice-low-{region}")] = (low, drawn)
    axis.set_title(name, loc="left", fontsize=10, fontweight="bold")
    axis.set_ylabel("Cases")
    axis.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    axis.set_axisbelow(True)
    axis.spines[["top", "right"]].set_visible(False)
axes[-1].set_xlabel(f"Dice score per case (1 = the outlines match exactly); all {n_cases} locked-test cases")
axes[-1].set_xlim(0, 1)
save(figure, "chart_dice_per_case.svg")

# ---- Chart 2: HD95 per case -----------------------------------------------------
# Bars 1 mm wide from 0 to 40 mm. Larger values (including the 373.13 mm
# penalty for a miss or a false alarm) would squash the rest of the chart,
# so they are not drawn as bars; each panel says in words how many there are.
LIMIT_MM = 40
TAIL_MM = 10  # from here on, bars are mostly one or two cases tall
PENALTY_MM = 373.13  # docs/METRIC_RULES.md 4; compared at 2 decimals
figure, axes = plt.subplots(3, 1, figsize=(7, 6.6), sharex=True, constrained_layout=True)
for axis, (region, name) in zip(axes, REGIONS):
    values = scores[f"hd95_{region}_mm"]
    axis.hist(values[values <= LIMIT_MM], bins=np.arange(0, LIMIT_MM + 1, 1), color=BAR, edgecolor="white", linewidth=1)
    median = values.median()
    axis.axvline(median, color=INK, linestyle="--", linewidth=1)
    axis.text(median + 0.6, axis.get_ylim()[1] * 0.9, f"median {median:.1f} mm", ha="left", va="top")
    tail = values[(values >= TAIL_MM) & (values <= LIMIT_MM)]
    beyond = int((values > LIMIT_MM).sum())
    penalties = int((values.round(2) == PENALTY_MM).sum())
    note = f"{beyond} cases above {LIMIT_MM} mm, not drawn"
    if penalties:
        note += f"\n(including {penalties} at the {PENALTY_MM} mm penalty)"
    note = f"{len(tail)} cases from {TAIL_MM} to {LIMIT_MM} mm, one dot each below the axis\n" + note
    axis.text(LIMIT_MM - 0.5, axis.get_ylim()[1] * 0.9, note, ha="right", va="top", color=MUTED)
    drawn = mark_cases(axis, tail, LIMIT_MM, f"hd95-tail-{region}")
    expected_dots[("chart_hd95_per_case.svg", f"hd95-tail-{region}")] = (len(tail), drawn)
    axis.set_title(name, loc="left", fontsize=10, fontweight="bold")
    axis.set_ylabel("Cases")
    axis.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    axis.set_axisbelow(True)
    axis.spines[["top", "right"]].set_visible(False)
axes[-1].set_xlabel(f"HD95 per case in mm (lower is better); all {n_cases} locked-test cases")
axes[-1].set_xlim(0, LIMIT_MM)
save(figure, "chart_hd95_per_case.svg")

# ---- Check: the dots in each saved file equal the counts printed on the chart.
for (name, gid), (printed, drawn) in expected_dots.items():
    in_file = dots_in_svg(name, gid)
    print(f"{name} {gid}: printed {printed}, drawn {drawn}, dots in file {in_file}")
    if not printed == drawn == in_file:
        raise SystemExit("STOP: the dots do not match the printed count.")
print("Dot counts match the printed counts in every panel.")
