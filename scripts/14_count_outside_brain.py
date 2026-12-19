# =============================================================================
# scripts/14_count_outside_brain.py  (Session 14)
#
# What this file is for:
#   Count, for each of the 12 shortlisted demo cases, how many voxels of the AI
#   outline and of the reference outline lie OUTSIDE the brain, where all four
#   scans are 0 (the scans are skull-stripped, so everything outside the brain
#   is exactly 0). Nothing is removed or changed; this only counts.
#
# How it fits the project:
#   Asked for by Debraj on Dec 19, 2026, after he saw small AI marks just outside
#   the brain's edge in case 00732 in 3D Slicer. A reference voxel outside the
#   brain could point to a file problem (step 5 of the demo rule); an AI voxel
#   outside the brain is the model's own error and is reported, not fixed.
#
# Inputs (outside the repo): the 12 cases in C:\BrainTumorData\cases and the
#   locked-test predictions. Output (numbers only): results/demo_selection/outside_brain_counts.csv
# Run: .\.venv\Scripts\python.exe scripts\14_count_outside_brain.py
# =============================================================================

import os

import nibabel as nib
import numpy as np
import pandas as pd
from scipy import ndimage

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASES = r"C:\BrainTumorData\cases"
LOCKED_RUN = r"C:\BrainTumorData\kaggle_out\12_locked_test\12_locked_test"
SHORTLIST = os.path.join(PROJECT, "results", "demo_selection", "shortlist_12.csv")
OUTPUT = os.path.join(PROJECT, "results", "demo_selection", "outside_brain_counts.csv")

rows = []
for case_id in pd.read_csv(SHORTLIST)["case_id"]:
    def load(path):
        image = nib.load(path)
        return image, np.asanyarray(image.dataobj)

    # "Outside the brain" = all four scans are exactly 0 at that voxel.
    scans = [load(os.path.join(CASES, case_id, f"{case_id}_{s}.nii.gz"))[1]
             for s in ("t1ce", "t1", "t2", "flair")]
    outside = np.all([scan == 0 for scan in scans], axis=0)
    ref_image, reference = load(os.path.join(CASES, case_id, f"{case_id}_seg.nii.gz"))
    prediction = load(os.path.join(LOCKED_RUN, f"{case_id}_pred_labels.nii.gz"))[1]

    ai_outside = (prediction > 0) & outside
    ref_outside = (reference > 0) & outside
    row = {"case_id": case_id,
           "ai_voxels": int((prediction > 0).sum()), "ai_voxels_outside_brain": int(ai_outside.sum()),
           "reference_voxels": int((reference > 0).sum()),
           "reference_voxels_outside_brain": int(ref_outside.sum())}
    for label in (1, 2, 4):
        row[f"ai_outside_label_{label}"] = int(((prediction == label) & outside).sum())

    if ai_outside.any():
        # Where they are: the S (up-down) range in mm, and how far from the brain.
        affine = ref_image.affine
        positions = (affine @ np.c_[np.argwhere(ai_outside), np.ones(int(ai_outside.sum()))].T)[:3]
        row["ai_outside_S_mm_min"] = float(positions[2].min())
        row["ai_outside_S_mm_max"] = float(positions[2].max())
        row["ai_outside_x_mm_min"] = float(positions[0].min())
        row["ai_outside_x_mm_max"] = float(positions[0].max())
        distance = ndimage.distance_transform_edt(outside, sampling=ref_image.header.get_zooms()[:3])
        row["ai_outside_max_mm_from_brain"] = float(distance[ai_outside].max())
    rows.append(row)
    print(case_id, "AI outside:", row["ai_voxels_outside_brain"], "| reference outside:",
          row["reference_voxels_outside_brain"])

pd.DataFrame(rows).to_csv(OUTPUT, index=False)
print("Saved", OUTPUT)
