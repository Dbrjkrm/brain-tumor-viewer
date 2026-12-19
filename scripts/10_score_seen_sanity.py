# =============================================================================
# scripts/10_score_seen_sanity.py  (Session 10)
#
# What this file is for:
#   Three tests that the whole pipeline is right, run on the 20 seen_sanity
#   cases (from the BraTS 2018 set used to develop the model; which of them were in
#   its training group is unknown; data_lists/seen_sanity.csv):
#     1. Seen-case check: Dice per region on all 20 cases, compared with the
#        bundle's reported numbers. These scores MAY BE OPTIMISTIC and
#        must never be presented as the result.
#     2. Channel-swap test: on 3 cases the scans were fed in reversed order
#        (FLAIR, T2, T1, T1c). Dice should collapse, proving the order matters
#        and that our normal order is the one the model expects.
#     3. Label test: the reference outline scored against itself must give
#        exactly 1.0 through our own code (a "perfect prediction").
#
# The pass/fail rules below were written BEFORE the results were seen
# (Dec 18, 2026), so they cannot be bent to fit the numbers.
#
# Inputs: C:\BrainTumorData\kaggle_out\10_seen_sanity\ (downloaded from Kaggle).
# Outputs (numbers only, no scan data): results/seen_sanity/.
# Run: .\.venv\Scripts\python.exe scripts\10_score_seen_sanity.py
# =============================================================================

import csv
import glob
import json
import math
import os
import sys

import nibabel
import numpy as np

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT, "evaluation"))
from metrics import REGION_NAMES, dice, regions_from_labels

RUN_FOLDER = r"C:\BrainTumorData\kaggle_out\10_seen_sanity\10_seen_sanity"
OUT_FOLDER = os.path.join(PROJECT, "results", "seen_sanity")
os.makedirs(OUT_FOLDER, exist_ok=True)

# The bundle README's reported Dice (its authors' own 42-case validation split).
REPORTED = {"WT": 0.9026, "TC": 0.8559, "ET": 0.7905}
# Pass/fail rules, fixed before seeing results:
ALLOWED_SHORTFALL = 0.05     # seen-case mean may be at most this far BELOW reported
REQUIRED_SWAP_DROP = 0.20    # swapped order must lower mean Dice by at least this much

case_ids = [row["case_id"] for row in
            csv.DictReader(open(os.path.join(PROJECT, "data_lists", "seen_sanity.csv")))]


def load_regions(path):
    """Load a 1/2/4 label map and return its WT/TC/ET masks plus its affine."""
    image = nibabel.load(path)
    return regions_from_labels(np.asarray(image.dataobj)), image.affine


rows = []
label_test_failures = []
swap_rows = []
for case_id in case_ids:
    stem = os.path.join(RUN_FOLDER, case_id)
    reference, reference_affine = load_regions(stem + "_reference_seg.nii.gz")
    prediction, prediction_affine = load_regions(stem + "_pred_labels.nii.gz")
    if not np.allclose(reference_affine, prediction_affine):
        raise SystemExit(f"{case_id}: prediction and reference grids differ. Stop.")
    raw = np.asarray(nibabel.load(stem + "_pred_channels_TC_WT_ET.nii.gz").dataobj) > 0
    raw_regions = {"TC": raw[..., 0], "WT": raw[..., 1], "ET": raw[..., 2]}
    record = json.load(open(stem + "_record.json"))

    row = {"case_id": case_id, "labels_ok": record["reference_labels_ok"],
           "inference_seconds": record["inference_seconds"]}
    for name in REGION_NAMES:
        row[f"dice_{name}"] = dice(prediction[name], reference[name])
        row[f"dice_{name}_raw_channels"] = dice(raw_regions[name], reference[name])
        row[f"reference_voxels_{name}"] = int(reference[name].sum())
        # Label test: the reference against itself.
        self_score = dice(reference[name], reference[name])
        if reference[name].any() and self_score != 1.0:
            label_test_failures.append((case_id, name, self_score))
    rows.append(row)

    swapped_path = stem + "_SWAPPED_pred_labels.nii.gz"
    if os.path.exists(swapped_path):
        swapped, _ = load_regions(swapped_path)
        swap_rows.append({"case_id": case_id,
                          **{f"dice_{n}_correct_order": row[f"dice_{n}"] for n in REGION_NAMES},
                          **{f"dice_{n}_swapped_order": dice(swapped[n], reference[n])
                             for n in REGION_NAMES}})


def mean_ignoring_nan(values):
    """Mean of the numbers that are not nan (nan = region empty in both)."""
    numbers = [v for v in values if not math.isnan(v)]
    return sum(numbers) / len(numbers) if numbers else float("nan")


summary = {
    "WARNING": ("SEEN cases: these 20 come from the BraTS 2018 set used to develop the model "
                "(individual training assignments unknown). These scores may be optimistic "
                "and are NOT the project's result."),
    "n_cases": len(rows),
    "all_reference_labels_ok": all(r["labels_ok"] for r in rows),
    "reported_by_bundle": REPORTED,
    "rules_fixed_before_results": {"allowed_shortfall": ALLOWED_SHORTFALL,
                                   "required_swap_drop": REQUIRED_SWAP_DROP},
    "seen_check": {}, "swap_test": {}, "label_test": {},
}
for name in REGION_NAMES:
    values = [r[f"dice_{name}"] for r in rows]
    mean = mean_ignoring_nan(values)
    summary["seen_check"][name] = {
        "mean_dice": round(mean, 4),
        "mean_dice_raw_channels": round(mean_ignoring_nan([r[f"dice_{name}_raw_channels"] for r in rows]), 4),
        "min_dice": round(min(v for v in values if not math.isnan(v)), 4),
        "cases_empty_in_both": sum(1 for v in values if math.isnan(v)),
        "passes": bool(mean >= REPORTED[name] - ALLOWED_SHORTFALL),
    }
for name in REGION_NAMES:
    correct = mean_ignoring_nan([r[f"dice_{name}_correct_order"] for r in swap_rows])
    swapped = mean_ignoring_nan([r[f"dice_{name}_swapped_order"] for r in swap_rows])
    summary["swap_test"][name] = {"mean_correct_order": round(correct, 4),
                                  "mean_swapped_order": round(swapped, 4),
                                  "passes": bool(correct - swapped >= REQUIRED_SWAP_DROP)}
summary["swap_test"]["n_cases"] = len(swap_rows)
summary["label_test"] = {"failures": label_test_failures, "passes": not label_test_failures}

with open(os.path.join(OUT_FOLDER, "seen_sanity_dice_per_case.csv"), "w", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in rows)
with open(os.path.join(OUT_FOLDER, "swap_test_per_case.csv"), "w", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(swap_rows[0].keys()))
    writer.writeheader()
    writer.writerows({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in swap_rows)
with open(os.path.join(OUT_FOLDER, "seen_sanity_summary.json"), "w") as handle:
    json.dump(summary, handle, indent=2)
print(json.dumps(summary, indent=2))
