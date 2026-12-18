# =============================================================================
# 07_gpu_probe.py  (Session 7, Dec 18, 2026)
#
# What this file is for:
#   The first GPU run of the project. It runs on Kaggle's computers, not on the
#   laptop. It does NOT look at any scan. It only:
#     1. writes down which software versions Kaggle gives us,
#     2. checks that a GPU (graphics card) is really switched on,
#     3. downloads the pretrained model "bundle" (MONAI brats_mri_segmentation)
#        pinned to version 0.5.4, and fingerprints every file in it, so later
#        runs can prove they used exactly the same model.
#
# How it fits the project:
#   PLAN.md Session 7 ("download the model"). The bundle is someone else's
#   pretrained model; we did not train it. The fingerprints and versions printed
#   here go into docs/METHODS_NOTES.md.
#
# How it is run: from the laptop with
#   .\.venv\Scripts\kaggle.exe kernels push -p kaggle\07_gpu_probe
# Everything it writes to /kaggle/working comes back with "kernels output".
# The model weights are kept in /tmp (scratch space that is not saved), so they
# are never downloaded to the laptop or put into Git.
# =============================================================================

import hashlib      # makes SHA-256 fingerprints of files
import json         # reads and writes .json files
import os           # walks through folders
import platform     # tells us the Python version
import shutil       # copies files
import subprocess   # runs command-line programs such as nvidia-smi and pip
import sys

# Everything printed is also saved to this report file, so we get it back.
REPORT_PATH = "/kaggle/working/probe_report.txt"
report_lines = []


def say(text=""):
    """Print a line and also remember it for the report file."""
    print(text)
    report_lines.append(str(text))


def run_command(command):
    """Run a command-line program and return what it printed."""
    result = subprocess.run(command, capture_output=True, text=True)
    return (result.stdout + result.stderr).strip()


# ---- 1. Software versions ---------------------------------------------------
# These matter because MONAI and PyTorch change between versions, and the
# bundle says which versions it was made for.
say("=== Software versions ===")
say("Python: " + platform.python_version())
import numpy
import torch
import nibabel
say("numpy: " + numpy.__version__)
say("torch: " + torch.__version__)
say("nibabel: " + nibabel.__version__)
try:
    import huggingface_hub
    say("huggingface_hub: " + huggingface_hub.__version__)
except ImportError:
    say("huggingface_hub: NOT INSTALLED")
try:
    import monai
    say("monai (preinstalled): " + monai.__version__)
except ImportError:
    say("monai (preinstalled): none")
say()

# ---- 2. Is the GPU really on? -----------------------------------------------
# torch.cuda.is_available() is True only if a working NVIDIA GPU is attached.
say("=== GPU ===")
say("CUDA available to torch: " + str(torch.cuda.is_available()))
if torch.cuda.is_available():
    for index in range(torch.cuda.device_count()):
        properties = torch.cuda.get_device_properties(index)
        say(f"GPU {index}: {properties.name}, {properties.total_memory / 1024**3:.1f} GB memory")
say(run_command(["nvidia-smi"]))
say()

# ---- 3. What would installing the bundle's MONAI version change? ------------
# The bundle (v0.5.4) says it was made for MONAI 1.4.0. MONAI 1.4.0 asks for
# numpy older than 2.0. "--dry-run" only reports what pip WOULD do; it changes
# nothing. We decide how to install MONAI after reading this.
say("=== pip dry run: monai==1.4.0 ===")
say(run_command([sys.executable, "-m", "pip", "install", "--dry-run", "monai==1.4.0"]))
say()

# ---- 4. What data is attached? (top levels only) ----------------------------
say("=== /kaggle/input (first 3 levels) ===")
for folder, subfolders, files in os.walk("/kaggle/input"):
    depth = folder.count(os.sep) - "/kaggle/input".count(os.sep)
    if depth <= 3:
        say(folder + "  files: " + ", ".join(sorted(files)[:5]))
say()

# ---- 5. Download the bundle, pinned to v0.5.4 -------------------------------
# Source: MONAI's official Hugging Face repository MONAI/brats_mri_segmentation.
# A "commit" is one saved version of that repository. This commit is the one
# whose message is "Upload brats_mri_segmentation version 0.5.4" (Jun 30, 2025).
# Pinning the commit means we always get these exact files, even after 0.5.5.
BUNDLE_REPO = "MONAI/brats_mri_segmentation"
BUNDLE_COMMIT = "370f7f9d062745fbac445e7fe6d6616d35df04ec"
BUNDLE_FOLDER = "/tmp/brats_mri_segmentation"   # scratch space, not saved

say("=== Bundle download ===")
from huggingface_hub import snapshot_download
snapshot_download(repo_id=BUNDLE_REPO, revision=BUNDLE_COMMIT, local_dir=BUNDLE_FOLDER)

# Fingerprint every file in the bundle.
fingerprints = {}
for folder, subfolders, files in os.walk(BUNDLE_FOLDER):
    if ".cache" in folder:
        continue                      # skip the download tool's own bookkeeping
    for name in sorted(files):
        path = os.path.join(folder, name)
        relative = os.path.relpath(path, BUNDLE_FOLDER).replace(os.sep, "/")
        with open(path, "rb") as handle:
            digest = hashlib.sha256(handle.read()).hexdigest()
        fingerprints[relative] = {"bytes": os.path.getsize(path), "sha256": digest}
        say(f"{relative}  {os.path.getsize(path):,} bytes  sha256 {digest}")

# Read the version written inside the bundle itself, as a second check.
with open(BUNDLE_FOLDER + "/configs/metadata.json") as handle:
    metadata = json.load(handle)
say()
say("Bundle version from its own metadata.json: " + metadata["version"])
say("MONAI version the bundle asks for: " + metadata["monai_version"])
say("Input channels: " + json.dumps(metadata["network_data_format"]["inputs"]["image"]["channel_def"]))
say("Output channels: " + json.dumps(metadata["network_data_format"]["outputs"]["pred"]["channel_def"]))

# ---- 6. Save the small text files we want back on the laptop ----------------
# Only text (settings files and the README). The weights (models/*.pt) stay here.
os.makedirs("/kaggle/working/bundle_text", exist_ok=True)
for relative in fingerprints:
    if relative.endswith(".json") or relative.endswith(".md") or relative.endswith(".yaml"):
        target = "/kaggle/working/bundle_text/" + relative.replace("/", "__")
        shutil.copy(os.path.join(BUNDLE_FOLDER, relative), target)

with open("/kaggle/working/bundle_fingerprints.json", "w") as handle:
    json.dump({"repo": BUNDLE_REPO, "commit": BUNDLE_COMMIT, "files": fingerprints}, handle, indent=2)

with open(REPORT_PATH, "w") as handle:
    handle.write("\n".join(report_lines) + "\n")
say("Done.")
