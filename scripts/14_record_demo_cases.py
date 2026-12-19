# =============================================================================
# scripts/14_record_demo_cases.py  (Session 14)
#
# What this file is for:
#   Step 6 of the demo-case rule (docs/METHODS_NOTES.md 7): save the shortlist
#   of 12, every drop with its reason (none), the final 8 as confirmed by
#   Debraj, each case's source collection and its citation, and a two-sentence
#   description of each case, in results/demo_cases.csv.
#
# How it fits the project:
#   The website's case list and the Methods page are written from this file.
#   Every number in the descriptions is read from files in results/ or from the
#   case files themselves (tumor side and size), never typed by hand.
#
# Inputs: results/demo_selection/ (shortlist_12.csv, step4_failure_pool.csv,
#   step1_eligible.csv, selection_log.json, slicer_eye_checks.csv,
#   kaggle_files_check.json, outside_brain_counts.csv) and, for the tumor side,
#   the case files in C:\BrainTumorData\cases (outside the repo).
# Output: results/demo_cases.csv
# Run: .\.venv\Scripts\python.exe scripts\14_record_demo_cases.py
# =============================================================================

import json
import os

import nibabel as nib
import numpy as np
import pandas as pd

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SELECTION = os.path.join(PROJECT, "results", "demo_selection")
CASES = r"C:\BrainTumorData\cases"
OUTPUT = os.path.join(PROJECT, "results", "demo_cases.csv")

# The final 8, as confirmed by Debraj on Dec 19, 2026 (no case was dropped).
CONFIRMED_FINAL = {"BraTS2021_00477", "BraTS2021_00526", "BraTS2021_00077", "BraTS2021_00006",
                   "BraTS2021_00021", "BraTS2021_00753", "BraTS2021_01054", "BraTS2021_00732"}
CONFIRMED_ON = "2026-12-19"

# Each case cites its own source collection (TCIA's reply, docs/DATA_ACCESS.md U7),
# copied from docs/DATA_ACCESS.md 3.4.
CITATIONS = {
    "UCSF-PDGM": ("Calabrese, E., et al. (2022). The University of California San Francisco "
                  "Preoperative Diffuse Glioma MRI (UCSF-PDGM) (Version 1) [Data set]. The Cancer "
                  "Imaging Archive. https://doi.org/10.7937/tcia.bdgf-8v37"),
    "UPENN-GBM": ("Bakas, S., et al. (2021). Multi-parametric magnetic resonance imaging (mpMRI) "
                  "scans for de novo Glioblastoma (GBM) patients from the University of Pennsylvania "
                  "Health System (UPENN-GBM) (Version 2) [Data set]. The Cancer Imaging Archive. "
                  "https://doi.org/10.7937/TCIA.709X-DN49"),
}
ALSO_CITE = ("RSNA-ASNR-MICCAI-BraTS-2021 dataset, DOI 10.7937/jc8x-9874, and the papers in "
             "docs/DATA_ACCESS.md 3.1-3.3")
REGION_NAMES = {"WT": "whole tumor", "TC": "tumor core", "ET": "enhancing tumor"}

shortlist = pd.read_csv(os.path.join(SELECTION, "shortlist_12.csv"))
eligible = pd.read_csv(os.path.join(SELECTION, "step1_eligible.csv"))
failures = pd.read_csv(os.path.join(SELECTION, "step4_failure_pool.csv")).set_index("case_id")
checks = pd.read_csv(os.path.join(SELECTION, "slicer_eye_checks.csv"), keep_default_na=False).set_index("case_id")
outside = pd.read_csv(os.path.join(SELECTION, "outside_brain_counts.csv")).set_index("case_id")
with open(os.path.join(SELECTION, "kaggle_files_check.json")) as handle:
    file_checks = json.load(handle)["cases"]
with open(os.path.join(SELECTION, "selection_log.json")) as handle:
    log = json.load(handle)

# ---- Step 5: drops and the final 8 ------------------------------------------
# A case is dropped only for a file problem: the code checks or Debraj's look.
shortlist["dropped"] = [not (file_checks[c]["ok"] and checks.loc[c, "files_ok"] == "yes")
                        for c in shortlist["case_id"]]
shortlist["drop_reason"] = ""
kept = shortlist[~shortlist["dropped"]]
rule_final = set(kept.groupby("group", sort=False).head(2)["case_id"])   # first two left in each group
assert rule_final == CONFIRMED_FINAL, "the confirmed 8 differ from what the rule gives"


def tumor_side(case_id):
    """Which side of the patient the reference whole tumor is on, from the file
    header: compare the tumor's centre with the brain's centre along x (RAS:
    larger x = patient's right). 'unclear' if under 75% of it lies on one side."""
    scan = nib.load(os.path.join(CASES, case_id, f"{case_id}_t1ce.nii.gz"))
    seg = np.asanyarray(nib.load(os.path.join(CASES, case_id, f"{case_id}_seg.nii.gz")).dataobj)

    def x_mm(mask):
        points = np.argwhere(mask)
        return (scan.affine @ np.c_[points, np.ones(len(points))].T)[0]

    brain_x = x_mm(np.asanyarray(scan.dataobj) > 0).mean()
    right_share = float((x_mm(seg > 0) > brain_x).mean())
    if right_share >= 0.75:
        return "right"
    if right_share <= 0.25:
        return "left"
    return "unclear"


# Dice is shown to 3 decimal places, as docs/METRIC_RULES.md 5 says (changed from
# 2 places on Dec 19, 2026, at Debraj's request, before the descriptions were
# shown on the site).
def dice_text(row):
    return f"Dice WT {row['dice_WT']:.3f}, TC {row['dice_TC']:.3f}, ET {row['dice_ET']:.3f}"


def describe(row, side):
    """Two sentences on what the case shows, built from the numbers."""
    case_id, mL = row["case_id"], row["reference_voxels_WT"] / 1000   # 1 mm voxels: 1,000 = 1 mL
    group, slot = row["group"], row["slot"]
    if group == "1 typical":
        distance = (eligible["case_score"] - log["median_case_score"]).abs().round(12)
        tied = int((distance == round(abs(row["case_score"] - log["median_case_score"]), 12)).sum())
        closeness = (f"one of the {tied} cases equally closest to" if tied > 1 else "close to")
        return (f"A typical case: its score ({row['case_score']:.3f}) is {closeness} the median "
                f"score of the {log['eligible_cases']} eligible cases ({log['median_case_score']:.3f}). "
                f"A tumor of about {mL:.0f} mL on the patient's {side}, where the AI and reference "
                f"outlines largely overlap ({dice_text(row)}).")
    if group == "2 good":
        second = (f"A tumor of about {mL:.0f} mL on the patient's {side}, with close agreement "
                  f"between the outlines ({dice_text(row)})")
        note = checks.loc[case_id, "notes"]
        if note:
            second += f"; image-quality note from the Slicer check: {note}"
        return (f"A good case: its score ({row['case_score']:.3f}) is near the middle of the top "
                f"quarter (87.5th percentile {log['p87_5_case_score']:.3f}), not the very best. "
                + second + ".")
    if group == "3 failure":
        f = failures.loc[case_id]
        region = f["weakest_region"]
        pred, ref = int(f[f"predicted_voxels_{region}"]), int(f[f"reference_voxels_{region}"])
        what = {"under-call": "the AI marked too little", "over-call": "the AI marked too much"}[f["kind"]]
        return (f"A clear failure in which {what}: in the {REGION_NAMES[region]} it marked {pred:,} "
                f"voxels where the reference has {ref:,} (Dice {row[f'dice_{region}']:.3f}). "
                f"The reference whole tumor is about {mL:.0f} mL, on the patient's {side} "
                f"(case score {row['case_score']:.3f}; {dice_text(row)}).")
    # group 4: variety
    ai_wt = int(outside.loc[case_id, "ai_voxels"])
    out = int(outside.loc[case_id, "ai_voxels_outside_brain"])
    if slot == 1:
        first = (f"The smallest reference whole tumor among the eligible cases "
                 f"({int(row['reference_voxels_WT']):,} voxels, about {mL:.0f} mL), on the patient's {side}.")
    elif slot == 2:
        first = (f"Stands in for a case without enhancing tumor, because no eligible case lacks one "
                 f"(the rule's stated fallback): the second-smallest reference whole tumor "
                 f"({int(row['reference_voxels_WT']):,} voxels), on the patient's {side}.")
    else:
        first = (f"The largest reference whole tumor among the eligible cases "
                 f"({int(row['reference_voxels_WT']):,} voxels, about {mL:.0f} mL), on the patient's {side}.")
    second = f"The AI outline has {ai_wt:,} whole-tumor voxels ({dice_text(row)})"
    if out:
        verb = "lies" if out == 1 else "lie"
        second += f", and {out:,} of them {verb} just outside the brain's edge"
    return first + " " + second + "."


rows = []
for _, row in shortlist.iterrows():
    case_id = row["case_id"]
    side = tumor_side(case_id)
    source = file_checks[case_id]["source_collection_from_tcia_folder"]
    assert source == row["source"], f"{case_id}: TCIA folder and mapping table disagree"
    rows.append({
        "case_id": case_id, "patient_id": row["patient_id"],
        "status": "final" if case_id in CONFIRMED_FINAL else "reserve",
        "group": row["group"], "slot": row["slot"], "why_picked": row["why_picked"],
        "case_score": row["case_score"], "dice_WT": row["dice_WT"], "dice_TC": row["dice_TC"],
        "dice_ET": row["dice_ET"], "reference_voxels_WT": row["reference_voxels_WT"],
        "tumor_side_from_header": side,
        "files_checked_in_code": "pass" if file_checks[case_id]["ok"] else "fail",
        "slicer_check_by_eye": "files fine" if checks.loc[case_id, "files_ok"] == "yes" else "problem",
        "slicer_check_notes": checks.loc[case_id, "notes"],
        "dropped": "yes" if row["dropped"] else "no", "drop_reason": row["drop_reason"],
        "ai_voxels_outside_brain": int(outside.loc[case_id, "ai_voxels_outside_brain"]),
        "reference_voxels_outside_brain": int(outside.loc[case_id, "reference_voxels_outside_brain"]),
        "source_collection": source, "tcia_folder": file_checks[case_id]["tcia_folder"],
        "source_collection_citation": CITATIONS[source], "also_cite": ALSO_CITE,
        "description": describe(row, side),
        "final_8_confirmed_by": "Debraj Karmaker" if case_id in CONFIRMED_FINAL else "",
        "final_8_confirmed_on": CONFIRMED_ON if case_id in CONFIRMED_FINAL else "",
    })

table = pd.DataFrame(rows)
table.to_csv(OUTPUT, index=False)
final = table[table["status"] == "final"]
print(f"Saved {OUTPUT}: {len(table)} shortlisted, {int((table['dropped'] == 'yes').sum())} dropped, "
      f"{len(final)} final")
print("Final 8 by source collection:", final["source_collection"].value_counts().to_dict())
for _, r in table.iterrows():
    print(f"\n{r['status'].upper()} {r['case_id']} ({r['source_collection']}, {r['group']}):\n  {r['description']}")
