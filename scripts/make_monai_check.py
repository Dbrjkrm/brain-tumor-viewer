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
# The 5 cases, by rule: the first 5 cases of the chosen list (docs/METRIC_RULES.md 3:
# seen cases before approval; the 5 lowest-numbered locked-test cases after the run).
# Run (seen cases, Session 12):  .\.venv\Scripts\python.exe scripts\make_monai_check.py
# Run (locked test, Session 13): .\.venv\Scripts\python.exe scripts\make_monai_check.py locked_test btv-12-locked-test 13_monai_check_locked
# =============================================================================

import csv
import hashlib
import json
import os
import subprocess
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Optional arguments: which frozen list, which earlier Kaggle run holds its
# predictions, and the run folder name. Defaults: the Session 12 seen-case check.
LIST_NAME = sys.argv[1] if len(sys.argv) > 1 else "seen_sanity"
SOURCE_RUN = sys.argv[2] if len(sys.argv) > 2 else "btv-10-seen-sanity"
FOLDER_NAME = sys.argv[3] if len(sys.argv) > 3 else "12_monai_check"

# metrics.py as stored in Git (so the run tests the committed code, not an
# unsaved edit on the laptop).
metrics_py = subprocess.run(["git", "show", "HEAD:evaluation/metrics.py"], cwd=PROJECT,
                            capture_output=True, check=True).stdout.decode("utf-8")
if "'''" in metrics_py:
    raise SystemExit("metrics.py contains ''' and cannot be pasted safely.")
fingerprint = hashlib.sha256(metrics_py.encode("utf-8")).hexdigest()

case_ids = sorted(row["case_id"] for row in
                  csv.DictReader(open(os.path.join(PROJECT, "data_lists", f"{LIST_NAME}.csv"))))[:5]

template = open(os.path.join(PROJECT, "kaggle", "monai_check_template.py"), encoding="utf-8").read()
code = (template.replace("__CASE_IDS__", repr(case_ids))
                .replace("__METRICS_PY_SHA256__", fingerprint)
                .replace("__METRICS_PY__", metrics_py))
folder = os.path.join(PROJECT, "kaggle", FOLDER_NAME)
os.makedirs(folder, exist_ok=True)
with open(os.path.join(folder, "monai_check.py"), "w", encoding="utf-8", newline="\n") as handle:
    handle.write(code)
slug = "btv-" + FOLDER_NAME.replace("_", "-")
metadata = {"id": f"debrajkarmaker/{slug}", "title": slug.replace("-", " "),
            "code_file": "monai_check.py", "language": "python", "kernel_type": "script",
            "is_private": "true", "enable_gpu": "false", "enable_internet": "true",
            "dataset_sources": [], "competition_sources": [],
            "kernel_sources": [f"debrajkarmaker/{SOURCE_RUN}"], "model_sources": []}
with open(os.path.join(folder, "kernel-metadata.json"), "w") as handle:
    json.dump(metadata, handle, indent=2)
print(f"Made kaggle/{FOLDER_NAME} for", case_ids, "metrics.py sha256", fingerprint)
