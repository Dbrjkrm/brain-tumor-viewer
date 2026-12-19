# =============================================================================
# scripts/15_test_web_checks.py  (Session 15, Half B; Dec 19, 2026)
#
# What this file is for:
#   Prove that the scan check in scripts/prepare_web_case.py (check_scan) does
#   what it claims: it must FAIL on a damaged web copy and PASS on a good one.
#   It makes four scratch copies of case 00477's web T1c, each read back from
#   disk like a real file:
#     - good:          written exactly as prepare_web_case.py writes it;
#     - flipped:       left and right swapped inside the file (header unchanged);
#     - shifted:       every voxel moved by one place (header unchanged);
#     - wrong affine:  the voxels unchanged, but the position information says
#                      left is right.
#   Then it deletes the scratch copies.
#
# How it fits the project:
#   Asked for by Debraj when he approved the changed check (Dec 19, 2026): a
#   check is only trusted after it has been seen to fail on what it guards
#   against. The scratch copies hold scan data, so they are made in
#   C:\BrainTumorData (outside the repo) and removed at the end; only the
#   pass/fail table goes into the repo.
#
# Output: results/web_cases/check_self_test.json
# Run: .\.venv\Scripts\python.exe scripts\15_test_web_checks.py
# =============================================================================

import json
import os
import shutil
import sys
import tempfile

import nibabel as nib
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prepare_web_case as web   # noqa: E402  (the module under test)

CASE_ID = "BraTS2021_00477"
ORIGINAL = os.path.join(web.TCIA_CASES, CASE_ID, f"{CASE_ID}_t1ce.nii.gz")
OUTPUT = os.path.join(web.REPORTS, "check_self_test.json")

# What each damaged copy must trip (at least these checks must fail).
MUST_FAIL = {
    "good": [],
    "flipped_left_right": ["correlation_with_clipped_above_0_999", "brightness_order_kept"],
    "shifted_one_voxel": ["correlation_with_clipped_above_0_999", "brightness_order_kept"],
    "wrong_affine": ["same_position", "same_orientation_codes"],
}

scratch = tempfile.mkdtemp(prefix="btv_check_test_", dir=r"C:\BrainTumorData")
results = {}
try:
    original = nib.load(ORIGINAL)
    values = np.asanyarray(original.dataobj)
    good_path = os.path.join(scratch, "good.nii.gz")
    web.write_scan(values, original, web.top_of(values), good_path)
    good = nib.load(good_path)
    good_values = np.asanyarray(good.dataobj)

    def damaged_copy(name, data, affine):
        """Write a copy with the good file's header but other voxels or affine."""
        path = os.path.join(scratch, f"{name}.nii.gz")
        nib.save(nib.Nifti1Image(data, affine, header=good.header.copy()), path)
        return nib.load(path)

    # Axis 0 runs from the patient's right to left (orientation L, P, S).
    flipped_affine = good.affine.copy()
    flipped_affine[:, 0] *= -1                                  # grid axis 0 now points the other way
    flipped_affine[:3, 3] = good.affine[:3, 3] + good.affine[:3, 0] * (good_values.shape[0] - 1)
    copies = {
        "good": good,
        "flipped_left_right": damaged_copy("flipped", good_values[::-1, :, :].copy(), good.affine),
        "shifted_one_voxel": damaged_copy("shifted", np.roll(good_values, 1, axis=1), good.affine),
        "wrong_affine": damaged_copy("wrong_affine", good_values, flipped_affine),
    }
    all_as_expected = True
    for name, copy in copies.items():
        checks = web.check_scan(original, copy)
        failing = web.failed(checks)
        as_expected = (failing == [] if name == "good"
                       else all(check in failing for check in MUST_FAIL[name]))
        all_as_expected = all_as_expected and as_expected
        results[name] = {"checks_failed": failing, "must_fail": MUST_FAIL[name],
                         "correlation_with_clipped_original": checks.get("correlation_with_clipped_original"),
                         "as_expected": as_expected}
        print(f"{name:20s} failed: {failing or 'nothing'}  ->  {'as expected' if as_expected else 'NOT AS EXPECTED'}")
finally:
    shutil.rmtree(scratch)                       # the scratch copies hold scan data
    print("Scratch copies deleted:", not os.path.exists(scratch))

with open(OUTPUT, "w") as handle:
    json.dump({"case_used": CASE_ID, "results": results, "all_as_expected": all_as_expected,
               "scratch_copies_deleted": not os.path.exists(scratch)}, handle, indent=2)
if not all_as_expected:
    sys.exit(1)
print("The check passes the good copy and fails every damaged copy.")
