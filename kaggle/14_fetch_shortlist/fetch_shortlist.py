# =============================================================================
# fetch_shortlist.py  (Session 14)
#
# What this file is for:
#   Copy the five files (four scans and the reference outline) of each of the
#   12 shortlisted demo cases out of the Kaggle copy's 13 GB archive, so they
#   can be downloaded to the laptop and checked by eye in 3D Slicer. No GPU,
#   no internet, no model: it only unpacks files and fingerprints them.
#
# How it fits the project:
#   The 12 cases were chosen by scripts/14_choose_demo_cases.py
#   (results/demo_selection/shortlist_12.csv). The list below is copied from
#   that file. The files are downloaded only to C:\BrainTumorData, never into
#   the Git repo. The MD5 of each file lets the laptop check it against TCIA's
#   own checksum list; the SHA-256 checks the download arrived unchanged.
# =============================================================================

import hashlib
import json
import os
import tarfile

# The shortlist, in group order (copied from results/demo_selection/shortlist_12.csv).
# Kept exactly as it was run. After the Dec 19, 2026 tie fix the shortlist lists
# 00477 before 00526; the same 12 cases, so the fetched files are the same.
CASE_IDS = ["BraTS2021_00526", "BraTS2021_00477", "BraTS2021_01074",
            "BraTS2021_00077", "BraTS2021_00006", "BraTS2021_01085",
            "BraTS2021_00021", "BraTS2021_00753", "BraTS2021_00621",
            "BraTS2021_01054", "BraTS2021_00732", "BraTS2021_00605"]
OUTPUT = "/kaggle/working/cases"

# Find the big archive wherever Kaggle attached the dataset.
archive_path = None
for folder, subfolders, files in os.walk("/kaggle/input"):
    if "BraTS2021_Training_Data.tar" in files:
        archive_path = os.path.join(folder, "BraTS2021_Training_Data.tar")
print("Archive:", archive_path)

# Walk the archive's packing list once and unpack only the wanted cases.
fingerprints = {}
with tarfile.open(archive_path) as archive:
    for member in archive:
        name = os.path.basename(member.name)
        if member.isfile() and name.endswith(".nii.gz") and name[:15] in CASE_IDS:
            target_folder = os.path.join(OUTPUT, name[:15])
            os.makedirs(target_folder, exist_ok=True)
            member.name = name                       # drop the folder part
            archive.extract(member, target_folder, filter="data")
            with open(os.path.join(target_folder, name), "rb") as handle:
                content = handle.read()
            fingerprints[name] = {"bytes": len(content),
                                  "md5": hashlib.md5(content).hexdigest(),
                                  "sha256": hashlib.sha256(content).hexdigest()}
            print("Unpacked", name, len(content), "bytes")

# Stop loudly if any case is incomplete: every case must have exactly 5 files.
for case_id in CASE_IDS:
    count = sum(1 for name in fingerprints if name.startswith(case_id))
    assert count == 5, f"{case_id} has {count} files, expected 5"

with open("/kaggle/working/fetch_fingerprints.json", "w") as handle:
    json.dump(fingerprints, handle, indent=2, sort_keys=True)
print(len(fingerprints), "files unpacked for", len(CASE_IDS), "cases,",
      sum(f["bytes"] for f in fingerprints.values()), "bytes in total")
