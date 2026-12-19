# =============================================================================
# slicer_scripts/check_demo_case.py  (Session 14)
#
# What this file is for:
#   Runs INSIDE 3D Slicer. It loads one shortlisted demo case so Debraj can
#   check the files by eye (docs/METHODS_NOTES.md 7, Step 5):
#     - all four scans (T1c shown first; T1, T2 and FLAIR can be picked in the
#       slice views' background menu),
#     - the expert-approved reference outline (filled, semi-transparent),
#     - the AI prediction from the locked-test run (outline only),
#   with Slicer's human-figure orientation marker on, every view fitted to
#   the whole brain and showing the slices through the tumor's middle.
#
# How it fits the project:
#   A case may be dropped only for a problem with the files themselves
#   (damaged scan, scans not lined up, an outline that belongs to a different
#   scan), never for how good or bad the AI outline looks. scripts/
#   14_check_fetched_cases.py checks the same things in code first.
#
# How it is run (one case at a time; close Slicer before the next):
#   & "$env:LOCALAPPDATA\slicer.org\3D Slicer 5.12.4\Slicer.exe" --python-script slicer_scripts\check_demo_case.py BraTS2021_00526
#   Add a second argument to load a different case folder, for example the
#   TCIA download:  ... check_demo_case.py BraTS2021_00526 C:\BrainTumorData\tcia_cases
# =============================================================================

import os
import sys

import numpy as np
import slicer
import vtk

CASE_ID = sys.argv[1]
CASES_ROOT = sys.argv[2] if len(sys.argv) > 2 else r"C:\BrainTumorData\cases"
CASE_FOLDER = os.path.join(CASES_ROOT, CASE_ID)
PREDICTION = os.path.join(r"C:\BrainTumorData\kaggle_out\12_locked_test\12_locked_test",
                          f"{CASE_ID}_pred_labels.nii.gz")

# ---- 1. Load the four scans (named so they are easy to pick in the menus) ----
scans = {}
for ending, label in (("t1ce", "T1c"), ("t1", "T1"), ("t2", "T2"), ("flair", "FLAIR")):
    volume = slicer.util.loadVolume(os.path.join(CASE_FOLDER, f"{CASE_ID}_{ending}.nii.gz"))
    volume.SetName(f"{CASE_ID} {label}")
    scans[label] = volume

# ---- 2. Load both outlines ---------------------------------------------------
reference = slicer.util.loadSegmentation(os.path.join(CASE_FOLDER, f"{CASE_ID}_seg.nii.gz"))
reference.SetName("Reference (expert-approved)")
prediction = slicer.util.loadSegmentation(PREDICTION)
prediction.SetName("AI prediction")
display = prediction.GetDisplayNode()
display.SetVisibility2DFill(False)          # outline only, so the reference stays visible
display.SetSliceIntersectionThickness(2)

# ---- 3. Four-panel layout, T1c as background, orientation markers -----------
layout_manager = slicer.app.layoutManager()
layout_manager.setLayout(slicer.vtkMRMLLayoutNode.SlicerLayoutFourUpView)
slicer.util.setSliceViewerLayers(background=scans["T1c"], fit=True)
for view_name in ("Red", "Yellow", "Green"):
    view_node = layout_manager.sliceWidget(view_name).mrmlSliceNode()
    view_node.SetOrientationMarkerType(slicer.vtkMRMLAbstractViewNode.OrientationMarkerTypeHuman)
    view_node.SetOrientationMarkerSize(slicer.vtkMRMLAbstractViewNode.OrientationMarkerSizeMedium)

# ---- 4. Show the whole brain, on the slices through the tumor's middle -----
# First fit every view so the whole scan is in the window. Then move each view
# to the slice through the middle of the reference whole tumor WITHOUT panning
# ("centered" = False only changes which slice is shown), so the whole brain
# stays in view. (Changed Dec 19, 2026, at Debraj's request: centring on the
# tumor pushed the bottom of the brain out of the coronal and sagittal views.)
slicer.util.resetSliceViews()
seg_volume = slicer.util.loadLabelVolume(os.path.join(CASE_FOLDER, f"{CASE_ID}_seg.nii.gz"),
                                         properties={"show": False})
k, j, i = np.nonzero(slicer.util.arrayFromVolume(seg_volume) > 0)   # Slicer arrays are k, j, i
ijk_to_ras = vtk.vtkMatrix4x4()
seg_volume.GetIJKToRASMatrix(ijk_to_ras)
centre_ras = ijk_to_ras.MultiplyPoint([float(i.mean()), float(j.mean()), float(k.mean()), 1.0])[:3]
slicer.modules.markups.logic().JumpSlicesToLocation(*centre_ras, False)
slicer.mrmlScene.RemoveNode(seg_volume)
print(f"{CASE_ID}: reference tumor centre (R, A, S) mm = {np.round(centre_ras, 1).tolist()}")
