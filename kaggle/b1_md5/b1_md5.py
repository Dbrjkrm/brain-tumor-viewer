# =============================================================================
# kaggle/b1_md5/b1_md5.py  (Buffer B1, secondary check; open item U5)
#
# What this file is for:
#   Compute the MD5 checksum of every file inside the Kaggle copy of BraTS 2021
#   (dschettler8845/brats-2021-task1), so it can be compared with TCIA's own
#   checksum list, RSNA-ASNR-MICCAI-BraTS-2021.sums. A checksum is a short
#   "fingerprint" of a file's exact bytes: if one byte differs, the MD5 differs.
#
# How it fits the project:
#   This run only reads the Kaggle copy and writes one table
#   (kaggle_md5.csv: file name, size in bytes, MD5). The comparison with TCIA's
#   list is done on the laptop by scripts/b1_compare_md5.py, so TCIA's list is
#   never uploaded anywhere. A mismatch is reported but does not block anything
#   (docs/DATA_ACCESS.md, U5): TCIA warned that Aspera checksums have
#   occasionally been unreliable.
#
# Runs on CPU only, with no internet. Nothing is unpacked to disk: each file is
# read straight out of the .tar archive and hashed piece by piece.
# =============================================================================

import csv
import glob
import hashlib
import json
import os
import tarfile
import time

# ---- 1. Find the dataset's .tar archives ---------------------------------------
archives = sorted(glob.glob("/kaggle/input/**/*.tar", recursive=True))
print("Archives found:", archives)
if not archives:
    raise SystemExit("No .tar archives found under /kaggle/input. Stop.")

# ---- 2. Hash every file inside every archive -----------------------------------
rows = []
started = time.time()
for archive in archives:
    with tarfile.open(archive, "r|") as tar:          # "r|": read once, front to back
        for member in tar:
            if not member.isfile():
                continue
            md5 = hashlib.md5()
            handle = tar.extractfile(member)
            while True:
                piece = handle.read(1 << 20)          # 1 MB at a time
                if not piece:
                    break
                md5.update(piece)
            rows.append({"archive": os.path.basename(archive), "path_in_archive": member.name,
                         "file_name": os.path.basename(member.name), "size_bytes": member.size,
                         "md5": md5.hexdigest()})
            if len(rows) % 500 == 0:
                print(f"{len(rows)} files hashed ({time.time() - started:.0f} s)")

# ---- 3. Save the table and a short summary ----------------------------------------
with open("/kaggle/working/kaggle_md5.csv", "w", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
summary = {"archives": [os.path.basename(a) for a in archives], "files_hashed": len(rows),
           "nifti_files": sum(r["file_name"].endswith(".nii.gz") for r in rows),
           "seconds": round(time.time() - started)}
with open("/kaggle/working/kaggle_md5_summary.json", "w") as handle:
    json.dump(summary, handle, indent=2)
print(json.dumps(summary, indent=2))
