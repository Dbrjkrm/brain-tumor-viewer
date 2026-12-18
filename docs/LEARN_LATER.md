# Learn later: study notes from the December 2026 catch-up

**What this file is for.** During the Dec 18–22, 2026 catch-up, the AI assistant built several sessions without the usual end-of-session explain-back (a one-time exception Debraj approved on Dec 18, 2026; see PLAN.md's catch-up block). This file is how that learning catches up afterwards. For each session it lists the main ideas, the files to read, and three questions Debraj should be able to answer without notes.

**How to use it.** Read the files listed, then answer the questions aloud or on paper. The answers are deliberately not written here. Once the parked checkpoints in PLAN.md section 8 ("Parked learning") are done, this file has done its job.

**Rule while this is unfinished.** The project is not shown to professors, TAs or labs until the parked learning and the main review (Sessions 32–34) are done.

---

## Session 7: download the model and run one case (Dec 18, 2026)

**Main ideas**
- A model "bundle" is a folder with the trained network's weights (`model.pt`), settings files (`configs/*.json`) and a README. We downloaded MONAI's `brats_mri_segmentation` v0.5.4, pinned to one exact commit, and recorded a fingerprint of the weights. Pinning plus fingerprints means anyone can check later that the same model was used.
- Software versions matter. The bundle was made with MONAI 1.4.0, which needs an older numpy than Kaggle now has, so each run builds a separate Python 3.11 toolbox with the exact versions the bundle declares.
- `inference.json` is the recipe: load the four scans in the order T1c, T1, T2, FLAIR; normalise each scan's brain voxels to mean 0 and spread 1; run the network over a sliding window; sigmoid; threshold at 0.5; output channels TC, WT, ET.
- Channel order is checked, not assumed: each output channel should overlap best with the reference region of the same name.
- The test case was a *seen* case (in the model's training data), chosen by a fixed rule (first in `seen_sanity.csv`). No locked-test case is touched until the metric rules are approved.

**Files to read**
- `docs/METHODS_NOTES.md` section 4
- `kaggle/README.md`, `kaggle/07_gpu_probe/07_gpu_probe.py`, `kaggle/07_one_case/07_one_case.py`

**Questions to answer later (no notes)**
1. Why does each scan get normalised separately before the model sees it, and why only the non-zero voxels?
2. If the four scans were fed in the wrong order, what would you expect to happen to the output, and how would you notice?
3. Why does it matter that we pinned the bundle to one commit and recorded the fingerprint of `model.pt`?

## Session 8: from model output to regions, and Dice (Dec 18, 2026)

**Main ideas**
- The reference outline is one label map (0, 1, 2, 4). The three regions are built from it and are nested: WT = {1, 2, 4}, TC = {1, 4}, ET = {4}.
- Dice = 2 × (voxels in both) / (voxels in A + voxels in B). 1 means identical, 0 means no overlap. Both empty is 0 / 0 and needs a rule.
- Code is trusted only after tests with answers worked out by hand (the 4 × 4 grid gives 0.5).
- The prediction is saved with the input scan's affine, so it sits on exactly the same voxels in the patient.
- The model's three channels are not forced to be nested; the bundle merges them into one label map with "ET wins, then TC, then WT". Scoring the merged map or the raw channels can differ slightly.

**Files to read**
- `evaluation/metrics.py`, `evaluation/test_metrics.py`, `scripts/08_score_one_case.py`
- `docs/METHODS_NOTES.md` section 5

**Questions to answer later (no notes)**
1. On a 4 × 4 grid, shape A covers 6 squares, shape B covers 4, and they share 3. What is the Dice score? Work it by hand.
2. Why is TC = labels 1 and 4, and not label 1 alone?
3. What could go wrong if the prediction were saved with a different affine from the scan?

## Session 9: checking left and right in 3D Slicer (Dec 18, 2026; Debraj's check by eye pending)

**Main ideas**
- Radiological convention: axial slices are shown as if looking up from the patient's feet, so the patient's right is on the screen's left.
- The file header (affine) says where every voxel is in the patient. It is the viewer-independent truth: from it, the tumor of `BraTS2021_00106` is on the patient's right.
- 3D Slicer, the reference viewer, read the same tumor position as our own code (to 0.1 mm) and shows the axial view in radiological convention.

**Files to read**
- `docs/ORIENTATION.md`, `scripts/09_tumor_side.py`, `slicer_scripts/load_case.py`

**Questions to answer later (no notes)**
1. In radiological convention, a tumor in the patient's left hemisphere appears on which side of the screen, and why do radiologists use this convention?
2. Why is the file header a better proof of the tumor's side than how a picture looks?
3. Slicer's Data Probe shows "L 93" on the tumor and "L 145" on the healthy side. Which side is the tumor on, and why do both say "L"?

## Session 10: proving the pipeline is right (Dec 18, 2026)

**Main ideas**
- Three tests with pass/fail rules fixed before seeing results: seen-case Dice near the reported numbers; a channel swap collapses Dice; the reference against itself scores 1.0.
- Seen-case scores are optimistic by design (the model trained on those cases). They test the wiring, never the model's real ability.
- Some tumors have no enhancing part. Then a few predicted ET voxels give ET Dice 0, and an empty prediction gives 0 / 0. The rule for these must be fixed before the locked-test results exist.
- The batch run checks the case list's fingerprint before it starts, so it can only run on the frozen list.

**Files to read**
- `scripts/10_score_seen_sanity.py`, `kaggle/run_cases_template.py`, `scripts/make_kaggle_run.py`
- `docs/METHODS_NOTES.md` section 6, `results/seen_sanity/seen_sanity_summary.json`

**Questions to answer later (no notes)**
1. Why must the pass/fail rules be written down before the results are seen?
2. If the channel-swap test had NOT changed Dice much, what would that suggest about the pipeline?
3. Why can the seen-case number never be presented as the project's result, even though it is a real measurement?
