# =============================================================================
# scripts/14_check_fetched_cases.py  (Session 14)
#
# What this file is for:
#   Check, before anything is looked at in 3D Slicer, that the files of the 12
#   shortlisted cases fetched from the Kaggle copy are complete and belong
#   together. For each case it checks:
#     1. all 5 files are there and arrived unchanged (SHA-256 recorded on Kaggle);
#     2. each file has the MD5 that TCIA's own list (.sums) gives for it;
#     3. the 4 scans, the reference outline and the AI prediction share one
#        grid (shape), one affine (position information) and orientation L, P, S;
#     4. no scan is empty or holds impossible values (not-a-number, infinity);
#     5. the reference outline holds only labels 0, 1, 2, 4, and equals, voxel
#        for voxel, the copy the locked-test run saved next to its prediction
#        (so the prediction shown with this scan is really this case's).
#   It also reads each case's TCIA folder (its source collection) from the .sums list.
#
# How it fits the project:
#   Step 5 of the demo rule (docs/METHODS_NOTES.md 7) allows a case to be dropped
#   only for a problem with the files themselves. These are those checks, done by
#   code; the Slicer look by eye comes next.
#
# Inputs (outside the repo): C:\BrainTumorData\cases\<case>\, the fetch run's
#   fetch_fingerprints.json, TCIA's .sums list, the locked-test predictions.
# Output (in the repo; names and numbers only): results/demo_selection/kaggle_files_check.json
# Run: .\.venv\Scripts\python.exe scripts\14_check_fetched_cases.py
# =============================================================================

import hashlib
import json
import os

import nibabel as nib
import numpy as np
import pandas as pd

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = r"C:\BrainTumorData"
CASES = os.path.join(DATA, "cases")
FETCH_RECORD = os.path.join(DATA, "kaggle_out", "14_fetch_shortlist", "fetch_fingerprints.json")
SUMS = os.path.join(DATA, "meta", "RSNA-ASNR-MICCAI-BraTS-2021.sums")
LOCKED_RUN = os.path.join(DATA, "kaggle_out", "12_locked_test", "12_locked_test")
SHORTLIST = os.path.join(PROJECT, "results", "demo_selection", "shortlist_12.csv")
OUTPUT = os.path.join(PROJECT, "results", "demo_selection", "kaggle_files_check.json")
SCANS = ["t1ce", "t1", "t2", "flair"]
ENDINGS = SCANS + ["seg"]

shortlist = pd.read_csv(SHORTLIST)
with open(FETCH_RECORD) as handle:
    fetched = json.load(handle)

# ---- TCIA's list: MD5 and folder of every NIfTI training-set file ------------
tcia = {}
with open(SUMS, encoding="utf-8") as handle:
    for line in handle:
        md5, path = line.rstrip("\r\n").split(" ", 1)
        if "/BraTS2021_TrainingSet/" in path and path.endswith(".nii.gz"):
            tcia[os.path.basename(path)] = {"md5": md5, "path": path}


def file_hashes(path):
    with open(path, "rb") as handle:
        content = handle.read()
    return hashlib.md5(content).hexdigest(), hashlib.sha256(content).hexdigest(), len(content)


report = {"what_this_is": "Session 14: Kaggle-copy files of the 12 shortlisted cases, checked before Slicer.",
          "cases": {}}
all_ok = True
for case_id in shortlist["case_id"]:
    problems, files = [], {}
    folder = os.path.join(CASES, case_id)

    # 1 and 2: present, unchanged since Kaggle, and the same as TCIA's list.
    for ending in ENDINGS:
        name = f"{case_id}_{ending}.nii.gz"
        path = os.path.join(folder, name)
        if not os.path.exists(path):
            problems.append(f"{name} missing")
            continue
        md5, sha256, size = file_hashes(path)
        if sha256 != fetched[name]["sha256"]:
            problems.append(f"{name} changed during download")
        if name not in tcia:
            problems.append(f"{name} not in TCIA's list")
        elif md5 != tcia[name]["md5"]:
            problems.append(f"{name} MD5 differs from TCIA's list")
        files[name] = {"bytes": size, "md5": md5,
                       "md5_matches_tcia_list": name in tcia and md5 == tcia[name]["md5"]}

    # 3 and 4: one grid, one affine, orientation L, P, S, scans not empty.
    images = {ending: nib.load(os.path.join(folder, f"{case_id}_{ending}.nii.gz")) for ending in ENDINGS}
    images["prediction"] = nib.load(os.path.join(LOCKED_RUN, f"{case_id}_pred_labels.nii.gz"))
    first = images["t1ce"]
    for label, image in images.items():
        if image.shape != first.shape:
            problems.append(f"{label} shape {image.shape} differs from T1c {first.shape}")
        if not np.allclose(image.affine, first.affine, atol=1e-4):
            problems.append(f"{label} affine differs from T1c")
        if "".join(nib.aff2axcodes(image.affine)) != "LPS":
            problems.append(f"{label} orientation {nib.aff2axcodes(image.affine)}")
    scan_stats = {}
    for ending in SCANS:
        values = np.asanyarray(images[ending].dataobj)
        if not np.isfinite(values).all():
            problems.append(f"{ending} holds not-a-number or infinite values")
        brain = int(np.count_nonzero(values))
        if brain == 0:
            problems.append(f"{ending} is empty")
        scan_stats[ending] = {"non_zero_voxels": brain, "max": float(values.max())}

    # 5: reference labels, and the same outline the locked-test run scored.
    reference = np.asanyarray(images["seg"].dataobj)
    labels = sorted(int(v) for v in np.unique(reference))
    if not set(labels) <= {0, 1, 2, 4}:
        problems.append(f"reference labels {labels}")
    saved = np.asanyarray(nib.load(os.path.join(LOCKED_RUN, f"{case_id}_reference_seg.nii.gz")).dataobj)
    differing = int(np.count_nonzero(reference.astype(np.int32) != saved.astype(np.int32)))
    if differing:
        problems.append(f"reference differs from the locked-test run's copy in {differing} voxels")

    tcia_path = tcia.get(f"{case_id}_seg.nii.gz", {}).get("path", "")
    report["cases"][case_id] = {
        "tcia_folder": os.path.dirname(tcia_path),
        "source_collection_from_tcia_folder": tcia_path.split("/")[2] if tcia_path else None,
        "shape": list(first.shape), "orientation": "".join(nib.aff2axcodes(first.affine)),
        "voxel_size_mm": [float(v) for v in first.header.get_zooms()],
        "reference_labels": labels,
        "reference_voxels_differing_from_locked_run_copy": differing,
        "scans": scan_stats, "files": files,
        "problems": problems, "ok": not problems}
    all_ok = all_ok and not problems
    print(case_id, "OK" if not problems else problems, report["cases"][case_id]["source_collection_from_tcia_folder"])

report["all_ok"] = all_ok
with open(OUTPUT, "w") as handle:
    json.dump(report, handle, indent=2)
print("All 12 cases pass every check." if all_ok else "SOME CHECKS FAILED: stop and look.")
