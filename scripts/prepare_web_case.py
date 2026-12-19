# =============================================================================
# scripts/prepare_web_case.py  (Session 15, Half B)
#
# What this file is for:
#   Turn one demo case into small files a web browser can load quickly:
#     - the four scans (T1c, T1, T2, FLAIR), each clipped and converted to
#       8-bit (whole numbers 0-255) and saved as .nii.gz, with the original
#       position information (affine, qform, sform) unchanged;
#     - the expert-approved reference outline and the AI outline as 8-bit
#       label maps (values 0, 1, 2, 4, copied exactly);
#     - case.json: the case's scores, source collection, citation and a
#       record of exactly what was changed.
#   It then reloads every file it wrote and checks, in code, that nothing was
#   flipped or moved and that the outlines are unchanged.
#
# How it fits the project:
#   Only TCIA's own files are made into web files (docs/DATA_ACCESS.md 1), so
#   the scans and reference come from C:\BrainTumorData\tcia_cases (checked equal
#   to the Kaggle copy in Session 14), and the AI outline from the locked-test
#   run. Outputs go to C:\BrainTumorData\web_dev\<case>\, outside the repo; the
#   site's development server reads them from there. Only a small report with
#   numbers (no pictures, no scan data) is written into the repo.
#
# The conversion, in plain words:
#   MRI brightness has no fixed scale. For each scan, take the brain voxels
#   (non-zero), find the brightness that 99.5% of them are at or below (the
#   99.5th percentile), and call that the top. Every voxel is divided by the
#   top, cut off at 1 (the brightest 0.5% become pure white: that is the
#   "clipping"), multiplied by 255 and rounded. Background stays exactly 0.
#   What is lost: fine brightness steps (65,536 possible values become 256)
#   and detail among the brightest 0.5% of brain voxels. It is a display copy;
#   no score was ever computed from it.
#
# Run (one case at a time):
#   .\.venv\Scripts\python.exe scripts\prepare_web_case.py BraTS2021_00477
# =============================================================================

import hashlib
import json
import os
import sys

import nibabel as nib
import numpy as np
import pandas as pd

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TCIA_CASES = r"C:\BrainTumorData\tcia_cases"
PREDICTIONS = r"C:\BrainTumorData\kaggle_out\12_locked_test\12_locked_test"
WEB_ROOT = r"C:\BrainTumorData\web_dev"
METRICS = os.path.join(PROJECT, "results", "locked_test", "metrics_per_case.csv")
DEMO_CASES = os.path.join(PROJECT, "results", "demo_cases.csv")
TCIA_CHECK = os.path.join(PROJECT, "results", "demo_selection", "tcia_vs_kaggle.json")
REPORTS = os.path.join(PROJECT, "results", "web_cases")

TOP_PERCENTILE = 99.5          # brightness that counts as "white"
SCANS = {"t1c": "t1ce", "t1": "t1", "t2": "t2", "flair": "flair"}   # web name: TCIA ending
REGIONS = ["WT", "TC", "ET"]

# Smaller files: compress as hard as gzip can (level 9). The browser unpacks
# them the same way whatever the level; only the download size changes.
nib.openers.Opener.default_compresslevel = 9

case_id = sys.argv[1]
demo = pd.read_csv(DEMO_CASES).set_index("case_id")
if case_id not in demo.index or demo.loc[case_id, "status"] != "final":
    raise SystemExit(f"{case_id} is not one of the 8 confirmed demo cases (results/demo_cases.csv).")
with open(TCIA_CHECK) as handle:
    if not json.load(handle)["cases"].get(case_id):
        raise SystemExit(f"{case_id} has no TCIA-versus-Kaggle comparison. Stop.")

source_folder = os.path.join(TCIA_CASES, case_id)
out_folder = os.path.join(WEB_ROOT, case_id)
os.makedirs(out_folder, exist_ok=True)
os.makedirs(REPORTS, exist_ok=True)


def sha256_of(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def same_position(original, copy):
    """True if two images sit in exactly the same place in the patient: same
    grid shape, same affine, same qform and sform (and their codes)."""
    return (original.shape == copy.shape
            and np.array_equal(original.affine, copy.affine)
            and np.array_equal(original.get_qform(), copy.get_qform())
            and np.array_equal(original.get_sform(), copy.get_sform())
            and int(original.header["qform_code"]) == int(copy.header["qform_code"])
            and int(original.header["sform_code"]) == int(copy.header["sform_code"]))


def to_8bit(values, top):
    """The conversion described at the top of this file."""
    scaled = np.clip(values.astype(np.float64), 0, top) / top * 255.0
    return np.rint(scaled).astype(np.uint8)


def save_like(data, original, path, description):
    """Save `data` with the original file's header (so the position information
    is copied unchanged), as 8-bit, with no brightness scaling stored."""
    header = original.header.copy()
    header.set_data_dtype(np.uint8)
    header["descrip"] = description.encode("ascii")[:79]
    image = nib.Nifti1Image(data, original.affine, header=header)
    image.header.set_slope_inter(1, 0)
    nib.save(image, path)


report = {"case_id": case_id, "checks": {}, "files": {}}
problems = []

# ---- 1. The four scans --------------------------------------------------------------
scan_records = {}
for web_name, ending in SCANS.items():
    source_path = os.path.join(source_folder, f"{case_id}_{ending}.nii.gz")
    original = nib.load(source_path)
    values = np.asanyarray(original.dataobj)
    if values.min() < 0:
        problems.append(f"{ending}: negative values found; they become 0")
    brain = values[values > 0]
    top = float(np.percentile(brain, TOP_PERCENTILE))
    converted = to_8bit(values, top)

    out_path = os.path.join(out_folder, f"{web_name}.nii.gz")
    save_like(converted, original, out_path, f"BTV web copy: 8-bit, clipped at p{TOP_PERCENTILE}")
    # Viewers read cal_min/cal_max as the display range: the full 0-255.
    reloaded = nib.load(out_path)
    reloaded.header["cal_min"], reloaded.header["cal_max"] = 0, 255
    nib.save(reloaded, out_path)

    # Checks: reread from disk and compare with the original.
    written = nib.load(out_path)
    written_values = np.asanyarray(written.dataobj)
    in_brain = values > 0
    correlation = float(np.corrcoef(values[in_brain].astype(float),
                                    written_values[in_brain].astype(float))[0, 1])
    checks = {
        "same_position": same_position(original, written),
        "same_orientation_codes": nib.aff2axcodes(original.affine) == nib.aff2axcodes(written.affine),
        "stored_as_uint8": written.get_data_dtype() == np.uint8,
        "values_equal_the_conversion": bool(np.array_equal(written_values, converted)),
        "background_still_zero": bool((written_values[values == 0] == 0).all()),
        # A flip or shift inside the file would scramble which voxel holds which
        # brightness; the 8-bit copy must follow the original almost perfectly.
        "correlation_with_original_in_brain": correlation,
        "correlation_above_0_99": correlation > 0.99,
    }
    for name, ok in checks.items():
        if ok is False:
            problems.append(f"{web_name}: {name} failed")
    scan_records[web_name] = {
        "from_tcia_file": os.path.basename(source_path),
        "original_type": str(original.get_data_dtype()),
        "original_max": float(values.max()),
        "clip_top_original_units": top,
        "brain_voxels": int(in_brain.sum()),
        "brain_voxels_clipped_to_255": int((values > top).sum()),
        "brain_voxels_now_0": int((written_values[in_brain] == 0).sum()),
    }
    report["checks"][web_name] = checks

# ---- 2. The two outlines (copied exactly, as 8-bit) ----------------------------------
scan_reference = nib.load(os.path.join(source_folder, f"{case_id}_t1ce.nii.gz"))
outline_sources = {
    "reference_labels": os.path.join(source_folder, f"{case_id}_seg.nii.gz"),
    "ai_labels": os.path.join(PREDICTIONS, f"{case_id}_pred_labels.nii.gz"),
}
for web_name, source_path in outline_sources.items():
    original = nib.load(source_path)
    labels = np.asanyarray(original.dataobj)
    values_present = sorted(int(v) for v in np.unique(labels))
    if not set(values_present) <= {0, 1, 2, 4}:
        problems.append(f"{web_name}: label values {values_present}")
    if not (original.shape == scan_reference.shape
            and np.allclose(original.affine, scan_reference.affine, atol=1e-4)):
        problems.append(f"{web_name}: not on the scan's grid")
    out_path = os.path.join(out_folder, f"{web_name}.nii.gz")
    # The outlines are written with the T1c scan's header, so all six web files
    # share one identical affine (the AI file's affine was checked equal above).
    save_like(labels.astype(np.uint8), scan_reference, out_path, "BTV web copy: labels 0,1,2,4")
    written = nib.load(out_path)
    written_labels = np.asanyarray(written.dataobj)
    checks = {
        "same_position_as_t1c": same_position(scan_reference, written),
        "every_voxel_equal": bool(np.array_equal(written_labels, labels)),
        "label_values": values_present,
    }
    for name in ("same_position_as_t1c", "every_voxel_equal"):
        if not checks[name]:
            problems.append(f"{web_name}: {name} failed")
    report["checks"][web_name] = checks

# ---- 3. case.json: scores, source and what changed ------------------------------------
metrics = pd.read_csv(METRICS).set_index("case_id").loc[case_id]
row = demo.loc[case_id]
case_info = {
    "case_id": case_id,
    "not_for_diagnosis": "Research and education project. Not for diagnosis.",
    "group": row["group"],
    "description": row["description"],
    "tumor_side_from_header": row["tumor_side_from_header"],
    "source_collection": row["source_collection"],
    "source_collection_citation": row["source_collection_citation"],
    "also_cite": row["also_cite"],
    "scores": {region: {"dice": float(metrics[f"dice_{region}"]),
                        "hd95_mm": float(metrics[f"hd95_{region}_mm"]),
                        "case_type": metrics[f"case_type_{region}"],
                        "reference_voxels": int(metrics[f"reference_voxels_{region}"]),
                        "ai_voxels": int(metrics[f"predicted_voxels_{region}"])}
               for region in REGIONS},
    "scores_source": "results/locked_test/metrics_per_case.csv (scored under docs/METRIC_RULES.md)",
    "changes_from_tcia_files": (
        f"Scans clipped at their {TOP_PERCENTILE}th-percentile brain brightness and converted to "
        "8-bit (0-255); recompressed. Outlines copied exactly as 8-bit label maps. Position "
        "information unchanged. The AI outline was made by a pretrained model (MONAI "
        "brats_mri_segmentation v0.5.4), not trained by this project."),
    "scans": scan_records,
}
with open(os.path.join(out_folder, "case.json"), "w") as handle:
    json.dump(case_info, handle, indent=2)

# ---- 4. File sizes and the report (numbers only) into the repo -----------------------
for name in sorted(os.listdir(out_folder)):
    path = os.path.join(out_folder, name)
    report["files"][name] = {"bytes": os.path.getsize(path), "sha256": sha256_of(path)}
report["total_bytes"] = sum(f["bytes"] for f in report["files"].values())
report["original_tcia_bytes"] = sum(os.path.getsize(os.path.join(source_folder, n))
                                    for n in os.listdir(source_folder))
report["scans"] = scan_records
report["problems"] = problems
report["all_checks_pass"] = not problems
with open(os.path.join(REPORTS, f"{case_id}_prepare_report.json"), "w") as handle:
    json.dump(report, handle, indent=2)

for name, info in report["files"].items():
    print(f"  {name:24s} {info['bytes']:>10,} bytes")
print(f"  total {report['total_bytes']:,} bytes (TCIA originals: {report['original_tcia_bytes']:,})")
if problems:
    print("STOP: checks failed:", *problems, sep="\n  ")
    sys.exit(1)
print(f"{case_id}: all checks pass (nothing flipped or moved; outlines unchanged).")
