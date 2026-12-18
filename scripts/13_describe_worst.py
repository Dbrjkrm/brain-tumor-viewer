# =============================================================================
# scripts/13_describe_worst.py  (Session 13)
#
# What this file is for:
#   Measure, in plain numbers, what went wrong in the 5 worst locked-test cases
#   (the 5 lowest case scores in results/worst_20_cases.csv, a rule fixed before
#   looking), so the one-line descriptions in docs/METHODS_NOTES.md are based
#   on measurements, not on guessing. No medical interpretation is made.
#
# For each case and region it reports: voxels in the reference and in the
#   prediction, how many separate pieces each has (connected with face, edge or
#   corner neighbours), and the distance between the two outlines' centres.
#   It also draws one picture per case (the two whole-tumor outlines on the
#   axial slice where they disagree most), saved OUTSIDE the repo in
#   C:\BrainTumorData\figures, because outlines of real patients' tumors are
#   patient data.
#
# Output in the repo (numbers only): results/worst_5_measurements.csv
# Run: .\.venv\Scripts\python.exe scripts\13_describe_worst.py
# =============================================================================

import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nibabel
import numpy as np
from scipy import ndimage

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT, "evaluation"))
from metrics import REGION_NAMES, regions_from_labels

RUN = r"C:\BrainTumorData\kaggle_out\12_locked_test\12_locked_test"
FIGURES = r"C:\BrainTumorData\figures"
ALL_NEIGHBOURS = np.ones((3, 3, 3), dtype=bool)   # face, edge and corner neighbours

worst = list(csv.DictReader(open(os.path.join(PROJECT, "results", "worst_20_cases.csv"))))[:5]

rows = []
for case in worst:
    case_id = case["case_id"]
    prediction = nibabel.load(os.path.join(RUN, f"{case_id}_pred_labels.nii.gz"))
    reference = nibabel.load(os.path.join(RUN, f"{case_id}_reference_seg.nii.gz"))
    predicted = regions_from_labels(np.asarray(prediction.dataobj))
    expected = regions_from_labels(np.asarray(reference.dataobj))
    for name in REGION_NAMES:
        p, r = predicted[name], expected[name]
        row = {"case_id": case_id, "source": case["source"], "region": name,
               "dice": float(case[f"dice_{name}"]), "case_type": case[f"case_type_{name}"],
               "reference_voxels": int(r.sum()), "predicted_voxels": int(p.sum()),
               "voxels_in_both": int((p & r).sum()),
               "reference_pieces": int(ndimage.label(r, ALL_NEIGHBOURS)[1]),
               "predicted_pieces": int(ndimage.label(p, ALL_NEIGHBOURS)[1])}
        # Distance between the centres of the two outlines, in mm (via the affine).
        if p.any() and r.any():
            centre_p = nibabel.affines.apply_affine(prediction.affine, ndimage.center_of_mass(p))
            centre_r = nibabel.affines.apply_affine(reference.affine, ndimage.center_of_mass(r))
            row["centre_distance_mm"] = float(np.linalg.norm(centre_p - centre_r))
        else:
            row["centre_distance_mm"] = ""
        rows.append(row)
        print(row)

    # Picture: the axial slice with the most whole-tumor disagreement. The run
    # kept only the outlines (no scans), so the outlines are drawn on a blank
    # grid. ".T" puts the front of the head at the top, patient's right on the
    # left (radiological), as in docs/ORIENTATION.md.
    disagreement = (predicted["WT"] ^ expected["WT"]).sum(axis=(0, 1))
    k = int(np.argmax(disagreement))
    figure, axis = plt.subplots(figsize=(5, 5))
    axis.imshow(np.zeros(predicted["WT"].shape[:2]).T, cmap="gray_r", origin="upper")
    axis.contour(expected["WT"][:, :, k].T, levels=[0.5], colors="#338ced", linewidths=1.2)
    axis.contour(predicted["WT"][:, :, k].T, levels=[0.5], colors="#e76624", linewidths=1.2)
    axis.set_title(f"{case_id}, slice {k}: reference WT (blue) vs AI WT (orange)", fontsize=8)
    axis.axis("off")
    figure.savefig(os.path.join(FIGURES, f"session13_{case_id}_worst.png"), dpi=120)
    plt.close(figure)

with open(os.path.join(PROJECT, "results", "worst_5_measurements.csv"), "w", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
