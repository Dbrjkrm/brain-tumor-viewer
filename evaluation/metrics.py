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


# -----------------------------------------------------------------------------
# HD95 (Session 12), following docs/METRIC_RULES.md section 3.
# -----------------------------------------------------------------------------
from scipy import ndimage

# The penalty for a miss or a false alarm (METRIC_RULES.md section 4): the
# diagonal of the 240 x 240 x 155 mm scan box, the largest distance possible.
HD95_PENALTY_MM = float(np.sqrt(240**2 + 240**2 + 155**2))


def edge_voxels(mask):
    """The voxels of a region that touch the outside on at least one face.

    "Shrink" the region by one voxel (binary erosion with face-touching
    neighbours only) and keep what was removed. Voxels outside the grid count
    as outside the region (border_value=0).
    """
    mask = np.asarray(mask, dtype=bool)
    face_neighbours = ndimage.generate_binary_structure(mask.ndim, 1)
    shrunk = ndimage.binary_erosion(mask, structure=face_neighbours, border_value=0)
    return mask & ~shrunk


def directed_edge_distances(edges_from, edges_to, spacing):
    """For every edge voxel of edges_from: the distance in mm to the nearest
    edge voxel of edges_to.

    distance_transform_edt gives every voxel its straight-line distance to the
    nearest False voxel; giving it "not edges_to" makes that the distance to the
    nearest edge voxel of edges_to. "sampling" is the voxel size in mm per axis.
    """
    distance_map = ndimage.distance_transform_edt(~edges_to, sampling=spacing)
    return distance_map[edges_from]


def hd95(mask_a, mask_b, spacing):
    """Symmetric 95th-percentile Hausdorff distance in mm between two regions.

    Both regions must be non-empty (the empty cases are handled by
    score_region, following METRIC_RULES.md section 4).
    """
    edges_a, edges_b = edge_voxels(mask_a), edge_voxels(mask_b)
    if not edges_a.any() or not edges_b.any():
        raise ValueError("hd95 needs two non-empty regions")
    a_to_b = np.percentile(directed_edge_distances(edges_a, edges_b, spacing), 95)
    b_to_a = np.percentile(directed_edge_distances(edges_b, edges_a, spacing), 95)
    return float(max(a_to_b, b_to_a))


def score_region(predicted, reference, spacing):
    """Dice and HD95 for one region of one case, with the empty-region rules.

    Returns a dictionary: dice, hd95 (mm) and "case_type", one of
    "both_present", "miss" (reference present, prediction empty),
    "false_alarm" (reference empty, prediction present), "both_empty".
    """
    predicted = np.asarray(predicted, dtype=bool)
    reference = np.asarray(reference, dtype=bool)
    if predicted.shape != reference.shape:
        raise ValueError(f"Shapes differ: {predicted.shape} vs {reference.shape}")
    has_prediction, has_reference = predicted.any(), reference.any()
    if has_prediction and has_reference:
        return {"dice": dice(predicted, reference),
                "hd95": hd95(predicted, reference, spacing), "case_type": "both_present"}
    if has_reference:                     # the model missed the region
        return {"dice": 0.0, "hd95": HD95_PENALTY_MM, "case_type": "miss"}
    if has_prediction:                    # the model marked a region that is not there
        return {"dice": 0.0, "hd95": HD95_PENALTY_MM, "case_type": "false_alarm"}
    return {"dice": 1.0, "hd95": 0.0, "case_type": "both_empty"}   # correctly absent
