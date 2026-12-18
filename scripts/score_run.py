# =============================================================================
# scripts/score_run.py  (Session 12; used again in Session 13)
#
# What this file is for:
#   Score every case of one finished Kaggle run, following docs/METRIC_RULES.md:
#   Dice and HD95 for WT, TC and ET, the empty-region rules, and a check that
#   every case in the frozen list has a result. It writes one row per case to
#   <output folder>/metrics_per_case.csv. Summaries and figures are made from
#   that file by a separate script (Session 13), so every number traces back
#   to it.
#
# Inputs: a run folder downloaded from Kaggle into C:\BrainTumorData (with
#   <case>_pred_labels.nii.gz, <case>_reference_seg.nii.gz, <case>_record.json
#   per case) and the name of the frozen list it ran on.
# Example (from the project folder):
#   .\.venv\Scripts\python.exe scripts\score_run.py seen_sanity C:\BrainTumorData\kaggle_out\10_seen_sanity\10_seen_sanity results\seen_sanity
# =============================================================================

import csv
import json
import os
import sys
import time

import nibabel
import numpy as np

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT, "evaluation"))
from metrics import REGION_NAMES, regions_from_labels, score_region

list_name, run_folder, output_folder = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(output_folder, exist_ok=True)

# The frozen list, with each case's patient and source (for the by-source tables).
with open(os.path.join(PROJECT, "data_lists", f"{list_name}.csv")) as handle:
    cases = list(csv.DictReader(handle))

rows, missing = [], []
started = time.time()
for number, case in enumerate(cases, start=1):
    case_id = case["case_id"]
    stem = os.path.join(run_folder, case_id)
    if not os.path.exists(stem + "_record.json"):
        missing.append(case_id)          # never silently dropped (METRIC_RULES.md 6)
        continue
    record = json.load(open(stem + "_record.json"))
    prediction_image = nibabel.load(stem + "_pred_labels.nii.gz")
    reference_image = nibabel.load(stem + "_reference_seg.nii.gz")

    # Same grid and same position information, or stop (METRIC_RULES.md 1.5).
    if (prediction_image.shape != reference_image.shape
            or not np.allclose(prediction_image.affine, reference_image.affine)):
        raise SystemExit(f"{case_id}: prediction and reference grids differ. Stop.")
    # Voxel size in mm, read from the header (expected 1 x 1 x 1).
    spacing = tuple(float(z) for z in reference_image.header.get_zooms()[:3])

    # regions_from_labels stops with an error on any label other than 0, 1, 2, 4.
    predicted = regions_from_labels(np.asarray(prediction_image.dataobj))
    reference = regions_from_labels(np.asarray(reference_image.dataobj))

    row = {"case_id": case_id, "patient_id": case["patient_id"], "source": case["source"],
           "spacing_mm": "x".join(f"{z:g}" for z in spacing),
           "reference_labels_ok": record["reference_labels_ok"]}
    for name in REGION_NAMES:
        score = score_region(predicted[name], reference[name], spacing)
        row[f"dice_{name}"] = score["dice"]
        row[f"hd95_{name}_mm"] = score["hd95"]
        row[f"case_type_{name}"] = score["case_type"]
        row[f"reference_voxels_{name}"] = int(reference[name].sum())
        row[f"predicted_voxels_{name}"] = int(predicted[name].sum())
    rows.append(row)
    if number % 25 == 0:
        print(f"{number}/{len(cases)} scored ({time.time() - started:.0f} s)")

with open(os.path.join(output_folder, "metrics_per_case.csv"), "w", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
completeness = {"list": list_name, "cases_in_list": len(cases), "cases_scored": len(rows),
                "missing_cases": missing}
with open(os.path.join(output_folder, "scoring_completeness.json"), "w") as handle:
    json.dump(completeness, handle, indent=2)
print(json.dumps(completeness, indent=2))
