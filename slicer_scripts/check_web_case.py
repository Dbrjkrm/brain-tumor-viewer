# =============================================================================
# slicer_scripts/check_web_case.py  (Session 15, Half B)
#
# What this file is for:
#   Runs INSIDE 3D Slicer. It checks that the web copy of a demo case (made by
#   scripts/prepare_web_case.py) sits exactly where TCIA's original sits, using
#   Slicer's own file reader, a second program independent of the Python
#   (nibabel) checks:
#     - the voxel-to-patient matrix (IJK to RAS) of every web file equals the
#       original T1c's, number for number;
#     - the web reference outline equals TCIA's outline in every voxel, and the
#       tumor centre (in mm) is the same in both.
#   It writes the answers to results/web_cases/<case>_slicer_check.json.
#
#   Then, unless asked to exit, it sets up the check by eye: the ORIGINAL T1c
#   as the background, the 8-bit WEB T1c on top at half strength (drag the
#   slider in a view's pinned bar to fade between them: nothing should jump),
#   and the web reference outline filled, all views on the tumor's middle.
#
# How it is run:
#   Check by eye (Slicer stays open):
#     & "$env:LOCALAPPDATA\slicer.org\3D Slicer 5.12.4\Slicer.exe" --python-script slicer_scripts\check_web_case.py BraTS2021_00477
#   Check only, no window (used by the AI assistant):
#     ... --no-main-window --python-script slicer_scripts\check_web_case.py BraTS2021_00477 --exit
# =============================================================================

import json
import os
import sys

import numpy as np
import slicer
import vtk

CASE_ID = sys.argv[1]
EXIT_AFTER_CHECK = "--exit" in sys.argv
ORIGINAL = os.path.join(r"C:\BrainTumorData\tcia_cases", CASE_ID)
WEB = os.path.join(r"C:\BrainTumorData\web_dev", CASE_ID)
PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT = os.path.join(PROJECT, "results", "web_cases", f"{CASE_ID}_slicer_check.json")


def matrix_of(volume):
    """The voxel-to-patient (IJK to RAS, mm) matrix Slicer read from the file."""
    matrix = vtk.vtkMatrix4x4()
    volume.GetIJKToRASMatrix(matrix)
    return [[matrix.GetElement(r, c) for c in range(4)] for r in range(4)]


def tumor_centre(label_volume):
    k, j, i = np.nonzero(slicer.util.arrayFromVolume(label_volume) > 0)
    matrix = vtk.vtkMatrix4x4()
    label_volume.GetIJKToRASMatrix(matrix)
    return list(matrix.MultiplyPoint([float(i.mean()), float(j.mean()), float(k.mean()), 1.0])[:3])


# ---- 1. Load the original T1c and outline, and the web files --------------------
original_t1c = slicer.util.loadVolume(os.path.join(ORIGINAL, f"{CASE_ID}_t1ce.nii.gz"))
original_t1c.SetName("ORIGINAL T1c (TCIA)")
original_seg = slicer.util.loadLabelVolume(os.path.join(ORIGINAL, f"{CASE_ID}_seg.nii.gz"),
                                           properties={"show": False})
web = {}
for name in ("t1c", "t1", "t2", "flair"):
    web[name] = slicer.util.loadVolume(os.path.join(WEB, f"{name}.nii.gz"), properties={"show": False})
    web[name].SetName(f"WEB {name} (8-bit)")
for name in ("reference_labels", "ai_labels"):
    web[name] = slicer.util.loadLabelVolume(os.path.join(WEB, f"{name}.nii.gz"), properties={"show": False})

# ---- 2. Compare, in Slicer's own reading of the files -----------------------------
reference_matrix = matrix_of(original_t1c)
checks = {f"{name}_matrix_equals_original_t1c": matrix_of(volume) == reference_matrix
          for name, volume in web.items()}
original_labels = slicer.util.arrayFromVolume(original_seg)
web_labels = slicer.util.arrayFromVolume(web["reference_labels"])
checks["reference_every_voxel_equal"] = bool(np.array_equal(original_labels, web_labels))
centre_original = tumor_centre(original_seg)
centre_web = tumor_centre(web["reference_labels"])
checks["tumor_centre_same_mm"] = bool(np.allclose(centre_original, centre_web, atol=1e-6))
report = {"case_id": CASE_ID, "slicer_version": slicer.app.applicationVersion,
          "ijk_to_ras_original_t1c": reference_matrix,
          "tumor_centre_ras_mm_original": centre_original, "tumor_centre_ras_mm_web": centre_web,
          "checks": checks, "all_pass": all(checks.values())}
with open(REPORT, "w") as handle:
    json.dump(report, handle, indent=2)
print(json.dumps(report, indent=2))

if EXIT_AFTER_CHECK:
    slicer.util.exit(0 if report["all_pass"] else 1)
else:
    # ---- 3. Set up the check by eye -------------------------------------------------
    outline = slicer.util.loadSegmentation(os.path.join(WEB, "reference_labels.nii.gz"))
    outline.SetName("WEB reference outline")
    layout_manager = slicer.app.layoutManager()
    layout_manager.setLayout(slicer.vtkMRMLLayoutNode.SlicerLayoutFourUpView)
    slicer.util.setSliceViewerLayers(background=original_t1c, foreground=web["t1c"],
                                     foregroundOpacity=0.5, fit=True)
    for view_name in ("Red", "Yellow", "Green"):
        node = layout_manager.sliceWidget(view_name).mrmlSliceNode()
        node.SetOrientationMarkerType(slicer.vtkMRMLAbstractViewNode.OrientationMarkerTypeHuman)
    slicer.util.resetSliceViews()
    slicer.modules.markups.logic().JumpSlicesToLocation(*centre_web, False)
