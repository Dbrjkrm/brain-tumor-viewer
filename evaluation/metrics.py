# =============================================================================
# evaluation/metrics.py
#
# What this file is for:
#   The scoring code of the project. It turns a label map (the expert-approved
#   reference outline, or the model's prediction) into the three tumor regions,
#   and measures how well two outlines agree.
#
# How it fits the project:
#   Session 8 added the regions and Dice. Session 12 adds HD95, following
#   docs/METRIC_RULES.md. Every score in results/ is computed by this file,
#   on the laptop, from prediction and reference files downloaded from Kaggle.
#   Tests with known answers are in evaluation/test_metrics.py.
#
# Words used below:
#   - voxel: one small cube of the 3D scan (here 1 x 1 x 1 mm).
#   - mask: a 3D grid of True/False, one per voxel: is this voxel in the region?
# =============================================================================

import numpy as np

# The BraTS 2021 label codes (docs/DATA_ACCESS.md 6.5):
#   0 = not tumor, 1 = necrotic core, 2 = edema (swelling), 4 = enhancing tumor.
# The three regions are NESTED, like Russian dolls: ET sits inside TC, which
# sits inside WT. That is why each region is a set of label codes.
REGION_LABELS = {
    "WT": (1, 2, 4),   # whole tumor: everything abnormal
    "TC": (1, 4),      # tumor core: whole tumor minus the edema
    "ET": (4,),        # enhancing tumor: only the part that lights up with contrast dye
}
REGION_NAMES = ("WT", "TC", "ET")


def regions_from_labels(label_map):
    """Turn one label map (numbers 0, 1, 2, 4) into three True/False masks.

    Returns a dictionary such as {"WT": mask, "TC": mask, "ET": mask}.
    Stops with an error if any other number is found, because that would mean
    the file is not coded the BraTS 2021 way (for example label 3 for ET).
    """
    label_map = np.asarray(label_map)
    found = set(np.unique(label_map).tolist())
    unexpected = found - {0, 1, 2, 4}
    if unexpected:
        raise ValueError(f"Unexpected label values {sorted(unexpected)}; expected only 0, 1, 2, 4")
    return {name: np.isin(label_map, REGION_LABELS[name]) for name in REGION_NAMES}


def dice(mask_a, mask_b):
    """Dice score: 2 x (voxels in both) / (voxels in A + voxels in B).

    1.0 means the two outlines are identical; 0.0 means they do not touch.
    If BOTH masks are empty the formula would divide 0 by 0. What to report in
    that case is a rule in docs/METRIC_RULES.md, so this function does not
    decide it: it returns "not a number" (nan) and the caller applies the rule.
    """
    mask_a = np.asarray(mask_a, dtype=bool)
    mask_b = np.asarray(mask_b, dtype=bool)
    if mask_a.shape != mask_b.shape:
        raise ValueError(f"Shapes differ: {mask_a.shape} vs {mask_b.shape}")
    in_both = np.logical_and(mask_a, mask_b).sum()
    total = mask_a.sum() + mask_b.sum()
    if total == 0:
        return float("nan")
    return float(2 * in_both / total)
