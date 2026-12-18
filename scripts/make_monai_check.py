# =============================================================================
# scripts/make_monai_check.py  (Session 12)
#
# What this file is for:
#   Make the Kaggle run folder kaggle/12_monai_check/ from
#   kaggle/monai_check_template.py: it pastes in evaluation/metrics.py exactly
#   as committed in Git (with its SHA-256 fingerprint) and the 5 seen cases to
#   check, and writes kernel-metadata.json. The run then compares our Dice and
#   HD95 with MONAI's on those cases.
#
# The 5 cases, by rule: the first 5 cases of data_lists/seen_sanity.csv.
# Run: .\.venv\Scripts\python.exe scripts\make_monai_check.py
# =============================================================================

import csv
import hashlib
import json
import os
import subprocess

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# metrics.py as stored in Git (so the run tests the committed code, not an
# unsaved edit on the laptop).
metrics_py = subprocess.run(["git", "show", "HEAD:evaluation/metrics.py"], cwd=PROJECT,
                            capture_output=True, check=True).stdout.decode("utf-8")
if "'''" in metrics_py:
    raise SystemExit("metrics.py contains ''' and cannot be pasted safely.")
fingerprint = hashlib.sha256(metrics_py.encode("utf-8")).hexdigest()

case_ids = [row["case_id"] for row in
            csv.DictReader(open(os.path.join(PROJECT, "data_lists", "seen_sanity.csv")))][:5]

template = open(os.path.join(PROJECT, "kaggle", "monai_check_template.py"), encoding="utf-8").read()
code = (template.replace("__CASE_IDS__", repr(case_ids))
                .replace("__METRICS_PY_SHA256__", fingerprint)
                .replace("__METRICS_PY__", metrics_py))
folder = os.path.join(PROJECT, "kaggle", "12_monai_check")
os.makedirs(folder, exist_ok=True)
with open(os.path.join(folder, "monai_check.py"), "w", encoding="utf-8", newline="\n") as handle:
    handle.write(code)
metadata = {"id": "debrajkarmaker/btv-12-monai-check", "title": "btv 12 monai check",
            "code_file": "monai_check.py", "language": "python", "kernel_type": "script",
            "is_private": "true", "enable_gpu": "false", "enable_internet": "true",
            "dataset_sources": [], "competition_sources": [],
            "kernel_sources": ["debrajkarmaker/btv-10-seen-sanity"], "model_sources": []}
with open(os.path.join(folder, "kernel-metadata.json"), "w") as handle:
    json.dump(metadata, handle, indent=2)
print("Made kaggle/12_monai_check for", case_ids, "metrics.py sha256", fingerprint)
