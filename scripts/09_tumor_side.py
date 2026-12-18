# =============================================================================
# scripts/09_tumor_side.py  (Session 9)
#
# What this file is for:
#   Work out, from the file header alone (no viewer involved), which side of the
#   patient's brain a case's tumor is on. A viewer can draw an image mirrored;
#   the header cannot be "mirrored by the screen", so it is the independent
#   check that 3D Slicer (Session 9) and the website (Session 18) must agree with.
#
# How it works, in plain words:
#   - Every NIfTI file has an "affine": a small table that converts a voxel's
#     position in the grid (i, j, k) into a position in the patient, in
#     millimetres, in "RAS" coordinates: +x towards the patient's Right,
#     +y towards the front (Anterior), +z towards the top (Superior).
#   - We take the centre of all brain voxels (non-zero in the T1c scan) and the
#     centre of the whole-tumor region of the expert-approved reference outline,
#     convert both to patient millimetres, and compare their x values.
#     Tumor x greater than brain-centre x  -> tumor is on the patient's RIGHT.
#     Tumor x smaller than brain-centre x  -> tumor is on the patient's LEFT.
#
# Run: .\.venv\Scripts\python.exe scripts\09_tumor_side.py BraTS2021_00106
# Reads from C:\BrainTumorData\cases; prints numbers only.
# =============================================================================

import os
import sys

import nibabel
import numpy as np

CASE_ID = sys.argv[1] if len(sys.argv) > 1 else "BraTS2021_00106"
FOLDER = os.path.join(r"C:\BrainTumorData\cases", CASE_ID)

t1ce = nibabel.load(os.path.join(FOLDER, f"{CASE_ID}_t1ce.nii.gz"))
seg = nibabel.load(os.path.join(FOLDER, f"{CASE_ID}_seg.nii.gz"))
if not np.allclose(t1ce.affine, seg.affine):
    raise SystemExit("Scan and reference have different position information. Stop.")

print("Orientation codes (where each grid axis points):", nibabel.aff2axcodes(t1ce.affine))
print("Affine (grid position -> patient millimetres, RAS):")
print(np.round(t1ce.affine, 3))


def centre_in_patient_mm(mask, affine):
    """Average grid position of the True voxels, converted to patient RAS mm."""
    i, j, k = np.nonzero(mask)
    centre_grid = np.array([i.mean(), j.mean(), k.mean(), 1.0])
    return (affine @ centre_grid)[:3]


brain = np.asarray(t1ce.dataobj) != 0
whole_tumor = np.isin(np.asarray(seg.dataobj), [1, 2, 4])
brain_centre = centre_in_patient_mm(brain, t1ce.affine)
tumor_centre = centre_in_patient_mm(whole_tumor, t1ce.affine)
print("Brain centre (R, A, S) mm:", np.round(brain_centre, 1))
print("Tumor centre (R, A, S) mm:", np.round(tumor_centre, 1))

# What share of the tumor's voxels lie on each side of the brain's centre line?
i, j, k = np.nonzero(whole_tumor)
x_mm = (t1ce.affine @ np.vstack([i, j, k, np.ones_like(i)]))[0]
share_right = float((x_mm > brain_centre[0]).mean())
side = "RIGHT" if tumor_centre[0] > brain_centre[0] else "LEFT"
print(f"Tumor voxels on the patient's right of the centre line: {share_right:.1%}")
print(f"Result: the tumor of {CASE_ID} is on the patient's {side} side "
      f"(centre {abs(tumor_centre[0] - brain_centre[0]):.1f} mm from the midline).")
