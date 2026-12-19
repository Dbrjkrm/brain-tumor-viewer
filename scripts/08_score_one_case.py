# =============================================================================
# scripts/08_score_one_case.py  (Session 8)
#
# What this file is for:
#   Score the model's prediction for ONE case against the expert-approved
#   reference outline, region by region (WT, TC, ET), with our own tested Dice
#   function (evaluation/metrics.py). It also draws three slices per region
#   showing both outlines, for looking at by eye.
#
# How it fits the project:
#   PLAN.md Session 8. The case is BraTS2021_00106, a seen_sanity case: the
#   model was developed on the BraTS 2018 set it comes from (training group
#   unknown), so these scores may be OPTIMISTIC and are never the result.
#   Inputs are read from C:\BrainTumorData (scan data never enters the repo).
#   The scores (numbers only) are saved to results/seen_sanity/; the pictures
#   show a brain, so they are saved to C:\BrainTumorData\figures, not the repo.
#
# Run from the project folder:
#   .\.venv\Scripts\python.exe scripts\08_score_one_case.py
# =============================================================================

import json
import os
import sys

import nibabel
import numpy as np

# Make "from metrics import ..." find evaluation/metrics.py.
PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT, "evaluation"))
from metrics import REGION_NAMES, dice, regions_from_labels

CASE_ID = "BraTS2021_00106"
DATA = r"C:\BrainTumorData"
REFERENCE_FILE = os.path.join(DATA, "cases", CASE_ID, f"{CASE_ID}_seg.nii.gz")
PRED_FOLDER = os.path.join(DATA, "kaggle_out", "07_one_case", "predictions")
PRED_LABELS_FILE = os.path.join(PRED_FOLDER, f"{CASE_ID}_pred_labels.nii.gz")
PRED_CHANNELS_FILE = os.path.join(PRED_FOLDER, f"{CASE_ID}_pred_channels_TC_WT_ET.nii.gz")

# ---- 1. Load both outlines and check they sit on the same grid --------------
# Two files can only be compared voxel by voxel if they have the same shape and
# the same position information (affine). Otherwise we would be comparing
# different places in the head.
reference_image = nibabel.load(REFERENCE_FILE)
prediction_image = nibabel.load(PRED_LABELS_FILE)
channels_image = nibabel.load(PRED_CHANNELS_FILE)
same_grid = (reference_image.shape == prediction_image.shape
             and np.allclose(reference_image.affine, prediction_image.affine)
             and np.allclose(reference_image.affine, channels_image.affine))
print("Reference shape", reference_image.shape, "| prediction shape", prediction_image.shape)
print("Same grid and position information:", same_grid)
if not same_grid:
    raise SystemExit("Grids differ: stop and find out why before scoring.")

reference = regions_from_labels(np.asarray(reference_image.dataobj))

# ---- 2. Score two ways ------------------------------------------------------
# (a) from the merged label map (the bundle's own output format: 4/1/2 coding),
# (b) from the three raw output channels (channel 0 TC, 1 WT, 2 ET).
# docs/METHODS_NOTES.md 4.3 explains why they can differ; METRIC_RULES.md will
# say which one is reported. Here we simply show both.
from_label_map = regions_from_labels(np.asarray(prediction_image.dataobj))
raw = np.asarray(channels_image.dataobj) > 0              # shape (240, 240, 155, 3)
from_channels = {"TC": raw[..., 0], "WT": raw[..., 1], "ET": raw[..., 2]}

scores = {"case_id": CASE_ID,
          "note": "SEEN case (from the BraTS 2018 set used to develop the model; training assignment unknown): may be optimistic, NOT the real result",
          "dice_from_label_map": {}, "dice_from_raw_channels": {}, "voxel_counts": {}}
for name in REGION_NAMES:
    scores["dice_from_label_map"][name] = round(dice(from_label_map[name], reference[name]), 4)
    scores["dice_from_raw_channels"][name] = round(dice(from_channels[name], reference[name]), 4)
    scores["voxel_counts"][name] = {"reference": int(reference[name].sum()),
                                    "prediction_label_map": int(from_label_map[name].sum()),
                                    "prediction_raw_channel": int(from_channels[name].sum())}
# How often are the raw channels NOT nested (ET outside TC, TC outside WT)?
scores["raw_channel_nesting_breaks"] = {
    "ET_voxels_outside_TC": int((from_channels["ET"] & ~from_channels["TC"]).sum()),
    "TC_voxels_outside_WT": int((from_channels["TC"] & ~from_channels["WT"]).sum()),
}
print(json.dumps(scores, indent=2))

out_folder = os.path.join(PROJECT, "results", "seen_sanity")
os.makedirs(out_folder, exist_ok=True)
with open(os.path.join(out_folder, f"session08_{CASE_ID}_dice.json"), "w") as handle:
    json.dump(scores, handle, indent=2)

# ---- 3. Pictures: three slices per region, AI vs reference ------------------
# The slices are chosen by rule, not by eye: for each region, the slice with the
# most reference voxels, and the slices 10 above and 10 below it.
import matplotlib
matplotlib.use("Agg")                      # draw to files, no window
import matplotlib.pyplot as plt

t1ce = np.asarray(nibabel.load(os.path.join(DATA, "cases", CASE_ID,
                                            f"{CASE_ID}_t1ce.nii.gz")).dataobj)
figure_folder = os.path.join(DATA, "figures")
os.makedirs(figure_folder, exist_ok=True)
figure, axes = plt.subplots(3, 3, figsize=(10, 10))
for row, name in enumerate(REGION_NAMES):
    middle = int(reference[name].sum(axis=(0, 1)).argmax())
    for column, slice_number in enumerate([middle - 10, middle, middle + 10]):
        axis = axes[row, column]
        # Display layout. In these files grid axis 0 points to the patient's
        # LEFT and axis 1 to the BACK (orientation codes L, P, S). Transposing
        # (".T") puts axis 1 down the screen and axis 0 across it, so the front
        # of the head is at the top and the patient's left is on the screen's
        # right: the radiological layout. (Checked against the header in
        # scripts/09_tumor_side.py; Slicer is the reference, docs/ORIENTATION.md.)
        axis.imshow(t1ce[:, :, slice_number].T, cmap="gray")
        axis.contour(reference[name][:, :, slice_number].T, levels=[0.5], colors="#0072B2")
        axis.contour(from_label_map[name][:, :, slice_number].T, levels=[0.5],
                     colors="#E69F00", linestyles="dashed")
        axis.set_title(f"{name}, slice {slice_number}")
        axis.axis("off")
figure.suptitle(f"{CASE_ID} (seen case). Blue = reference, orange dashed = model.\n"
                "Axial slices, front at top, patient's left on screen right (radiological).")
figure_path = os.path.join(figure_folder, f"session08_{CASE_ID}_overlay.png")
figure.savefig(figure_path, dpi=90)
print("Picture saved to", figure_path)
