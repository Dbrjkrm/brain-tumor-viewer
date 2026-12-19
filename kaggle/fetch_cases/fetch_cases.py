# =============================================================================
# fetch_cases.py
#
# What this file is for:
#   Copy the five files (four scans and the reference outline) of a few named
#   cases out of the Kaggle copy's 13 GB archive, so they can be downloaded to
#   the laptop for 3D Slicer and for scoring. No GPU, no internet, no model.
#
# How it fits the project:
#   Sessions 8 and 9 need one case on the laptop. The files are downloaded
#   only to C:\BrainTumorData, never into the Git repo (scan files are never
#   committed). Edit CASE_IDS to fetch other cases.
# =============================================================================

import hashlib
import json
import os
import tarfile

# Seen cases only, from data_lists/seen_sanity.csv (from the BraTS 2018 set used to develop the model).
CASE_IDS = ["BraTS2021_00106", "BraTS2021_00107"]   # 00107 added Session 18 (tumor on the left)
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
        if member.isfile() and name[:15] in CASE_IDS:
            target_folder = os.path.join(OUTPUT, name[:15])
            os.makedirs(target_folder, exist_ok=True)
            member.name = name                       # drop the folder part
            archive.extract(member, target_folder, filter="data")
            with open(os.path.join(target_folder, name), "rb") as handle:
                fingerprints[name] = hashlib.sha256(handle.read()).hexdigest()
            print("Unpacked", name, member.size, "bytes")

# Fingerprints let the laptop check the files arrived unchanged.
with open("/kaggle/working/fetch_fingerprints.json", "w") as handle:
    json.dump(fingerprints, handle, indent=2)
print(len(fingerprints), "files unpacked for", len(CASE_IDS), "cases")
