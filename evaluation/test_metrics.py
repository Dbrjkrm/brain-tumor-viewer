# =============================================================================
# evaluation/test_metrics.py
#
# What this file is for:
#   Tests for evaluation/metrics.py. Each test builds a tiny made-up example
#   whose correct answer is worked out by hand in the comment, then checks the
#   code gives exactly that answer. If any test fails, the script stops with an
#   error message and no score from metrics.py can be trusted.
#
# How it is run (from the project folder):
#   .\.venv\Scripts\python.exe evaluation\test_metrics.py
#
# Uses no real scan data: every grid here is invented.
# =============================================================================

import math
import os
import sys

import numpy as np

# Make "import metrics" find evaluation/metrics.py, the file next to this one.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import dice, regions_from_labels


def test_dice_tiny_grid():
    """The 4 x 4 example from Session 8, worked by hand.

    A marks 4 squares (a 2 x 2 block in the top-left corner).
    B marks 4 squares (a 2 x 2 block shifted one column to the right).
    They share 2 squares. Dice = 2 x 2 / (4 + 4) = 4 / 8 = 0.5.
    """
    a = np.zeros((4, 4), dtype=bool)
    b = np.zeros((4, 4), dtype=bool)
    a[0:2, 0:2] = True
    b[0:2, 1:3] = True
    assert dice(a, b) == 0.5, dice(a, b)


def test_dice_identical_and_disjoint():
    """Identical masks score 1.0. Masks that do not touch score 0.0."""
    a = np.zeros((5, 5, 5), dtype=bool)
    a[1:3, 1:3, 1:3] = True                 # an 8-voxel cube
    b = np.zeros((5, 5, 5), dtype=bool)
    b[4, 4, 4] = True                       # one voxel far away
    assert dice(a, a) == 1.0
    assert dice(a, b) == 0.0


def test_dice_one_empty_one_not():
    """Reference has 8 voxels, prediction is empty: 2 x 0 / (8 + 0) = 0.0."""
    a = np.zeros((5, 5, 5), dtype=bool)
    a[1:3, 1:3, 1:3] = True
    empty = np.zeros((5, 5, 5), dtype=bool)
    assert dice(a, empty) == 0.0
    assert dice(empty, a) == 0.0


def test_dice_both_empty_is_left_to_the_rules():
    """Both empty: 0 / 0. The function returns nan; METRIC_RULES.md decides."""
    empty = np.zeros((3, 3), dtype=bool)
    assert math.isnan(dice(empty, empty))


def test_dice_rejects_different_shapes():
    """Comparing grids of different sizes is a bug, so it must stop with an error."""
    try:
        dice(np.zeros((2, 2)), np.zeros((3, 3)))
    except ValueError:
        return
    raise AssertionError("dice() accepted grids of different shapes")


def test_regions_are_nested_correctly():
    """A 1 x 5 'label map' holding each code once: 0, 1, 2, 4, 0.

    By hand: WT = labels 1, 2, 4 -> positions 1, 2, 3.
             TC = labels 1, 4    -> positions 1, 3.
             ET = label 4        -> position 3.
    """
    labels = np.array([0, 1, 2, 4, 0])
    regions = regions_from_labels(labels)
    assert regions["WT"].tolist() == [False, True, True, True, False]
    assert regions["TC"].tolist() == [False, True, False, True, False]
    assert regions["ET"].tolist() == [False, False, False, True, False]
    # Nesting: every ET voxel is in TC, every TC voxel is in WT.
    assert not np.any(regions["ET"] & ~regions["TC"])
    assert not np.any(regions["TC"] & ~regions["WT"])


def test_regions_reject_label_3():
    """Label 3 is the 2023 coding of ET. Our data must never contain it."""
    try:
        regions_from_labels(np.array([0, 1, 3]))
    except ValueError:
        return
    raise AssertionError("regions_from_labels() accepted label 3")


def test_reference_scores_one_against_itself():
    """A 'perfect prediction' (the reference itself) must score 1.0 in every
    region that is not empty. This is the label test of Session 10 in miniature."""
    labels = np.zeros((6, 6, 6), dtype=np.uint8)
    labels[1:5, 1:5, 1:5] = 2       # edema
    labels[2:4, 2:4, 2:4] = 1       # necrotic core inside it
    labels[2, 2, 2] = 4             # one enhancing voxel
    reference = regions_from_labels(labels)
    prediction = regions_from_labels(labels.copy())
    for name in ("WT", "TC", "ET"):
        assert dice(prediction[name], reference[name]) == 1.0, name


if __name__ == "__main__":
    # Run every function whose name starts with "test_", and report each one.
    tests = [(name, item) for name, item in sorted(globals().items())
             if name.startswith("test_") and callable(item)]
    for name, test in tests:
        test()
        print("passed:", name)
    print(f"All {len(tests)} tests passed.")
