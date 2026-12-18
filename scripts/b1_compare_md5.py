# =============================================================================
# scripts/b1_compare_md5.py  (Buffer B1, secondary check; open item U5)
#
# What this file is for:
#   Compare the MD5 checksums of the Kaggle copy (computed on Kaggle by
#   kaggle/b1_md5/b1_md5.py) with TCIA's own list,
#   RSNA-ASNR-MICCAI-BraTS-2021.sums, matching files by name. It reports how
#   many files match, differ, or are found on only one side.
#
# How it fits the project:
#   A secondary check (docs/DATA_ACCESS.md, U5). A difference is recorded and
#   reported but blocks nothing: TCIA warned that Aspera checksums "have
#   occasionally been unreliable", and only TCIA's own files are ever displayed.
#
# Inputs (outside the repo): C:\BrainTumorData\meta\RSNA-ASNR-MICCAI-BraTS-2021.sums
#   and C:\BrainTumorData\kaggle_out\b1_md5\kaggle_md5.csv.
# Output (in the repo; names and numbers only): results/pipeline_checks/b1_md5_comparison.json
# Run: .\.venv\Scripts\python.exe scripts\b1_compare_md5.py
# =============================================================================

import csv
import json
import os
from collections import defaultdict

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUMS = r"C:\BrainTumorData\meta\RSNA-ASNR-MICCAI-BraTS-2021.sums"
KAGGLE = r"C:\BrainTumorData\kaggle_out\b1_md5\kaggle_md5.csv"
OUTPUT = os.path.join(PROJECT, "results", "pipeline_checks", "b1_md5_comparison.json")

# ---- 1. TCIA's list: keep only the NIfTI files of the training set -------------
# Each line is "<md5> <path>". The list also covers the DICOM version and the
# validation set, which the Kaggle copy does not contain.
tcia = {}
with open(SUMS, encoding="utf-8") as handle:
    for line in handle:
        md5, path = line.rstrip("\r\n").split(" ", 1)
        if "/BraTS2021_TrainingSet/" in path and path.endswith(".nii.gz"):
            name = os.path.basename(path)
            if name in tcia:
                raise SystemExit(f"{name} is listed twice in TCIA's list. Stop and look.")
            tcia[name] = {"md5": md5, "tcia_folder": path.split("/")[2]}

# ---- 2. The Kaggle copy: a file name can appear more than once -----------------
# (cases 00495 and 00621 are also in their own separate archives; Session 3).
kaggle = defaultdict(list)
with open(KAGGLE) as handle:
    for row in csv.DictReader(handle):
        if row["file_name"].endswith(".nii.gz"):
            kaggle[row["file_name"]].append(row)

# ---- 3. Compare by file name -----------------------------------------------------
matching, differing = [], []
for name in sorted(set(tcia) & set(kaggle)):
    copies = kaggle[name]
    if all(copy["md5"] == tcia[name]["md5"] for copy in copies):
        matching.append(name)
    else:
        differing.append({"file_name": name, "tcia_folder": tcia[name]["tcia_folder"],
                          "tcia_md5": tcia[name]["md5"],
                          "kaggle_md5s": sorted({copy["md5"] for copy in copies})})
only_tcia = sorted(set(tcia) - set(kaggle))
only_kaggle = sorted(set(kaggle) - set(tcia))

# Differences per TCIA source folder, so a pattern (if any) is visible.
differing_by_folder = defaultdict(int)
for item in differing:
    differing_by_folder[item["tcia_folder"]] += 1

result = {
    "what_this_is": "MD5 of each NIfTI file in the Kaggle copy versus TCIA's .sums list, matched by file name (secondary check, U5).",
    "tcia_nifti_training_files": len(tcia),
    "kaggle_nifti_file_names": len(kaggle),
    "kaggle_names_with_more_than_one_copy": sorted(n for n, c in kaggle.items() if len(c) > 1),
    "matching": len(matching),
    "differing": len(differing),
    "only_in_tcia_list": only_tcia,
    "only_in_kaggle_copy": only_kaggle,
    "differing_by_tcia_folder": dict(sorted(differing_by_folder.items())),
    "differing_files": differing,
}
with open(OUTPUT, "w") as handle:
    json.dump(result, handle, indent=2)
print(json.dumps({k: v for k, v in result.items() if k != "differing_files"}, indent=2)[:3000])
