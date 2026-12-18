# =============================================================================
# monai_check_template.py  (Session 12)
#
# What this file is for:
#   An independent check of OUR scoring code. On 5 seen cases it computes Dice
#   and HD95 two ways on exactly the same masks:
#     - with our evaluation/metrics.py (pasted in below, word for word), and
#     - with MONAI 1.4.0's own functions (compute_dice and
#       compute_hausdorff_distance with percentile=95, directed=False),
#   and saves both side by side. If they agree, our code does what
#   docs/METRIC_RULES.md says.
#
# How it fits the project:
#   scripts/make_monai_check.py fills in the marked lines and makes the run
#   folder kaggle/12_monai_check/. The run reads the predictions and reference
#   copies saved by the Session 10 run (attached as a "kernel source").
#   Only regions present in BOTH outlines are compared, because MONAI returns
#   infinity or "not a number" for empty regions (our rule for those is a fixed
#   value, tested separately in evaluation/test_metrics.py).
# =============================================================================

import os
import subprocess
import sys

CASE_IDS = __CASE_IDS__                        # FILLED IN BY make_monai_check.py
METRICS_PY_SHA256 = "__METRICS_PY_SHA256__"    # FILLED IN BY make_monai_check.py
METRICS_PY = r'''__METRICS_PY__'''             # FILLED IN BY make_monai_check.py
ENV_PYTHON = "/tmp/env311/bin/python"

# ---- 0. Same Python 3.11 toolbox as the model runs, plus scipy --------------
if os.environ.get("BTV_INSIDE_ENV") != "1":
    def step(command):
        result = subprocess.run(command, capture_output=True, text=True)
        print("$", " ".join(command), "\n", (result.stdout + result.stderr)[-1500:])
        if result.returncode != 0:
            raise SystemExit("Setup step failed")
    step([sys.executable, "-m", "pip", "install", "-q", "uv"])
    step(["uv", "venv", "/tmp/env311", "--python", "3.11"])
    step(["uv", "pip", "install", "--python", ENV_PYTHON, "torch==2.4.0",
          "--index-url", "https://download.pytorch.org/whl/cu121"])
    step(["uv", "pip", "install", "--python", ENV_PYTHON, "monai==1.4.0", "numpy==1.24.4",
          "nibabel==5.2.1", "scipy==1.13.1"])
    this_file = globals().get("__file__") or sys.argv[0]
    raise SystemExit(subprocess.run([ENV_PYTHON, this_file],
                                    env=dict(os.environ, BTV_INSIDE_ENV="1")).returncode)

import glob
import hashlib
import json

import nibabel
import numpy as np
import scipy
import torch
import monai
from monai.metrics import compute_dice, compute_hausdorff_distance

# ---- 1. Load OUR metrics.py exactly as committed -----------------------------
if hashlib.sha256(METRICS_PY.encode("utf-8")).hexdigest() != METRICS_PY_SHA256:
    raise SystemExit("Pasted metrics.py does not match its fingerprint. Stop.")
with open("/tmp/metrics.py", "w") as handle:
    handle.write(METRICS_PY)
sys.path.insert(0, "/tmp")
from metrics import REGION_NAMES, dice, hd95, regions_from_labels

# ---- 2. Compare on each case and region ---------------------------------------
rows = []
for case_id in CASE_IDS:
    found = glob.glob(f"/kaggle/input/**/{case_id}_pred_labels.nii.gz", recursive=True)
    folder = os.path.dirname(found[0])
    prediction_image = nibabel.load(os.path.join(folder, f"{case_id}_pred_labels.nii.gz"))
    reference_image = nibabel.load(os.path.join(folder, f"{case_id}_reference_seg.nii.gz"))
    spacing = tuple(float(z) for z in reference_image.header.get_zooms()[:3])
    predicted = regions_from_labels(np.asarray(prediction_image.dataobj))
    reference = regions_from_labels(np.asarray(reference_image.dataobj))
    for name in REGION_NAMES:
        if not (predicted[name].any() and reference[name].any()):
            rows.append({"case_id": case_id, "region": name, "skipped": "a region is empty"})
            continue
        # MONAI wants tensors shaped (batch, channel, x, y, z).
        p = torch.from_numpy(predicted[name][None, None].astype(np.float32))
        r = torch.from_numpy(reference[name][None, None].astype(np.float32))
        monai_dice = float(compute_dice(p, r, include_background=True)[0, 0])
        monai_hd95 = float(compute_hausdorff_distance(p, r, include_background=True,
                                                      percentile=95, directed=False,
                                                      spacing=spacing)[0, 0])
        ours_dice = dice(predicted[name], reference[name])
        ours_hd95 = hd95(predicted[name], reference[name], spacing)
        rows.append({"case_id": case_id, "region": name, "spacing_mm": spacing,
                     "dice_ours": ours_dice, "dice_monai": monai_dice,
                     "hd95_ours_mm": ours_hd95, "hd95_monai_mm": monai_hd95,
                     "dice_difference": abs(ours_dice - monai_dice),
                     "hd95_difference_mm": abs(ours_hd95 - monai_hd95)})
        print(rows[-1])

compared = [row for row in rows if "skipped" not in row]
result = {"versions": {"monai": monai.__version__, "numpy": np.__version__,
                       "scipy": scipy.__version__, "torch": torch.__version__},
          "metrics_py_sha256": METRICS_PY_SHA256, "cases": CASE_IDS,
          "regions_compared": len(compared),
          "largest_dice_difference": max(row["dice_difference"] for row in compared),
          "largest_hd95_difference_mm": max(row["hd95_difference_mm"] for row in compared),
          "rows": rows}
with open("/kaggle/working/monai_check.json", "w") as handle:
    json.dump(result, handle, indent=2)
print(json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=2))
