# =============================================================================
# scripts/make_kaggle_run.py
#
# What this file is for:
#   Make a Kaggle run folder from kaggle/run_cases_template.py and one FROZEN
#   case list in data_lists/. It pastes the list in word for word (exactly as
#   stored in Git) and its SHA-256 fingerprint, and writes kernel-metadata.json.
#
# How it fits the project:
#   The frozen lists' fingerprints are recorded in docs/METHODS_NOTES.md
#   section 1. This script refuses to make a run if the list in Git does not
#   have its recorded fingerprint, and the run itself checks again on Kaggle.
#   No locked-test run may be made until docs/METRIC_RULES.md and the demo-case
#   selection rule are approved, committed and pushed (PLAN.md catch-up rules).
#
# Example (from the project folder):
#   .\.venv\Scripts\python.exe scripts\make_kaggle_run.py seen_sanity 10_seen_sanity
# =============================================================================

import hashlib
import json
import os
import subprocess
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The fingerprints recorded when the lists were frozen (docs/METHODS_NOTES.md 1).
FROZEN_FINGERPRINTS = {
    "seen_sanity": "1f32ab7a63811c4217480636a15fa5d33080fa89e78b705937466681bbd0ad82",
    "locked_test": "88e9cbceb24dcceaa7905dad34beaa5cce30dadcbb46a30d3196568e259bacb6",
    "dev_pool": "e7cffe57e43bd08d465623bbb98bb9e05016054b1d843544960b98e53ffaae51",
}
# The channel-swap test (Session 10) uses the first 3 seen cases, by rule.
SWAP_TEST = {"seen_sanity": ["BraTS2021_00106", "BraTS2021_00107", "BraTS2021_00116"]}

list_name, folder_name = sys.argv[1], sys.argv[2]

# Read the list exactly as Git stores it (with LF line endings), not the
# Windows working copy, so the fingerprint is computed on the frozen bytes.
csv_text = subprocess.run(["git", "show", f"HEAD:data_lists/{list_name}.csv"], cwd=PROJECT,
                          capture_output=True, check=True).stdout.decode("utf-8")
fingerprint = hashlib.sha256(csv_text.encode("utf-8")).hexdigest()
if fingerprint != FROZEN_FINGERPRINTS[list_name]:
    raise SystemExit(f"{list_name}.csv fingerprint {fingerprint} is not the frozen one. Stop.")
if '"""' in csv_text:
    raise SystemExit("The list contains triple quotes; it cannot be pasted safely.")

template = open(os.path.join(PROJECT, "kaggle", "run_cases_template.py"), encoding="utf-8").read()
code = (template.replace("__RUN_NAME__", folder_name)
                .replace("__CASE_LIST_SHA256__", fingerprint)
                .replace("__SWAP_TEST_CASES__", repr(SWAP_TEST.get(list_name, [])))
                .replace("__CASE_LIST_CSV__", csv_text))

run_folder = os.path.join(PROJECT, "kaggle", folder_name)
os.makedirs(run_folder, exist_ok=True)
with open(os.path.join(run_folder, "run_cases.py"), "w", encoding="utf-8", newline="\n") as handle:
    handle.write(code)
slug = "btv-" + folder_name.replace("_", "-")
metadata = {
    "id": f"debrajkarmaker/{slug}", "title": slug.replace("-", " "),
    "code_file": "run_cases.py", "language": "python", "kernel_type": "script",
    "is_private": "true", "enable_gpu": "true", "enable_internet": "true",
    "machine_shape": "NvidiaTeslaT4",
    "dataset_sources": ["dschettler8845/brats-2021-task1"],
    "competition_sources": [], "kernel_sources": [], "model_sources": [],
}
with open(os.path.join(run_folder, "kernel-metadata.json"), "w") as handle:
    json.dump(metadata, handle, indent=2)
print(f"Made kaggle/{folder_name} ({list_name}, fingerprint OK), Kaggle id {metadata['id']}")
