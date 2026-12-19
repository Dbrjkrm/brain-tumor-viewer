# =============================================================================
# scripts/14_compare_tcia_kaggle.py  (Session 14)
#
# What this file is for:
#   Compare the 8 demo cases downloaded straight from TCIA (by Debraj, with IBM
#   Aspera) with TCIA's own checksum list and with the Kaggle copy the model ran
#   on. For each of the 5 files of each case (40 files) it checks:
#     1. MD5 equals the line for that file in RSNA-ASNR-MICCAI-BraTS-2021.sums,
#        and the file sits in the expected collection folder in that list;
#     2. MD5 equals the MD5 of the Kaggle copy of the same file;
#     3. grid: same shape and voxel size;
#     4. orientation: same affine (position information) and orientation codes;
#     5. every voxel has the same value.
#   If anything differs, the script says STOP and ends with an error, so work
#   stops for a discussion (docs/DATA_ACCESS.md section 1).
#
# How it fits the project:
#   Only TCIA's own files are ever displayed, but the AI outline was made from
#   the Kaggle copy. Showing the two are identical in every voxel shows the AI
#   outline sits exactly on the displayed scan.
#
# Inputs (outside the repo): C:\BrainTumorData\tcia_cases\<case>\ (TCIA),
#   C:\BrainTumorData\cases\<case>\ (Kaggle), TCIA's .sums list.
# Output (names and numbers only): results/demo_selection/tcia_vs_kaggle.json
# Run: .\.venv\Scripts\python.exe scripts\14_compare_tcia_kaggle.py
# =============================================================================

import hashlib
import json
import os
import sys

import nibabel as nib
import numpy as np
import pandas as pd

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# An optional first argument points at another folder of TCIA cases; it is used
# only to test the check itself on a copy with a planted difference.
TCIA_CASES = sys.argv[1] if len(sys.argv) > 1 else r"C:\BrainTumorData\tcia_cases"
KAGGLE_CASES = r"C:\BrainTumorData\cases"
SUMS = r"C:\BrainTumorData\meta\RSNA-ASNR-MICCAI-BraTS-2021.sums"
DEMO = os.path.join(PROJECT, "results", "demo_cases.csv")
OUTPUT = os.path.join(PROJECT, "results", "demo_selection", "tcia_vs_kaggle.json")
ENDINGS = ["t1ce", "t1", "t2", "flair", "seg"]

demo = pd.read_csv(DEMO)
final = demo[demo["status"] == "final"]

# TCIA's list: MD5 and full package path of every NIfTI training-set file.
tcia_list = {}
with open(SUMS, encoding="utf-8") as handle:
    for line in handle:
        md5, path = line.rstrip("\r\n").split(" ", 1)
        if "/BraTS2021_TrainingSet/" in path and path.endswith(".nii.gz"):
            tcia_list[os.path.basename(path)] = {"md5": md5, "path": path}


def md5_of(path):
    with open(path, "rb") as handle:
        return hashlib.md5(handle.read()).hexdigest(), os.path.getsize(path)


report = {"what_this_is": "Session 14: the 8 demo cases from TCIA compared with TCIA's .sums list "
                          "and with the Kaggle copy (MD5, grid, orientation, every voxel).",
          "cases": {}}
differences = []
for _, case in final.iterrows():
    case_id = case["case_id"]
    files = {}
    # Any extra or missing file in the downloaded folder is a difference too.
    expected = {f"{case_id}_{e}.nii.gz" for e in ENDINGS}
    present = set(os.listdir(os.path.join(TCIA_CASES, case_id)))
    if present != expected:
        differences.append(f"{case_id}: folder holds {sorted(present ^ expected)} unexpectedly")
    for ending in ENDINGS:
        name = f"{case_id}_{ending}.nii.gz"
        tcia_path = os.path.join(TCIA_CASES, case_id, name)
        kaggle_path = os.path.join(KAGGLE_CASES, case_id, name)
        tcia_md5, size = md5_of(tcia_path)
        kaggle_md5, _ = md5_of(kaggle_path)
        listed = tcia_list[name]

        tcia_image, kaggle_image = nib.load(tcia_path), nib.load(kaggle_path)
        tcia_data = np.asanyarray(tcia_image.dataobj)
        kaggle_data = np.asanyarray(kaggle_image.dataobj)
        same_shape = tcia_data.shape == kaggle_data.shape
        result = {
            "bytes": size,
            "md5": tcia_md5,
            "md5_matches_tcia_list": tcia_md5 == listed["md5"],
            "in_expected_tcia_folder": os.path.dirname(listed["path"]) == case["tcia_folder"],
            "md5_matches_kaggle_copy": tcia_md5 == kaggle_md5,
            "shape": list(tcia_data.shape),
            "same_shape": same_shape,
            "same_voxel_size": tcia_image.header.get_zooms() == kaggle_image.header.get_zooms(),
            "same_affine": bool(np.array_equal(tcia_image.affine, kaggle_image.affine)),
            "orientation": "".join(nib.aff2axcodes(tcia_image.affine)),
            "same_orientation": nib.aff2axcodes(tcia_image.affine) == nib.aff2axcodes(kaggle_image.affine),
            "voxels_compared": int(tcia_data.size),
            "voxels_differing": int(np.count_nonzero(tcia_data != kaggle_data)) if same_shape else None,
        }
        files[name] = result
        for check in ("md5_matches_tcia_list", "in_expected_tcia_folder", "md5_matches_kaggle_copy",
                      "same_shape", "same_voxel_size", "same_affine", "same_orientation"):
            if not result[check]:
                differences.append(f"{name}: {check} is False")
        if result["voxels_differing"]:
            differences.append(f"{name}: {result['voxels_differing']} voxels differ")
    report["cases"][case_id] = {"tcia_folder": case["tcia_folder"], "files": files}
    print(case_id, "identical" if not any(d.startswith(case_id) for d in differences) else "DIFFERS")

report["files_compared"] = sum(len(c["files"]) for c in report["cases"].values())
report["voxels_compared"] = sum(f["voxels_compared"] for c in report["cases"].values()
                                for f in c["files"].values())
report["differences"] = differences
report["all_identical"] = not differences
with open(OUTPUT, "w") as handle:
    json.dump(report, handle, indent=2)

print(f"{report['files_compared']} files and {report['voxels_compared']:,} voxels compared.")
if differences:
    print("STOP: differences found. Do not continue; discuss first.")
    for line in differences:
        print("  ", line)
    sys.exit(1)
print("All 40 TCIA files match TCIA's list and are identical to the Kaggle copies in every check.")
