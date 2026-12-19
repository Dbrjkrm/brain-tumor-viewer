# =============================================================================
# scripts/13_summarize.py  (Session 13)
#
# What this file is for:
#   Turn the per-case scores of the locked-test run into the summary numbers,
#   tables and one figure that the write-up and website will use, following
#   docs/METRIC_RULES.md section 5 exactly. Nothing here is typed by hand: every
#   number is calculated from metrics_per_case.csv (made by scripts/score_run.py).
#
# Inputs (arguments, in order):
#   1. the locked-test metrics_per_case.csv
#   2. the seen-sanity metrics_per_case.csv (optimistic; shown only for contrast)
#   3. the folder to write into (normally results)
# Run:
#   .\.venv\Scripts\python.exe scripts\13_summarize.py results\locked_test\metrics_per_case.csv results\seen_sanity\metrics_per_case.csv results
#
# Outputs (in the output folder):
#   summary.json            the headline numbers, per region and metric
#   summary_by_source.csv   short table by raw source label (10 labels)
#   summary_by_institution.csv  every METRIC_RULES.md 5 statistic for the 8
#                           institution groups used in the split (source
#                           label without "_Additional"), one row per region
#   summary_all_vs_present.csv  all cases next to reference-present cases
#   held_out_vs_seen.csv    locked test next to the seen cases
#   worst_20_cases.csv      the 20 cases with the lowest case score
#   figures/dice_histograms.png   how Dice is spread, one panel per region
# =============================================================================

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")                  # draw to a file, no window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REGIONS = ["WT", "TC", "ET"]
CASE_TYPES = ["both_present", "miss", "false_alarm", "both_empty"]
SMALL_GROUP = 5                        # METRIC_RULES.md 5: groups under 5 cases are flagged

locked_csv, seen_csv, out_folder = sys.argv[1], sys.argv[2], sys.argv[3]
locked = pd.read_csv(locked_csv)
seen = pd.read_csv(seen_csv)
os.makedirs(os.path.join(out_folder, "figures"), exist_ok=True)


def describe(values):
    """n, mean, sample SD (divide by n - 1), median, 25th and 75th percentiles
    (linear interpolation), minimum and maximum, at full precision."""
    values = np.asarray(values, dtype=float)
    if len(values) == 0:
        return {"n": 0}
    return {"n": int(len(values)),
            "mean": float(values.mean()),
            "sd": float(values.std(ddof=1)) if len(values) > 1 else None,
            "median": float(np.median(values)),
            "q25": float(np.percentile(values, 25)),
            "q75": float(np.percentile(values, 75)),
            "min": float(values.min()),
            "max": float(values.max())}


# ---- 1. Headline numbers (METRIC_RULES.md 5) --------------------------------
# The case score (mean of the three Dice values) is the one the demo-case rule
# uses (METHODS_NOTES.md 7); it is also used to rank the worst cases below.
locked["case_score"] = locked[[f"dice_{r}" for r in REGIONS]].mean(axis=1)

summary = {
    "what_this_is": "Locked test set: held-out cases, scored once under docs/METRIC_RULES.md.",
    "source_file": locked_csv.replace("\\", "/"),
    "cases": int(len(locked)),
    "patients": int(locked["patient_id"].nunique()),
    "patients_with_two_or_more_cases": int((locked["patient_id"].value_counts() > 1).sum()),
    "voxel_spacings_mm": sorted(locked["spacing_mm"].astype(str).unique().tolist()),
    "regions": {},
}
for region in REGIONS:
    present = locked[f"reference_voxels_{region}"] > 0      # second view: region exists
    summary["regions"][region] = {
        "all_cases": {"dice": describe(locked[f"dice_{region}"]),
                      "hd95_mm": describe(locked[f"hd95_{region}_mm"])},
        "reference_region_present_only": {
            "dice": describe(locked.loc[present, f"dice_{region}"]),
            "hd95_mm": describe(locked.loc[present, f"hd95_{region}_mm"])},
        "case_type_counts": {t: int((locked[f"case_type_{region}"] == t).sum())
                             for t in CASE_TYPES},
        # Extra count, added after the results were seen (METRIC_RULES.md,
        # "Changes after approval"); it changes no score. Both outlines exist
        # but share no voxel at all. With both present, Dice is exactly 0 only
        # when the shared voxel count is 0.
        "both_present_but_no_shared_voxels": int(
            ((locked[f"case_type_{region}"] == "both_present")
             & (locked[f"dice_{region}"] == 0)).sum()),
    }
with open(os.path.join(out_folder, "summary.json"), "w") as handle:
    json.dump(summary, handle, indent=2)

# ---- 2. By source collection ----------------------------------------------------
rows = []
for source, group in locked.groupby("source"):
    row = {"source": source, "cases": len(group), "patients": group["patient_id"].nunique(),
           "too_small_to_compare": len(group) < SMALL_GROUP}
    for region in REGIONS:
        row[f"dice_{region}_mean"] = group[f"dice_{region}"].mean()
        row[f"dice_{region}_median"] = group[f"dice_{region}"].median()
        row[f"hd95_{region}_median_mm"] = group[f"hd95_{region}_mm"].median()
    rows.append(row)
pd.DataFrame(rows).sort_values("cases", ascending=False).to_csv(
    os.path.join(out_folder, "summary_by_source.csv"), index=False)

# ---- 2b. By institution group (METRIC_RULES.md 5) -------------------------------
# The groups the split was stratified by (scripts/05_make_split.py): the source
# label without "_Additional", because e.g. UCSF-PDGM and UCSF-PDGM_Additional
# are the same hospital. Every statistic the rules ask for, per region.
locked["institution"] = locked["source"].str.replace("_Additional", "", regex=False)
rows = []
for institution, group in locked.groupby("institution"):
    for region in REGIONS:
        row = {"institution": institution, "cases": len(group),
               "patients": group["patient_id"].nunique(),
               "too_small_to_compare": len(group) < SMALL_GROUP, "region": region}
        for metric, column in [("dice", f"dice_{region}"), ("hd95_mm", f"hd95_{region}_mm")]:
            stats = describe(group[column])
            for key in ["mean", "sd", "median", "q25", "q75"]:
                row[f"{metric}_{key}"] = stats[key]
        for case_type in CASE_TYPES:
            row[case_type] = int((group[f"case_type_{region}"] == case_type).sum())
        row["both_present_but_no_shared_voxels"] = int(
            ((group[f"case_type_{region}"] == "both_present") & (group[f"dice_{region}"] == 0)).sum())
        rows.append(row)
institutions = pd.DataFrame(rows)
institutions = institutions.sort_values(["cases", "institution"], ascending=[False, True], kind="stable")
institutions.to_csv(os.path.join(out_folder, "summary_by_institution.csv"), index=False)

# ---- 2c. All cases next to reference-present cases (METRIC_RULES.md 4) -----------
rows = []
for region in REGIONS:
    for view in ["all_cases", "reference_region_present_only"]:
        row = {"region": region, "view": view}
        for metric in ["dice", "hd95_mm"]:
            stats = summary["regions"][region][view][metric]
            row["n"] = stats["n"]
            for key in ["mean", "sd", "median", "q25", "q75"]:
                row[f"{metric}_{key}"] = stats[key]
        rows.append(row)
pd.DataFrame(rows).to_csv(os.path.join(out_folder, "summary_all_vs_present.csv"), index=False)

# ---- 3. Held out versus seen ---------------------------------------------------
rows = []
for label, table in [("locked test (held out): the result", locked),
                     ("BraTS 2018 development cases: may be optimistic, not the result", seen)]:
    for region in REGIONS:
        rows.append({"set": label, "region": region, "cases": len(table),
                     "dice_mean": table[f"dice_{region}"].mean(),
                     "dice_median": table[f"dice_{region}"].median(),
                     "hd95_mean_mm": table[f"hd95_{region}_mm"].mean(),
                     "hd95_median_mm": table[f"hd95_{region}_mm"].median()})
pd.DataFrame(rows).to_csv(os.path.join(out_folder, "held_out_vs_seen.csv"), index=False)

# ---- 4. The 20 worst cases (lowest case score; ties: lower case number) ---------
columns = ["case_id", "patient_id", "source", "case_score"]
for region in REGIONS:
    columns += [f"dice_{region}", f"hd95_{region}_mm", f"case_type_{region}",
                f"reference_voxels_{region}", f"predicted_voxels_{region}"]
worst = locked.sort_values(["case_score", "case_id"]).head(20)[columns]
worst.to_csv(os.path.join(out_folder, "worst_20_cases.csv"), index=False)

# ---- 5. Figure: how Dice is spread, one panel per region ------------------------
# One series per panel, so one colour (the palette's first slot) and no legend.
BAR, TEXT, MUTED = "#257de0", "#191919", "#666666"
figure, axes = plt.subplots(1, 3, figsize=(12, 3.6), sharey=True)
bins = np.linspace(0, 1, 21)                                # 20 bins of width 0.05
for axis, region in zip(axes, REGIONS):
    values = locked[f"dice_{region}"]
    # A thin white edge between bars: a thick one hid bars only 1-3 cases tall,
    # which are exactly the failures this figure is meant to show (found Dec 18).
    axis.hist(values, bins=bins, color=BAR, edgecolor="white", linewidth=0.5)
    low = int((values < 0.5).sum())
    # One small tick per case below 0.5, so a single failed case is visible even
    # when its bar is only one case tall.
    axis.plot(values[values < 0.5], [-4] * low, linestyle="none", marker="|",
              markersize=8, color=TEXT, clip_on=False)
    axis.text(0.03, 0.95, f"{low} case{'s' if low != 1 else ''} below 0.5",
              transform=axis.transAxes, color=TEXT, fontsize=9, va="top")
    axis.set_title(f"{region}  (n = {len(values)}, median {values.median():.3f})",
                   color=TEXT, fontsize=11)
    axis.set_xlabel("Dice (1 = same as the reference outline)", color=MUTED)
    axis.set_xlim(0, 1)
    for side in ["top", "right"]:
        axis.spines[side].set_visible(False)
    axis.tick_params(colors=MUTED)
    axis.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    axis.set_axisbelow(True)
axes[0].set_ylabel("Number of cases", color=MUTED)
# One height for all three panels, from the tallest bar in any panel, with a
# little room below zero for the ticks (the panels share this scale).
tallest = max(np.histogram(locked[f"dice_{region}"], bins=bins)[0].max() for region in REGIONS)
axes[0].set_ylim(-8, tallest * 1.08)
figure.suptitle("Dice per case on the held-out locked test set", color=TEXT, fontsize=12)
figure.tight_layout()
figure.savefig(os.path.join(out_folder, "figures", "dice_histograms.png"), dpi=150)

print(json.dumps({r: {"dice_mean": summary["regions"][r]["all_cases"]["dice"].get("mean"),
                      "dice_median": summary["regions"][r]["all_cases"]["dice"].get("median"),
                      "hd95_median_mm": summary["regions"][r]["all_cases"]["hd95_mm"].get("median"),
                      "case_types": summary["regions"][r]["case_type_counts"]}
                  for r in REGIONS}, indent=2))
