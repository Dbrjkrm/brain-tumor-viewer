# =============================================================================
# scripts/check_slicer_saves.py  (Dec 19, 2026; read-only check)
#
# What this file is for:
#   On the night of Dec 18, 2026, Debraj closed several 3D Slicer windows and
#   clicked Save without knowing what was saved or where. This script checks,
#   WITHOUT changing, moving or deleting anything:
#     1. which Slicer-type files exist (.mrml, .mrb, .nrrd, .seg.nrrd, ...) in
#        C:\BrainTumorData, the project folder, and the top level of Documents,
#        Desktop, Downloads and the user folder (file names, sizes and dates only;
#        no personal file is opened);
#     2. that every original scan and reference outline on this laptop (the
#        cases and tcia_cases folders, including 00106 and 00107, which were
#        open that night) still has the MD5 in TCIA's list;
#     3. that the AI predictions are unchanged: every file of the locked-test
#        run (399 cases) and of the one-case run (00106), plus the copies of
#        00106's prediction in the cases folder, is compared byte for byte
#        (SHA-256) with a fresh download of the same Kaggle run's output
#        (C:\BrainTumorData\kaggle_out\recheck_dec19, downloaded Dec 19, 2026);
#     4. that no Slicer file is tracked in, or sitting in, the repo.
#   Results: results/pipeline_checks/dec19_slicer_save_check.json
#
# Run: .\.venv\Scripts\python.exe scripts\check_slicer_saves.py
# =============================================================================

import datetime
import hashlib
import json
import os
import subprocess

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = r"C:\BrainTumorData"
SUMS = os.path.join(DATA, "meta", "RSNA-ASNR-MICCAI-BraTS-2021.sums")
HOME = r"C:\Users\debra"
OUTPUT = os.path.join(PROJECT, "results", "pipeline_checks", "dec19_slicer_save_check.json")
SLICER_ENDINGS = (".mrml", ".mrb", ".nrrd", ".nhdr", ".seg.nrrd", ".vtk", ".vtp", ".fcsv", ".mrk.json")
TCIA_ENDINGS = ("_t1.nii.gz", "_t1ce.nii.gz", "_t2.nii.gz", "_flair.nii.gz", "_seg.nii.gz")
SKIP_FOLDERS = {"node_modules", ".venv", ".git"}


def sha256_of(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def md5_of(path):
    with open(path, "rb") as handle:
        return hashlib.md5(handle.read()).hexdigest()


def when(path):
    return datetime.datetime.fromtimestamp(os.path.getmtime(path)).isoformat(timespec="seconds")


report = {"checked_on": datetime.date.today().isoformat(), "changed_nothing": True}

# ---- 1. Slicer-type files: names, sizes and dates only ---------------------------
deep = [DATA, PROJECT]
top_only = [HOME, os.path.join(HOME, "Documents"), os.path.join(HOME, "OneDrive", "Documents"),
            os.path.join(HOME, "Desktop"), os.path.join(HOME, "OneDrive", "Desktop"),
            os.path.join(HOME, "Downloads")]
found = []
for root in deep:
    for folder, subfolders, files in os.walk(root):
        subfolders[:] = [s for s in subfolders if s not in SKIP_FOLDERS]
        found += [os.path.join(folder, f) for f in files if f.lower().endswith(SLICER_ENDINGS)]
for folder in top_only:
    if os.path.isdir(folder):
        found += [os.path.join(folder, f) for f in os.listdir(folder)
                  if f.lower().endswith(SLICER_ENDINGS) and os.path.isfile(os.path.join(folder, f))]
report["slicer_files_found"] = [{"path": p, "bytes": os.path.getsize(p), "modified": when(p)} for p in sorted(set(found))]

# ---- 2. Original scans and outlines against TCIA's MD5 list ----------------------
tcia = {}
with open(SUMS, encoding="utf-8") as handle:
    for line in handle:
        md5, path = line.rstrip("\r\n").split(" ", 1)
        if "/BraTS2021_TrainingSet/" in path and path.endswith(".nii.gz"):
            tcia[os.path.basename(path)] = md5
originals = {"checked": 0, "match": 0, "differ": [], "not_in_list": []}
for folder_name in ("cases", "tcia_cases"):
    for case in sorted(os.listdir(os.path.join(DATA, folder_name))):
        case_folder = os.path.join(DATA, folder_name, case)
        for name in sorted(os.listdir(case_folder)):
            if not name.endswith(TCIA_ENDINGS):
                continue
            originals["checked"] += 1
            if name not in tcia:
                originals["not_in_list"].append(f"{folder_name}/{case}/{name}")
            elif md5_of(os.path.join(case_folder, name)) == tcia[name]:
                originals["match"] += 1
            else:
                originals["differ"].append(f"{folder_name}/{case}/{name}")
report["original_scans_and_outlines_vs_tcia_md5"] = originals

# ---- 3. Predictions against a fresh download of the Kaggle output ----------------
def compare_folders(local, fresh, only_endings=None):
    """Every file in the fresh download must exist locally with the same bytes,
    and the local folder must hold no extra file of the same kinds."""
    result = {"local": local, "fresh_download": fresh, "compared": 0, "identical": 0,
              "differ": [], "missing_locally": [], "extra_locally": []}
    fresh_names = {f for f in os.listdir(fresh) if os.path.isfile(os.path.join(fresh, f))}
    local_names = {f for f in os.listdir(local) if os.path.isfile(os.path.join(local, f))}
    if only_endings:
        fresh_names = {f for f in fresh_names if f.endswith(only_endings)}
        local_names = {f for f in local_names if f.endswith(only_endings)}
    for name in sorted(fresh_names):
        if name not in local_names:
            result["missing_locally"].append(name)
            continue
        result["compared"] += 1
        if sha256_of(os.path.join(fresh, name)) == sha256_of(os.path.join(local, name)):
            result["identical"] += 1
        else:
            result["differ"].append(name)
    result["extra_locally"] = sorted(local_names - fresh_names)
    return result


def find_folder(root, wanted_file_ending):
    """The folder inside a download that holds the prediction files."""
    for folder, _, files in os.walk(root):
        if any(f.endswith(wanted_file_ending) for f in files):
            return folder
    raise SystemExit(f"No prediction files found under {root}")


RECHECK = os.path.join(DATA, "kaggle_out", "recheck_dec19")
fresh_locked = find_folder(os.path.join(RECHECK, "12_locked_test"), "_pred_labels.nii.gz")
fresh_one = find_folder(os.path.join(RECHECK, "07_one_case"), "_pred_labels.nii.gz")
report["locked_test_run"] = compare_folders(
    os.path.join(DATA, "kaggle_out", "12_locked_test", "12_locked_test"), fresh_locked)
report["one_case_run_00106"] = compare_folders(
    os.path.join(DATA, "kaggle_out", "07_one_case", "predictions"), fresh_one, (".nii.gz",))
report["cases_folder_copy_of_00106_prediction"] = compare_folders(
    os.path.join(DATA, "cases", "BraTS2021_00106"), fresh_one, ("_pred_labels.nii.gz", "_pred_channels_TC_WT_ET.nii.gz"))
report["locked_test_pred_labels_files_identical"] = sum(
    1 for f in os.listdir(fresh_locked) if f.endswith("_pred_labels.nii.gz")
    and f not in report["locked_test_run"]["differ"] and f not in report["locked_test_run"]["missing_locally"])

# ---- 4. The repo: no Slicer files tracked or present -----------------------------
tracked = subprocess.run(["git", "ls-files"], cwd=PROJECT, capture_output=True, text=True, check=True).stdout.split("\n")
report["slicer_files_tracked_in_repo"] = [f for f in tracked if f.lower().endswith(SLICER_ENDINGS)]
report["slicer_files_in_repo_folder"] = [f["path"] for f in report["slicer_files_found"] if f["path"].startswith(PROJECT)]

problems = (originals["differ"] + originals["not_in_list"]
            + [f"locked: {x}" for x in report["locked_test_run"]["differ"] + report["locked_test_run"]["missing_locally"]]
            + [f"07: {x}" for x in report["one_case_run_00106"]["differ"] + report["one_case_run_00106"]["missing_locally"]]
            + [f"cases/00106: {x}" for x in report["cases_folder_copy_of_00106_prediction"]["differ"]]
            + report["slicer_files_tracked_in_repo"] + report["slicer_files_in_repo_folder"])
report["problems"] = problems
with open(OUTPUT, "w") as handle:
    json.dump(report, handle, indent=2)

print(f"Slicer-type files found: {len(report['slicer_files_found'])}")
for f in report["slicer_files_found"]:
    print(f"  {f['modified']}  {f['bytes']:>7,}  {f['path']}")
print(f"Original scans/outlines vs TCIA MD5: {originals['match']} of {originals['checked']} match; differ {originals['differ']}; not in list {originals['not_in_list']}")
for key in ("locked_test_run", "one_case_run_00106", "cases_folder_copy_of_00106_prediction"):
    r = report[key]
    print(f"{key}: {r['identical']} of {r['compared']} identical; differ {r['differ']}; missing {r['missing_locally']}; extra locally {r['extra_locally'][:5]}")
print(f"Locked-test prediction label files identical: {report['locked_test_pred_labels_files_identical']}")
print(f"Slicer files tracked in repo: {report['slicer_files_tracked_in_repo']}; in repo folder: {report['slicer_files_in_repo_folder']}")
print("PROBLEMS:" if problems else "No problems found.", *problems[:20], sep="\n  ")
