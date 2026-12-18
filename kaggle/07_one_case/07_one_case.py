# =============================================================================
# 07_one_case.py  (Session 7, Dec 18, 2026)
#
# What this file is for:
#   Run the pretrained model on ONE case, on Kaggle's GPU, and check that we are
#   feeding it the right things in the right order. The case is
#   BraTS2021_00106, the first case in data_lists/seen_sanity.csv. It is a case
#   the model SAW during its training (BraTS 2018), so any score from it is
#   optimistic and is never the real result. No locked-test case is touched
#   (PLAN.md catch-up rules).
#
# How it fits the project:
#   PLAN.md Session 7: run the model on one case, record the time and GPU memory,
#   and confirm the channel orders (input T1c, T1, T2, FLAIR; output TC, WT, ET).
#   It also saves the prediction with the same position information (the
#   "affine" and header) as the input scan, which Session 8 asks for.
#
# Two ways of running the same model, compared at the end:
#   A. "Our code": the steps of the bundle's configs/inference.json written out
#      one by one in plain Python, so each step can be read and explained.
#   B. "The bundle's own pipeline": MONAI runs configs/inference.json itself.
#   If A and B give (almost) the same prediction, our code is a faithful copy.
#   They may differ in a handful of voxels: the bundle's README says results are
#   not perfectly repeatable on a GPU ("non-deterministic").
#
# The model is MONAI's brats_mri_segmentation, bundle v0.5.4, pretrained by the
# MONAI team. We did not train it. It outlines (segments) tumor regions; it does
# not detect or diagnose anything.
# =============================================================================

import os
import subprocess
import sys

# ---- 0. Build the exact software the bundle was made for --------------------
# The bundle's metadata.json says it was made with MONAI 1.4.0, PyTorch 2.4.0,
# numpy 1.24.4, nibabel 5.2.1 and pytorch-ignite 0.4.11. Kaggle's own Python
# (3.13, numpy 2.1) cannot run that set: numpy 1.24.4 only exists for Python up
# to 3.11. So this part builds a separate Python 3.11 "environment" (a private
# toolbox) with exactly those versions, then runs the rest of this file inside
# it. "uv" is a fast installer that can also fetch Python 3.11 itself.
# This part runs first, in Kaggle's own Python; the flag BTV_INSIDE_ENV tells
# the second run that it is already inside the toolbox.
ENV_PYTHON = "/tmp/env311/bin/python"
BUNDLE = "/tmp/brats_mri_segmentation"
BUNDLE_COMMIT = "370f7f9d062745fbac445e7fe6d6616d35df04ec"   # v0.5.4

if os.environ.get("BTV_INSIDE_ENV") != "1":
    def step(command):
        """Run one setup command, show its last lines, stop if it failed."""
        result = subprocess.run(command, capture_output=True, text=True)
        print("$", " ".join(command), "\n", (result.stdout + result.stderr)[-1500:])
        if result.returncode != 0:
            raise SystemExit("Setup step failed: " + " ".join(command))

    step([sys.executable, "-m", "pip", "install", "-q", "uv"])
    step(["uv", "venv", "/tmp/env311", "--python", "3.11"])
    # PyTorch 2.4.0 built for CUDA 12.1 (it runs on Kaggle's newer GPU driver).
    step(["uv", "pip", "install", "--python", ENV_PYTHON, "torch==2.4.0",
          "--index-url", "https://download.pytorch.org/whl/cu121"])
    step(["uv", "pip", "install", "--python", ENV_PYTHON, "monai==1.4.0",
          "numpy==1.24.4", "nibabel==5.2.1", "pytorch-ignite==0.4.11"])

    # Download the bundle, pinned to the v0.5.4 commit, with Kaggle's own Python.
    from huggingface_hub import snapshot_download
    snapshot_download(repo_id="MONAI/brats_mri_segmentation", revision=BUNDLE_COMMIT,
                      local_dir=BUNDLE)

    # Run this same file again, inside the new toolbox.
    this_file = globals().get("__file__") or sys.argv[0]
    if not (this_file and this_file.endswith(".py") and os.path.exists(this_file)):
        raise SystemExit("Cannot find this script's own file to re-run it: " + repr(this_file))
    result = subprocess.run([ENV_PYTHON, this_file],
                            env=dict(os.environ, BTV_INSIDE_ENV="1"))
    raise SystemExit(result.returncode)

# ---- From here on, we are inside the Python 3.11 toolbox --------------------
import hashlib
import json
import os
import tarfile
import time

import nibabel
import numpy as np
import torch
import monai
from monai.networks.nets import SegResNet
from monai.inferers import SlidingWindowInferer
from monai.transforms import LoadImaged, NormalizeIntensityd, Compose

CASE_ID = "BraTS2021_00106"
WORK = "/kaggle/working"            # saved and downloadable after the run
SCRATCH = "/tmp/btv"                # wiped when the run ends; scans live here
report = {"case_id": CASE_ID}

print("Versions: python", sys.version.split()[0], "| numpy", np.__version__,
      "| torch", torch.__version__, "| monai", monai.__version__,
      "| nibabel", nibabel.__version__)
report["versions"] = {"python": sys.version.split()[0], "numpy": np.__version__,
                      "torch": torch.__version__, "monai": monai.__version__,
                      "nibabel": nibabel.__version__}

# ---- 1. Check the bundle's weights ------------------------------------------
# The bundle was downloaded in step 0. We fingerprint the weights and compare
# with the probe run's record, so we know it is the same model.
with open(BUNDLE + "/models/model.pt", "rb") as handle:
    report["model_pt_sha256"] = hashlib.sha256(handle.read()).hexdigest()
with open(BUNDLE + "/configs/metadata.json") as handle:
    report["bundle_version"] = json.load(handle)["version"]
print("Bundle version:", report["bundle_version"], "| model.pt sha256:", report["model_pt_sha256"])

# ---- 2. Take this one case out of the big archive ---------------------------
# The Kaggle copy packs all 1,251 cases into one 13 GB .tar "box". We walk
# through its packing list once and unpack only this case's five files.
archive_path = None
for folder, subfolders, files in os.walk("/kaggle/input"):
    if "BraTS2021_Training_Data.tar" in files:
        archive_path = os.path.join(folder, "BraTS2021_Training_Data.tar")
print("Archive:", archive_path)

case_folder = os.path.join(SCRATCH, CASE_ID)
os.makedirs(case_folder, exist_ok=True)
with tarfile.open(archive_path) as archive:
    for member in archive:
        if member.isfile() and os.path.basename(member.name).startswith(CASE_ID + "_"):
            member.name = os.path.basename(member.name)      # drop the folder part
            archive.extract(member, case_folder, filter="data")
print("Unpacked:", sorted(os.listdir(case_folder)))


def scan_path(kind):
    """Full path of one of the case's files, e.g. kind='t1ce'."""
    return os.path.join(case_folder, f"{CASE_ID}_{kind}.nii.gz")


# ---- 3. The reference outline: check its label values (open item U14) -------
# The 2021 release codes the expert-approved reference outline as
# 0 = not tumor, 1 = necrotic core, 2 = edema, 4 = enhancing tumor. A 3 would
# mean this is the altered 2023 version of the data.
reference_image = nibabel.load(scan_path("seg"))
reference = np.asarray(reference_image.dataobj)
values, counts = np.unique(reference, return_counts=True)
report["reference_label_counts"] = {int(v): int(c) for v, c in zip(values, counts)}
report["reference_labels_ok"] = set(int(v) for v in values) <= {0, 1, 2, 4}
print("Reference label values and voxel counts:", report["reference_label_counts"])

# ---- 4. Our code (A): the steps of inference.json, one by one ---------------
# 4a. Load the four scans IN THE ORDER THE MODEL EXPECTS: T1c, T1, T2, FLAIR.
#     (metadata.json: channel 0 = T1c, 1 = T1, 2 = T2, 3 = FLAIR.)
#     Kaggle's file names: t1ce = T1c (T1 after contrast dye), t1, t2, flair.
INPUT_ORDER = ["t1ce", "t1", "t2", "flair"]
report["input_order_files"] = INPUT_ORDER
preprocess = Compose([
    # LoadImaged stacks the 4 files into one 4-channel grid: shape (4, 240, 240, 155).
    LoadImaged(keys="image", image_only=False),
    # NormalizeIntensityd: for each channel separately, take the brain voxels
    # (nonzero ones), subtract their mean and divide by their standard deviation.
    # Background stays 0. Same settings as inference.json.
    NormalizeIntensityd(keys="image", nonzero=True, channel_wise=True),
])
data = preprocess({"image": [scan_path(kind) for kind in INPUT_ORDER]})
image = data["image"]
print("Input grid shape (channels, x, y, z):", tuple(image.shape))
report["input_shape"] = list(image.shape)

# 4b. Build the network exactly as inference.json describes it, and load the
#     pretrained weights.
device = torch.device("cuda:0")
network = SegResNet(blocks_down=[1, 2, 2, 4], blocks_up=[1, 1, 1], init_filters=16,
                    in_channels=4, out_channels=3, dropout_prob=0.2).to(device)
checkpoint = torch.load(BUNDLE + "/models/model.pt", map_location=device)
# The weights file may hold the network's numbers directly, or inside a
# {"model": ...} wrapper; the bundle's own loader accepts both, so we do too.
if "model" in checkpoint:
    checkpoint = checkpoint["model"]
network.load_state_dict(checkpoint)   # strict: every weight must fit exactly
network.eval()   # "evaluation mode": switches off dropout, which is only for training

# 4c. Sliding window: the model looks at a 240 x 240 x 160 box at a time.
#     The scan is only 155 deep, so the box is padded; overlap 0.5 as in the config.
inferer = SlidingWindowInferer(roi_size=[240, 240, 160], sw_batch_size=1, overlap=0.5)

torch.cuda.reset_peak_memory_stats()
torch.cuda.synchronize()
start = time.time()
with torch.no_grad(), torch.autocast("cuda"):        # "amp": true in inference.json
    raw_scores = inferer(image.unsqueeze(0).to(device), network)   # (1, 3, 240, 240, 155)
torch.cuda.synchronize()
report["inference_seconds"] = round(time.time() - start, 2)
report["gpu_peak_memory_mb"] = round(torch.cuda.max_memory_allocated() / 1024**2, 1)
report["gpu_name"] = torch.cuda.get_device_name(0)
print("Inference time (s):", report["inference_seconds"],
      "| peak GPU memory (MB):", report["gpu_peak_memory_mb"])

# 4d. Sigmoid turns each raw score into a number between 0 and 1; a voxel is
#     marked when that number is above 0.5 (the threshold in inference.json).
probabilities = torch.sigmoid(raw_scores.float())[0].cpu().numpy()   # (3, 240, 240, 155)
channels = (probabilities > 0.5).astype(np.uint8)
print("Output shape (channels, x, y, z):", channels.shape)
report["output_shape"] = list(channels.shape)

# ---- 5. Which output channel is which region? -------------------------------
# metadata.json says channel 0 = tumor core (TC), 1 = whole tumor (WT),
# 2 = enhancing tumor (ET). We check that against the reference outline: each
# channel should overlap best with the region of the same name. The overlap
# score used here is Dice (Session 8 writes and tests our own Dice function;
# this is only a quick check of the channel order).
reference_regions = {
    "WT": np.isin(reference, [1, 2, 4]),   # whole tumor = labels 1, 2 and 4
    "TC": np.isin(reference, [1, 4]),      # tumor core = labels 1 and 4
    "ET": reference == 4,                  # enhancing tumor = label 4
}


def quick_dice(a, b):
    """2 x overlap / (size of a + size of b). 1 = identical, 0 = no overlap."""
    total = a.sum() + b.sum()
    return float(2 * np.logical_and(a, b).sum() / total) if total > 0 else float("nan")


overlap_table = {}
for channel_index in range(3):
    row = {}
    for region_name, region in reference_regions.items():
        row[region_name] = round(quick_dice(channels[channel_index] > 0, region), 4)
    overlap_table[f"channel_{channel_index}"] = row
    print(f"Channel {channel_index} voxels: {int(channels[channel_index].sum()):,} | overlap with",
          row)
report["channel_vs_reference_overlap"] = overlap_table
report["channel_voxel_counts"] = [int(channels[i].sum()) for i in range(3)]

# ---- 6. Save the prediction with the input's position information -----------
# The "affine" is the part of a NIfTI file that says where each voxel sits in
# the patient (which way is left, front, up). We copy it, and the header, from
# the input scan, so the prediction lines up exactly with the scan.
# Two files: the 3 raw channels (TC, WT, ET) as a 4D file, and a label map in
# the same 1/2/4 coding as the reference, made with the bundle's own rule
# (ET wins, then TC, then WT).
t1ce_image = nibabel.load(scan_path("t1ce"))
label_map = np.zeros(channels.shape[1:], dtype=np.uint8)
label_map[channels[1] > 0] = 2
label_map[channels[0] > 0] = 1
label_map[channels[2] > 0] = 4

prediction_folder = os.path.join(WORK, "predictions")
os.makedirs(prediction_folder, exist_ok=True)
header = t1ce_image.header.copy()
header.set_data_dtype(np.uint8)
nibabel.save(nibabel.Nifti1Image(label_map, t1ce_image.affine, header),
             os.path.join(prediction_folder, f"{CASE_ID}_pred_labels.nii.gz"))
channels_xyz_c = np.moveaxis(channels, 0, -1)          # NIfTI stores channels last
nibabel.save(nibabel.Nifti1Image(channels_xyz_c, t1ce_image.affine, header),
             os.path.join(prediction_folder, f"{CASE_ID}_pred_channels_TC_WT_ET.nii.gz"))

# Check the saved file really has the same position information as the input.
saved = nibabel.load(os.path.join(prediction_folder, f"{CASE_ID}_pred_labels.nii.gz"))
report["saved_affine_matches_input"] = bool(np.allclose(saved.affine, t1ce_image.affine))
report["orientation_codes_input"] = "".join(nibabel.aff2axcodes(t1ce_image.affine))
report["orientation_codes_saved"] = "".join(nibabel.aff2axcodes(saved.affine))
print("Saved affine matches input:", report["saved_affine_matches_input"],
      "| orientation", report["orientation_codes_input"], "->", report["orientation_codes_saved"])

# ---- 7. The bundle's own pipeline (B), on the same case ---------------------
# We hand MONAI a one-line case list and let it run configs/inference.json
# untouched (only the folders are pointed at our files). Its output is a label
# map in the 1/2/4 coding, like ours.
datalist_path = os.path.join(SCRATCH, "datalist.json")
with open(datalist_path, "w") as handle:
    json.dump({"testing": [{"image": [scan_path(kind) for kind in INPUT_ORDER]}]}, handle)
bundle_output = os.path.join(SCRATCH, "bundle_eval")
# monai.bundle.run is the same runner as the "python -m monai.bundle run"
# command, called from Python (the command form needs an extra package, "fire").
# It runs in a separate Python process so it cannot share anything with part A.
runner_code = (
    "import monai.bundle\n"
    f"monai.bundle.run(config_file={BUNDLE + '/configs/inference.json'!r}, "
    f"bundle_root={BUNDLE!r}, data_list_file_path={datalist_path!r}, "
    f"dataset_dir={case_folder!r}, output_dir={bundle_output!r})\n"
)
result = subprocess.run([sys.executable, "-c", runner_code], capture_output=True, text=True)
print(result.stdout[-1500:], result.stderr[-3000:])
bundle_files = [os.path.join(folder, name) for folder, _, names in os.walk(bundle_output)
                for name in names if name.endswith(".nii.gz")]
print("Bundle pipeline wrote:", bundle_files)
if len(bundle_files) == 1:
    bundle_map = np.asarray(nibabel.load(bundle_files[0]).dataobj).astype(np.uint8)
    bundle_map = np.squeeze(bundle_map)
    report["bundle_output_shape"] = list(bundle_map.shape)
    if bundle_map.shape == label_map.shape:
        differing = int((bundle_map != label_map).sum())
        report["voxels_differing_ours_vs_bundle"] = differing
        report["fraction_differing_ours_vs_bundle"] = differing / label_map.size
        print("Voxels where our code and the bundle disagree:", differing, "of", label_map.size)
else:
    report["bundle_pipeline_problem"] = result.stderr[-3000:]

# ---- 8. Write the report ----------------------------------------------------
with open(os.path.join(WORK, "07_one_case_report.json"), "w") as handle:
    json.dump(report, handle, indent=2)
print(json.dumps(report, indent=2))
