# Metric rules

**Status: APPROVED by Debraj on Dec 18, 2026.** Written the same day, before any locked-test case had been run, and committed and pushed **before** the locked-test run started. It is followed exactly. Any later change is listed at the bottom with its date and reason, and stated on the Methods page.

**What this file is for.** It fixes, before any result is seen, exactly how every reported number is computed: which outline is scored, how Dice and HD95 are defined, what happens when a region is empty, and what is reported. Writing it first means the rules cannot be bent to make the results look better.

**How it fits the project.** `evaluation/metrics.py` implements these rules; `evaluation/test_metrics.py` tests them; every number in `results/` is computed by that code.

---

## 1. What is compared

1. **Cases.** Every case in `data_lists/locked_test.csv` (399 cases, 346 patients), all of them, run once. The seen-sanity cases are reported separately and always labelled as seen (optimistic, not the result). The development pool is not scored for v1.
2. **The reference.** The expert-approved reference outline in each case's `_seg.nii.gz` file from the Kaggle copy (`docs/DATA_ACCESS.md` 8.4). Label values must be 0, 1, 2 and 4 only; any other value stops the evaluation for a discussion (open item U14), and the case is never silently dropped.
3. **The prediction that is scored.** The model's **merged label map**: the bundle's own output format, made by the bundle's own rule from its three thresholded channels (4 where ET is marked; otherwise 1 where TC is marked; otherwise 2 where WT is marked; `docs/METHODS_NOTES.md` 4.3). Reasons: it is what the bundle itself outputs and what the website shows, and regions built from it are nested exactly like the reference's. The three raw channels are also saved; their scores are computed only as a check and are not reported as results. (On the 20 seen cases the two differed by at most 0.0002 in mean Dice.)
4. **The regions.** Built the same way from both label maps: WT = labels {1, 2, 4}, TC = {1, 4}, ET = {4}.
5. **The grid.** Prediction and reference must have the same shape and the same affine (position information), checked for every case; if not, the evaluation stops for a discussion. The voxel size is read from each file's header (expected 1 × 1 × 1 mm); HD95 uses that size, so distances are in millimetres.

## 2. Dice

For one region of one case, with A = predicted voxels and B = reference voxels:

Dice = 2 × |A ∩ B| / (|A| + |B|)

A number from 0 (no overlap) to 1 (identical).

## 3. HD95 (95th-percentile Hausdorff distance)

In plain words: how far, in millimetres, the edge of one outline strays from the edge of the other, ignoring the worst 5% of edge points so that a few stray voxels do not dominate.

1. **Edge voxels.** A voxel is on the edge of a region if it is in the region and at least one of its 6 face-touching neighbours is not (equivalently: the region minus the region shrunk by one voxel, with face-touching neighbours). Voxels outside the grid count as "not in the region".
2. **Distances.** For every edge voxel of A, the straight-line (Euclidean) distance, in mm, from its centre to the centre of the nearest edge voxel of B. And the same from every edge voxel of B to the nearest edge voxel of A.
3. **Directed HD95.** The 95th percentile of each of those two lists of distances (percentile computed with linear interpolation between the two nearest ranks, numpy's default).
4. **HD95** = the larger of the two directed values (the "symmetric" version).

This is meant to be the same definition as MONAI 1.4.0's `compute_hausdorff_distance(..., percentile=95, directed=False)` with its default settings; that is checked by comparing our numbers with MONAI's on seen cases (Session 12, before approval) and on the 5 locked-test cases with the lowest case IDs (after the run). Only cases where neither region is empty are compared, because MONAI returns infinity or "not a number" for empty regions.

## 4. Empty regions

Some tumors have no enhancing part (ET), and a model can mark a region that the reference does not have. Dice is 0 / 0 when both outlines are empty, and HD95 has no edge to measure from when either is empty. The rule, per region per case:

| Reference region | Predicted region | Dice | HD95 |
|---|---|---|---|
| not empty | not empty | formula | formula |
| not empty | empty (a miss) | 0 | **373.13 mm** (penalty) |
| empty | not empty (a false alarm) | 0 | **373.13 mm** (penalty) |
| empty | empty (correctly absent) | **1** | **0 mm** |

- 373.13 mm is the length of the diagonal of the 240 × 240 × 155 mm scan box, √(240² + 240² + 155²) = 373.128… mm: the largest distance possible inside the scan, so a miss or false alarm gets the worst possible HD95. **This value is our own choice.** Sources checked on Dec 18, 2026: the BraTS 2021 paper (arXiv 2107.02314v2) names Dice and "Hausdorff distance (95%)" but gives no rule for empty regions. The BraTS 2023 scoring code (https://github.com/rachitsaluja/BraTS-2023-Metrics, `metrics.py`; a third-party repository describing itself as the official one; it scores lesion by lesion, not whole regions) replaces an infinite HD95 with **374** and gives Dice 1, HD95 0 when both are empty. Our rule matches that code for "both empty" and is 0.87 mm lower for a miss or false alarm. MONAI's own functions return "infinity" (one empty) or "not a number" (both empty) and leave the choice to the user.
- Why not leave such cases out: leaving out misses and false alarms would hide failures and make the averages look better. With this rule every one of the 399 cases counts in every region.
- **Also reported, as a second view:** for each region, the scores over only the cases whose reference region is not empty (the situation the formula was made for), with the number of cases.
- **Always reported next to the numbers:** how many cases fell into each row of the table, per region.

## 5. What is reported

For each region (WT, TC, ET) and each metric (Dice, HD95):

- **n** (number of cases), **mean ± standard deviation** (sample standard deviation, dividing by n − 1), **median** with the **interquartile range** (25th and 75th percentiles, linear interpolation). Median and IQR are shown because HD95 is strongly skewed by penalties and outliers.
- The counts from section 4 (misses, false alarms, correctly absent).
- The second view from section 4 (reference not empty only).
- **By source collection:** the same numbers for each institution group used in the split (`docs/METHODS_NOTES.md` 3), with n. Groups with fewer than 5 cases are shown with their n and a note that they are too small to compare.
- **Cases versus patients:** 53 patients contribute two scans each (a scan and a later one). Each scan counts as one case, as BraTS does. This is stated, together with the patient count (346), as a limitation: two scans of one person are not independent.
- **Seen versus held out:** the seen-sanity numbers next to the locked-test numbers, labelled "BraTS 2018 development cases: may be optimistic, not the result" (wording corrected Dec 18, 2026; see "Changes after approval").
- **Rounding** happens only for display: Dice to 3 decimal places, HD95 to 1 decimal place in mm. Files in `results/` keep full precision. Every number shown anywhere is read from `results/`, never typed by hand.

## 6. Failures and re-runs

- Every case in the list must end with a result. A case that fails for a technical reason (a crash, a cut-off run) is re-run with no change to the model, settings or code; the re-run is recorded. A case that still fails is reported as missing, with the reason, and the summary says "n = 398 of 399", never silently 398.
- Nothing about the model, its settings, the thresholds or these rules is changed because of locked-test results. If a real bug is found after the locked-test run, work stops, Debraj is told, the bug and the re-run are documented publicly, and the old and new numbers are both kept.

## Changes after approval

Each change below was made after the locked-test results were seen. None changes how any score is calculated, and no score changed.

- **Dec 18, 2026, wording of the seen-case label (section 5).** It said "seen in training: optimistic, not the result". The model card splits the 285 BraTS 2018 cases into 200 training, 42 validation and 43 testing without saying which case is where, so "in training" was stronger than the evidence. New label: "BraTS 2018 development cases: may be optimistic, not the result". Found by the independent audit of commit `2791eec` (finding F01).
- **Dec 18, 2026, one extra count (sections 4 and 5).** Added after the results were seen: per region, the number of cases where both outlines exist but share no voxel at all ("both present but no shared voxels"; WT 1, TC 2, ET 3). It sits beside the four approved case types, which are unchanged; such cases stay "both present" and keep their scores. It changes no score. Suggested by the independent audit (finding F02), because "both present" says nothing about whether the AI found the right place.
- **Not a change, recorded for clarity:** the table "by source collection" in section 5 was first produced for the 10 raw source labels only. The institution-group table the section asks for (8 groups, the source label without `_Additional`, as used in the split) was added on Dec 18, 2026 with every statistic of section 5 (`results/summary_by_institution.csv`); the 10-label table is kept.
