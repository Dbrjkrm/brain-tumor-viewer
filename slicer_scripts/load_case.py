# =============================================================================
# slicer_scripts/load_case.py  (Session 9)
#
# What this file is for:
#   Runs INSIDE 3D Slicer (Slicer has its own Python). It loads one case so it
#   can be checked by eye:
#     - the T1c scan (T1 after contrast dye) as the grey background,
#     - the expert-approved reference outline (filled, semi-transparent),
#     - the model's prediction (outline only),
#   turns on Slicer's "human figure" orientation marker in the slice views,
#   centres all views on the tumor, saves screenshots to
#   C:\BrainTumorData\figures, and writes a small text log of how Slicer maps
#   the screen to the patient.
#
# How it fits the project:
#   3D Slicer is the reference viewer for left and right (docs/ORIENTATION.md).
#   The website must show the same thing Slicer shows (Session 18).
#
# How it is run (from the project folder; Slicer stays open afterwards):
#   & "$env:LOCALAPPDATA\slicer.org\3D Slicer 5.12.4\Slicer.exe" --python-script slicer_scripts\load_case.py BraTS2021_00106
# =============================================================================

import os
import sys

import numpy as np
import slicer
import vtk
import ScreenCapture

CASE_ID = sys.argv[1] if len(sys.argv) > 1 else "BraTS2021_00106"
DATA = r"C:\BrainTumorData"
CASE_FOLDER = os.path.join(DATA, "cases", CASE_ID)
PREDICTION = os.path.join(DATA, "kaggle_out", "07_one_case", "predictions",
                          f"{CASE_ID}_pred_labels.nii.gz")
FIGURES = os.path.join(DATA, "figures")
os.makedirs(FIGURES, exist_ok=True)
log_lines = []

# ---- 1. Load the scan and both outlines -------------------------------------
scan = slicer.util.loadVolume(os.path.join(CASE_FOLDER, f"{CASE_ID}_t1ce.nii.gz"))
reference = slicer.util.loadSegmentation(os.path.join(CASE_FOLDER, f"{CASE_ID}_seg.nii.gz"))
reference.SetName("Reference (expert-approved)")
if os.path.exists(PREDICTION):
    prediction = slicer.util.loadSegmentation(PREDICTION)
    prediction.SetName("Model prediction")
    # Show the prediction as outlines only, so the reference underneath stays visible.
    display = prediction.GetDisplayNode()
    display.SetVisibility2DFill(False)
    display.SetSliceIntersectionThickness(2)

# ---- 2. Four-panel layout, scan as background, orientation markers ----------
layout_manager = slicer.app.layoutManager()
layout_manager.setLayout(slicer.vtkMRMLLayoutNode.SlicerLayoutFourUpView)
slicer.util.setSliceViewerLayers(background=scan, fit=True)
for view_name in ("Red", "Yellow", "Green"):
    view_node = layout_manager.sliceWidget(view_name).mrmlSliceNode()
    view_node.SetOrientationMarkerType(slicer.vtkMRMLAbstractViewNode.OrientationMarkerTypeHuman)
    view_node.SetOrientationMarkerSize(slicer.vtkMRMLAbstractViewNode.OrientationMarkerSizeMedium)

# ---- 3. Centre every view on the middle of the reference whole tumor --------
# Slicer works in patient millimetres (RAS: +x Right, +y Anterior, +z Superior).
# Load the reference once more as a plain number grid, just to find its centre.
seg_volume = slicer.util.loadLabelVolume(os.path.join(CASE_FOLDER, f"{CASE_ID}_seg.nii.gz"),
                                         properties={"show": False})
seg_array = slicer.util.arrayFromVolume(seg_volume)   # Slicer arrays are ordered k, j, i
k, j, i = np.nonzero(seg_array > 0)
ijk_to_ras = vtk.vtkMatrix4x4()                       # grid position -> patient mm
seg_volume.GetIJKToRASMatrix(ijk_to_ras)
centre_ijk = [float(i.mean()), float(j.mean()), float(k.mean()), 1.0]
centre_ras = ijk_to_ras.MultiplyPoint(centre_ijk)[:3]
slicer.modules.markups.logic().JumpSlicesToLocation(*centre_ras, True)
log_lines.append(f"Tumor centre in Slicer (R, A, S) mm: {np.round(centre_ras, 1).tolist()}")
slicer.mrmlScene.RemoveNode(seg_volume)   # only needed for the centre; hide it again

# ---- 4. How does the axial (Red) view map screen to patient? -----------------
# SliceToRAS: its first column says which patient direction "screen right" is.
# (-1, 0, 0) means moving right on the screen moves towards the patient's LEFT,
# i.e. radiological convention.
red_node = layout_manager.sliceWidget("Red").mrmlSliceNode()
matrix = red_node.GetSliceToRAS()
screen_right = [round(matrix.GetElement(row, 0), 3) for row in range(3)]
screen_up = [round(matrix.GetElement(row, 1), 3) for row in range(3)]
log_lines.append(f"Axial view: screen-right direction in RAS = {screen_right}")
log_lines.append(f"Axial view: screen-up direction in RAS = {screen_up}")
log_lines.append("Reading: screen-right = " + ("patient LEFT (radiological)" if screen_right[0] < 0
                                               else "patient RIGHT (neurological)"))
log_lines.append(f"Slicer version: {slicer.app.applicationVersion}")

# ---- 5. Screenshots (they show a brain, so they stay in C:\BrainTumorData) ---
slicer.app.processEvents()
capture = ScreenCapture.ScreenCaptureLogic()
for view_name in ("Red", "Yellow", "Green"):
    view = layout_manager.sliceWidget(view_name).sliceView()
    path = os.path.join(FIGURES, f"session09_{CASE_ID}_slicer_{view_name}.png")
    capture.captureImageFromView(view, path)
    log_lines.append(f"Saved {path}")

with open(os.path.join(FIGURES, f"session09_{CASE_ID}_slicer_log.txt"), "w") as handle:
    handle.write("\n".join(log_lines) + "\n")
print("\n".join(log_lines))
