# =============================================================================
# run_cases_template.py  (written Dec 18, 2026, for Sessions 10 and 12)
#
# What this file is for:
#   The batch version of kaggle/07_one_case/07_one_case.py. It runs the
#   pretrained model (MONAI brats_mri_segmentation v0.5.4; we did not train it)
#   on every case in ONE frozen case list, on Kaggle's GPU, and saves for each
#   case: the prediction (two formats), a copy of the expert-approved reference
#   outline, and a small JSON record (time, GPU memory, label check).
#   Scores are NOT computed here: they are computed on the laptop by
#   evaluation/metrics.py, so every number in results/ comes from repo code.
#
# How it fits the project:
#   This is a TEMPLATE. scripts/make_kaggle_run.py copies it into a run folder
#   (for example kaggle/10_seen_sanity/) and fills in the lines marked
#   "FILLED IN BY make_kaggle_run.py": the run's name, the frozen case list
#   pasted in word for word, and that list's SHA-256 fingerprint as recorded in
#   docs/METHODS_NOTES.md. The run stops at once if the pasted list does not
#   match the fingerprint, so it can only ever run on the frozen list.
#
# Safety features:
#   - Each case is saved the moment it finishes. If a run is cut off, the next
#     run can be given the old run's output (as a Kaggle "kernel source") and it
#     skips every case that already has its record file.
#   - Every reference outline's label values are checked (open item U14:
#     only 0, 1, 2 and 4 are allowed; 3 would mean the altered 2023 release).
#   - The weights' fingerprint is checked against the one recorded in Session 7.
# =============================================================================

import os
import subprocess
import sys

# ---- Settings FILLED IN BY make_kaggle_run.py --------------------------------
RUN_NAME = "10_seen_sanity"
CASE_LIST_SHA256 = "1f32ab7a63811c4217480636a15fa5d33080fa89e78b705937466681bbd0ad82"
SWAP_TEST_CASES = ['BraTS2021_00106', 'BraTS2021_00107', 'BraTS2021_00116']
CASE_LIST_CSV = """case_id,patient_id,status,source
BraTS2021_00106,BraTS-GLI-00106,seen_2018,TCGA-GBM
BraTS2021_00107,BraTS-GLI-00107,seen_2018,TCGA-GBM
BraTS2021_00116,BraTS-GLI-00116,seen_2018,TCGA-GBM
BraTS2021_00130,BraTS-GLI-00130,seen_2018,TCGA-GBM
BraTS2021_00151,BraTS-GLI-00151,seen_2018,TCGA-GBM
BraTS2021_00227,BraTS-GLI-00227,seen_2018,UPENN-GBM
BraTS2021_00290,BraTS-GLI-00290,seen_2018,UPENN-GBM
BraTS2021_01007,BraTS-GLI-01007,seen_2018,TCGA-GBM
BraTS2021_01205,BraTS-GLI-01205,seen_2018,UPENN-GBM
BraTS2021_01208,BraTS-GLI-01208,seen_2018,UPENN-GBM
BraTS2021_01231,BraTS-GLI-01231,seen_2018,UPENN-GBM
BraTS2021_01257,BraTS-GLI-01257,seen_2018,UPENN-GBM
BraTS2021_01426,BraTS-GLI-01426,seen_2018,Collection 4
BraTS2021_01439,BraTS-GLI-01439,seen_2018,Collection 4
BraTS2021_01458,BraTS-GLI-01458,seen_2018,TCGA-GBM
BraTS2021_01480,BraTS-GLI-01480,seen_2018,TCGA-LGG
BraTS2021_01482,BraTS-GLI-01482,seen_2018,TCGA-LGG
BraTS2021_01498,BraTS-GLI-01498,seen_2018,TCGA-LGG
BraTS2021_01499,BraTS-GLI-01499,seen_2018,TCGA-LGG
BraTS2021_01522,BraTS-GLI-01522,seen_2018,TCGA-LGG
"""
# ------------------------------------------------------------------------------

ENV_PYTHON = "/tmp/env311/bin/python"
BUNDLE = "/tmp/brats_mri_segmentation"
BUNDLE_COMMIT = "370f7f9d062745fbac445e7fe6d6616d35df04ec"   # v0.5.4
EXPECTED_WEIGHTS_SHA256 = "860ccb3f1c21c99d0410ad8a1ac4ef6b8fab60cec0a503b0ba42675741a750ae"

# ---- 0. Build the bundle's exact software, then re-run inside it -------------
# Same as Session 7 (docs/METHODS_NOTES.md 4.2): a Python 3.11 toolbox with
# MONAI 1.4.0, PyTorch 2.4.0, numpy 1.24.4, nibabel 5.2.1, pytorch-ignite 0.4.11.
if os.environ.get("BTV_INSIDE_ENV") != "1":
    def step(command):
        """Run one setup command, show its last lines, stop if it failed."""
        result = subprocess.run(command, capture_output=True, text=True)
        print("$", " ".join(command), "\n", (result.stdout + result.stderr)[-1500:])
        if result.returncode != 0:
            raise SystemExit("Setup step failed: " + " ".join(command))

    step([sys.executable, "-m", "pip", "install", "-q", "uv"])
    step(["uv", "venv", "/tmp/env311", "--python", "3.11"])
    step(["uv", "pip", "install", "--python", ENV_PYTHON, "torch==2.4.0",
          "--index-url", "https://download.pytorch.org/whl/cu121"])
    step(["uv", "pip", "install", "--python", ENV_PYTHON, "monai==1.4.0",
          "numpy==1.24.4", "nibabel==5.2.1", "pytorch-ignite==0.4.11"])
    from huggingface_hub import snapshot_download
    snapshot_download(repo_id="MONAI/brats_mri_segmentation", revision=BUNDLE_COMMIT,
                      local_dir=BUNDLE)
    this_file = globals().get("__file__") or sys.argv[0]
    result = subprocess.run([ENV_PYTHON, this_file], env=dict(os.environ, BTV_INSIDE_ENV="1"))
    raise SystemExit(result.returncode)

# ---- From here on, we are inside the Python 3.11 toolbox ---------------------
import csv
import glob
import hashlib
import io
import json
import shutil
import tarfile
import time

import nibabel
import numpy as np
import torch
import monai
from monai.inferers import SlidingWindowInferer
from monai.networks.nets import SegResNet
from monai.transforms import Compose, LoadImaged, NormalizeIntensityd

WORK = "/kaggle/working"
OUT = os.path.join(WORK, RUN_NAME)        # everything we keep goes in here
SCRATCH = "/tmp/btv_cases"                # unpacked scans; wiped after the run
os.makedirs(OUT, exist_ok=True)

# ---- 1. Check the pasted case list is the frozen one -------------------------
# The fingerprint is computed from the list's exact text. One changed character
# gives a completely different fingerprint.
actual = hashlib.sha256(CASE_LIST_CSV.encode("utf-8")).hexdigest()
if actual != CASE_LIST_SHA256:
    raise SystemExit(f"Case list fingerprint {actual} does not match the frozen one "
                     f"{CASE_LIST_SHA256}. Stopping: the list must not be edited.")
case_ids = [row["case_id"] for row in csv.DictReader(io.StringIO(CASE_LIST_CSV))]
print(f"{RUN_NAME}: {len(case_ids)} cases; case list fingerprint OK")

# ---- 2. Resume: which cases are already done? --------------------------------
# A case is done when its record file <case>_record.json exists, either in this
# run's folder or in an earlier run's output attached under /kaggle/input.
done = set()
for record_path in glob.glob(f"/kaggle/input/**/{RUN_NAME}/*_record.json", recursive=True):
    case_folder = os.path.dirname(record_path)
    case_id = os.path.basename(record_path)[:15]
    for path in glob.glob(os.path.join(case_folder, case_id + "_*")):
        shutil.copy(path, OUT)            # carry the earlier result forward
    done.add(case_id)
for record_path in glob.glob(os.path.join(OUT, "*_record.json")):
    done.add(os.path.basename(record_path)[:15])
to_run = [case_id for case_id in case_ids if case_id not in done]
print(f"Already done: {len(done)}; to run now: {len(to_run)}")

# ---- 3. Unpack the needed cases in ONE pass over the 13 GB archive -----------
archive_path = None
for folder, subfolders, files in os.walk("/kaggle/input"):
    if "BraTS2021_Training_Data.tar" in files:
        archive_path = os.path.join(folder, "BraTS2021_Training_Data.tar")
wanted = set(to_run)
start = time.time()
with tarfile.open(archive_path) as archive:
    for member in archive:
        name = os.path.basename(member.name)
        if member.isfile() and name[:15] in wanted:
            member.name = name
            archive.extract(member, os.path.join(SCRATCH, name[:15]), filter="data")
print(f"Unpacked {len(wanted)} cases in {time.time() - start:.0f} s")

# ---- 4. Load the model once ---------------------------------------------------
with open(BUNDLE + "/models/model.pt", "rb") as handle:
    weights_sha256 = hashlib.sha256(handle.read()).hexdigest()
if weights_sha256 != EXPECTED_WEIGHTS_SHA256:
    raise SystemExit("Model weights fingerprint changed: stopping.")
device = torch.device("cuda:0")
network = SegResNet(blocks_down=[1, 2, 2, 4], blocks_up=[1, 1, 1], init_filters=16,
                    in_channels=4, out_channels=3, dropout_prob=0.2).to(device)
checkpoint = torch.load(BUNDLE + "/models/model.pt", map_location=device)
if "model" in checkpoint:
    checkpoint = checkpoint["model"]
network.load_state_dict(checkpoint)
network.eval()
inferer = SlidingWindowInferer(roi_size=[240, 240, 160], sw_batch_size=1, overlap=0.5)
preprocess = Compose([LoadImaged(keys="image", image_only=False),
                      NormalizeIntensityd(keys="image", nonzero=True, channel_wise=True)])

CORRECT_ORDER = ["t1ce", "t1", "t2", "flair"]   # T1c, T1, T2, FLAIR (metadata.json)
WRONG_ORDER = ["flair", "t2", "t1", "t1ce"]     # reversed: the channel-swap test


def predict(case_id, order):
    """Run the model on one case with the scans stacked in the given order.

    Returns the 3 thresholded channels (TC, WT, ET) as a (3, x, y, z) uint8 grid,
    plus the time taken and the peak GPU memory. Same steps as inference.json.
    """
    files = [os.path.join(SCRATCH, case_id, f"{case_id}_{kind}.nii.gz") for kind in order]
    image = preprocess({"image": files})["image"]
    torch.cuda.reset_peak_memory_stats()
    torch.cuda.synchronize()
    began = time.time()
    with torch.no_grad(), torch.autocast("cuda"):
        raw_scores = inferer(image.unsqueeze(0).to(device), network)
    torch.cuda.synchronize()
    seconds = time.time() - began
    channels = (torch.sigmoid(raw_scores.float())[0].cpu().numpy() > 0.5).astype(np.uint8)
    return channels, seconds, torch.cuda.max_memory_allocated() / 1024**2


def save_prediction(channels, like_image, path_stem):
    """Save the 3 channels as a 4D file and as a 1/2/4 label map (bundle's rule:
    ET wins, then TC, then WT), with the input scan's position information."""
    header = like_image.header.copy()
    header.set_data_dtype(np.uint8)
    label_map = np.zeros(channels.shape[1:], dtype=np.uint8)
    label_map[channels[1] > 0] = 2
    label_map[channels[0] > 0] = 1
    label_map[channels[2] > 0] = 4
    nibabel.save(nibabel.Nifti1Image(label_map, like_image.affine, header),
                 path_stem + "_pred_labels.nii.gz")
    nibabel.save(nibabel.Nifti1Image(np.moveaxis(channels, 0, -1), like_image.affine, header),
                 path_stem + "_pred_channels_TC_WT_ET.nii.gz")


# ---- 5. Run every case that is not done yet ----------------------------------
for number, case_id in enumerate(to_run, start=1):
    record = {"case_id": case_id, "run_name": RUN_NAME}
    case_folder = os.path.join(SCRATCH, case_id)
    reference_path = os.path.join(case_folder, f"{case_id}_seg.nii.gz")

    # U14: label values of the reference outline.
    reference = np.asarray(nibabel.load(reference_path).dataobj)
    values, counts = np.unique(reference, return_counts=True)
    record["reference_label_counts"] = {int(v): int(c) for v, c in zip(values, counts)}
    record["reference_labels_ok"] = set(int(v) for v in values) <= {0, 1, 2, 4}

    t1ce_image = nibabel.load(os.path.join(case_folder, f"{case_id}_t1ce.nii.gz"))
    record["shape"] = list(t1ce_image.shape)
    record["orientation_codes"] = "".join(nibabel.aff2axcodes(t1ce_image.affine))

    channels, seconds, memory_mb = predict(case_id, CORRECT_ORDER)
    record["inference_seconds"] = round(seconds, 3)
    record["gpu_peak_memory_mb"] = round(memory_mb, 1)
    save_prediction(channels, t1ce_image, os.path.join(OUT, case_id))
    shutil.copy(reference_path, os.path.join(OUT, f"{case_id}_reference_seg.nii.gz"))

    if case_id in SWAP_TEST_CASES:
        swapped, _, _ = predict(case_id, WRONG_ORDER)
        save_prediction(swapped, t1ce_image, os.path.join(OUT, case_id + "_SWAPPED"))
        record["swap_test_order"] = WRONG_ORDER

    # The record file is written LAST: its presence means "this case is done".
    with open(os.path.join(OUT, f"{case_id}_record.json"), "w") as handle:
        json.dump(record, handle, indent=2)
    print(f"[{number}/{len(to_run)}] {case_id} done in {seconds:.2f} s, "
          f"labels ok: {record['reference_labels_ok']}")
    shutil.rmtree(case_folder)            # free scratch space

# ---- 6. Summary of the run ----------------------------------------------------
records = [json.load(open(path)) for path in sorted(glob.glob(os.path.join(OUT, "*_record.json")))]
summary = {
    "run_name": RUN_NAME, "case_list_sha256": CASE_LIST_SHA256,
    "cases_in_list": len(case_ids), "cases_with_records": len(records),
    "missing_cases": sorted(set(case_ids) - {r["case_id"] for r in records}),
    "cases_with_unexpected_labels": [r["case_id"] for r in records if not r["reference_labels_ok"]],
    "bundle_commit": BUNDLE_COMMIT, "weights_sha256": weights_sha256,
    "gpu_name": torch.cuda.get_device_name(0),
    "versions": {"python": sys.version.split()[0], "numpy": np.__version__,
                 "torch": torch.__version__, "monai": monai.__version__,
                 "nibabel": nibabel.__version__},
}
with open(os.path.join(OUT, "run_summary.json"), "w") as handle:
    json.dump(summary, handle, indent=2)
print(json.dumps(summary, indent=2))
