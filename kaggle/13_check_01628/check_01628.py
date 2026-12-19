# =============================================================================
# kaggle/13_check_01628/check_01628.py  (Session 13, worst-case check)
#
# What this file is for:
#   Copy the five files of locked-test case BraTS2021_01628 (four scans and the
#   reference outline) out of the Kaggle copy's archive, with the MD5 of each,
#   so the laptop can confirm the scans, the reference and the AI prediction
#   all belong to the same case. No GPU, no internet, no model: nothing is
#   re-run and nothing is tuned.
#
# How it fits the project:
#   01628 is the worst locked-test case: the AI and reference outlines share no
#   voxel. Before describing it, its files are checked (audit, Dec 18, 2026).
#   The files are downloaded only to C:\BrainTumorData, never into the repo.
# =============================================================================

import hashlib
import json
import os
import tarfile

CASE_ID = "BraTS2021_01628"
OUTPUT = "/kaggle/working/case"

# Find the big archive wherever Kaggle attached the dataset.
archive_path = None
for folder, subfolders, files in os.walk("/kaggle/input"):
    if "BraTS2021_Training_Data.tar" in files:
        archive_path = os.path.join(folder, "BraTS2021_Training_Data.tar")
print("Archive:", archive_path)

# Walk the archive's packing list once and unpack only this case's files,
# recording where each sat in the archive and its MD5 (TCIA's list uses MD5).
found = {}
os.makedirs(OUTPUT, exist_ok=True)
with tarfile.open(archive_path) as archive:
    for member in archive:
        name = os.path.basename(member.name)
        if member.isfile() and name.startswith(CASE_ID + "_"):
            path_in_archive = member.name
            member.name = name                       # drop the folder part
            archive.extract(member, OUTPUT, filter="data")
            with open(os.path.join(OUTPUT, name), "rb") as handle:
                md5 = hashlib.md5(handle.read()).hexdigest()
            found[name] = {"path_in_archive": path_in_archive, "bytes": member.size, "md5": md5}
            print(name, member.size, md5)

with open("/kaggle/working/check_01628.json", "w") as handle:
    json.dump({"case_id": CASE_ID, "files": found}, handle, indent=2)
print(len(found), "files")
