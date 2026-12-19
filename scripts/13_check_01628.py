# =============================================================================
# scripts/13_check_01628.py  (Session 13, worst-case check; audit Dec 18, 2026)
#
# What this file is for:
#   BraTS2021_01628 is the worst locked-test case: the AI and reference outlines
#   share no voxel. Before describing it, this script checks that the four
#   scans, the reference outline and the AI prediction all belong to the same
#   case, then measures where each outline sits and how bright the scans are
#   inside each, and draws pictures to look at. No model is run, nothing is
#   tuned, and no medical cause is guessed.
#
# Checks:
#   1. Each of the 5 files copied from the Kaggle archive (kaggle/13_check_01628)
#      has the MD5 that TCIA's own list gives for BraTS2021_01628.
#   2. The reference outline the locked-test run saved equals TCIA's outline in
#      every voxel, with the same grid and affine.
#   3. The four scans, the reference and the AI prediction share one grid and
#      one affine.
#
# Inputs (outside the repo, in C:\BrainTumorData): the copied case files, the
#   locked-test run's outputs and TCIA's .sums list.
# Outputs: numbers only in results/pipeline_checks/session13_check_01628.json;
#   pictures (they show a brain) only in C:\BrainTumorData\figures.
# Run: .\.venv\Scripts\python.exe scripts\13_check_01628.py
# =============================================================================

import hashlib
import json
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

CASE = "BraTS2021_01628"
CASE_FILES = r"C:\BrainTumorData\kaggle_out\13_check_01628\case"
RUN = r"C:\BrainTumorData\kaggle_out\12_locked_test\12_locked_test"
SUMS = r"C:\BrainTumorData\meta\RSNA-ASNR-MICCAI-BraTS-2021.sums"
FIGURES = r"C:\BrainTumorData\figures"
OUTPUT = os.path.join(PROJECT, "results", "pipeline_checks", "session13_check_01628.json")
SCANS = ["t1ce", "t1", "t2", "flair"]
report = {"case_id": CASE}

# ---- 1. MD5 of each copied file against TCIA's list --------------------------------
tcia_md5 = {}
for line in open(SUMS, encoding="utf-8"):
    md5, path = line.rstrip("\r\n").split(" ", 1)
    if "/BraTS2021_TrainingSet/" in path and os.path.basename(path).startswith(CASE + "_"):
        tcia_md5[os.path.basename(path)] = md5
report["md5_matches_tcia"] = {}
for name in sorted(os.listdir(CASE_FILES)):
    local = hashlib.md5(open(os.path.join(CASE_FILES, name), "rb").read()).hexdigest()
    report["md5_matches_tcia"][name] = local == tcia_md5.get(name)

# ---- 2. The run's reference outline against TCIA's outline ------------------------
original = nibabel.load(os.path.join(CASE_FILES, f"{CASE}_seg.nii.gz"))
saved = nibabel.load(os.path.join(RUN, f"{CASE}_reference_seg.nii.gz"))
report["run_reference_equals_tcia_outline"] = bool(
    original.shape == saved.shape and np.allclose(original.affine, saved.affine)
    and np.array_equal(np.asarray(original.dataobj), np.asarray(saved.dataobj)))

# ---- 3. One grid and one affine for all six files ---------------------------------
prediction = nibabel.load(os.path.join(RUN, f"{CASE}_pred_labels.nii.gz"))
scans = {s: nibabel.load(os.path.join(CASE_FILES, f"{CASE}_{s}.nii.gz")) for s in SCANS}
grids = [original, prediction] + list(scans.values())
report["same_grid_and_affine"] = bool(all(
    g.shape == original.shape and np.allclose(g.affine, original.affine) for g in grids))
report["orientation"] = "".join(nibabel.aff2axcodes(original.affine))

# ---- 4. Where each outline sits, and how bright the scans are inside it ------------
expected = regions_from_labels(np.asarray(original.dataobj))
predicted = regions_from_labels(np.asarray(prediction.dataobj))
images = {s: np.asarray(scans[s].dataobj, dtype=float) for s in SCANS}
brain = images["t1"] > 0                                 # voxels inside the skull-stripped brain


def centre_mm(mask):
    """Centre of a mask in mm (x grows toward the patient's right; docs/ORIENTATION.md)."""
    return [round(float(v), 1) for v in nibabel.affines.apply_affine(
        original.affine, ndimage.center_of_mass(mask))]


def brightness_percentile(mask, scan):
    """Median brightness inside the mask, as a percentile of all brain voxels
    of that scan (50 = like a typical brain voxel; near 100 = among the brightest)."""
    inside = np.median(images[scan][mask])
    return round(float((images[scan][brain] < inside).mean() * 100), 1)


report["brain_centre_mm"] = centre_mm(brain)
report["outlines"] = {}
for who, regions in [("reference", expected), ("ai", predicted)]:
    for name in REGION_NAMES:
        mask = regions[name]
        if not mask.any():
            continue
        pieces, count = ndimage.label(mask, np.ones((3, 3, 3)))
        report["outlines"][f"{who}_{name}"] = {
            "voxels": int(mask.sum()), "pieces": int(count),
            "largest_piece_voxels": int(np.bincount(pieces.ravel())[1:].max()),
            "centre_mm": centre_mm(mask),
            "median_brightness_percentile": {s: brightness_percentile(mask, s) for s in SCANS}}
report["closest_distance_between_wt_outlines_mm"] = round(float(
    ndimage.distance_transform_edt(~expected["WT"])[predicted["WT"]].min()), 1)

with open(OUTPUT, "w") as handle:
    json.dump(report, handle, indent=2)
print(json.dumps(report, indent=2))

# ---- 5. Pictures (outside the repo) ------------------------------------------------
# Axial slices through the centre of each WT outline, T1c and FLAIR, with the
# reference WT (blue) and AI WT (orange). ".T" and origin "upper" put the front
# of the head at the top and the patient's right on the screen's left.
for who, mask in [("reference", expected["WT"]), ("ai", predicted["WT"])]:
    k = int(round(ndimage.center_of_mass(mask)[2]))
    figure, axes = plt.subplots(1, 2, figsize=(10, 5))
    for axis, scan in zip(axes, ["t1ce", "flair"]):
        axis.imshow(images[scan][:, :, k].T, cmap="gray", origin="upper")
        for region_mask, colour in [(expected["WT"], "#338ced"), (predicted["WT"], "#e76624")]:
            if region_mask[:, :, k].any():
                axis.contour(region_mask[:, :, k].T, levels=[0.5], colors=colour, linewidths=1.2)
        axis.set_title(f"{scan}, axial slice {k} (centre of {who} WT)\n"
                       "blue = reference WT, orange = AI WT; screen left = patient right", fontsize=8)
        axis.axis("off")
    figure.tight_layout()
    figure.savefig(os.path.join(FIGURES, f"session13_{CASE}_{who}_centre.png"), dpi=110)
    plt.close(figure)
