# Methods notes

**What this file is for.** A running technical record of how the evaluation was done: which cases were used and why, the model's settings, and the tests that show the pipeline is right. The Results & Methods page of the website (Sessions 26–27) is written from this file.

**How it fits the project.** Facts here come from scripts and files in this repo. Sessions 6 and later add paragraphs in Debraj's own words; the AI assistant edits those only for accuracy.

---

## 1. The frozen case lists (Session 5, Nov 19, 2026)

The three lists in `data_lists/` were committed and pushed to GitHub **before any model was run on any case**:

- Commit that froze the lists: **`93f180b30b5f298fe41d032d084bf436f79cb2e5`** (short form `93f180b`; since the Dec 16, 2026 message rewrite, **`f387bed45c4cece5a5fa409098497ab2af6e1428`**, see 1.2), Nov 19, 2026, 08:39:58 −05:00, pushed to https://github.com/Dbrjkrm/brain-tumor-viewer the same minute. No model had been run on any case.
- Files: `data_lists/locked_test.csv` (399 cases, 346 patients), `data_lists/dev_pool.csv` (487 cases, 422 patients), `data_lists/seen_sanity.csv` (20 cases).
- SHA-256 fingerprints at the freezing commit (of the files as stored in Git, with LF line endings; checked with `git show 93f180b:data_lists/<file> | sha256sum`): `locked_test.csv` `88e9cbceb24dcceaa7905dad34beaa5cce30dadcbb46a30d3196568e259bacb6`; `dev_pool.csv` `e7cffe57e43bd08d465623bbb98bb9e05016054b1d843544960b98e53ffaae51`; `seen_sanity.csv` `1f32ab7a63811c4217480636a15fa5d33080fa89e78b705937466681bbd0ad82`; `case_status.csv` `cc35b3f87fa888b4dd5e23ad9cfa3fc203071f15f5ff6cbabe05a82abde1894d`.
- Rule (`docs/PROJECT_RULES.md`): never edited once results exist. Any change found necessary is discussed first and stated publicly on the Methods page.

### 1.1 Why the hash is in a later commit

A commit cannot contain its own hash, so it was written here in the commit after `93f180b`. To check the lists were never changed afterwards: `git log --oneline -- data_lists/locked_test.csv` should show `93f180b` as the only commit that touched it.

### 1.2 Commit messages rewritten on Dec 16, 2026 (files unchanged)

On Dec 16, 2026, at Debraj's request, the messages of the project's first ten commits were rewritten to remove automatic AI co-author lines and AI model names. Only the messages changed. Every commit kept its author, its dates and its files. A commit's hash is computed from its message too, so nine of the ten hashes changed, including the freezing commit's.

- Freezing commit: originally `93f180b30b5f298fe41d032d084bf436f79cb2e5`, now `f387bed45c4cece5a5fa409098497ab2af6e1428`. Same date (Nov 19, 2026, 08:39:58 −05:00) and the same file snapshot: both have Git tree `da95499d786f06869922b02aabf3e70f3c23a1ec` (the tree hash is a fingerprint of every file in the commit).
- The four SHA-256 fingerprints above were re-checked on the rewritten commit (`git show f387bed:data_lists/<file> | sha256sum`) and are identical. The lists were not touched.
- To check the lists were never changed afterwards, the command in 1.1 now shows `f387bed` as the only commit that touched `locked_test.csv`. Older commit messages that mention `93f180b` refer to the original hash.
- Still before any inference: as of Dec 16, 2026 no model has been run on any case (Session 7, the first model run, has not started), so the rewritten history was also pushed before any model run.
- What a checker loses: GitHub's record of the Nov 19 push belongs to the old hash, which is no longer in this repo's history. The evidence for the freeze date is now the commit dates, which Git records on the laptop, and the Dec 16 push, which is still before any inference. A full backup of the original history is kept offline by Debraj.

Old and new hashes (all ten commits; every pair has the identical Git tree):

| Original | Now | What changed |
|---|---|---|
| `b961b17` | `fe8069e` | message only |
| `5a21604` | `57d4e7b` | message only |
| `93f180b` | `f387bed` | message only |
| `f2b0690` | `d6078fc` | message only |
| `d3d6809` | `9354747` | message only |
| `691e6c7` | `cb47f21` | message only |
| `2735935` | `11f5846` | message only |
| `2b9ee0e` | `c88657a` | message only |
| `d795225` | `4e02bd0` | message only |
| `340e7eb` | `340e7eb` | unchanged (no AI line in its message) |

---

## 2. Leakage checks

The model (MONAI `brats_mri_segmentation`, not trained by us) was developed on the 285 BraTS 2018 training cases. Its authors split them into 200 for training, 42 for validation and 43 for testing (model card, the bundle's `docs/README.md`) and did not publish which case went where. These are cases from the BraTS 2018 set used to develop the model; their individual training assignments are unknown, so all 285 are excluded from the test. A case the model may have seen must never be used to test it. (Wording corrected Dec 18, 2026, after the independent audit, finding F01: earlier text said the model was trained on all 285.)

### 2.1 Check A: the organisers' ID mapping (Session 4)

From `BraTS2023_2017_GLI_Mapping.xlsx` (Synapse; `docs/DATA_ACCESS.md` 8.3), decided per patient: `seen_2018` 285 cases, `in_earlier_year_not_2018` 80, `new_in_2021` 886 (768 patients). Only `new_in_2021` is eligible. Script: `scripts/04_make_case_status.py`.

### 2.2 Check B: TCIA's source table (Session 5)

From TCIA's `BraTS2021_MappingToTCIA.xlsx` (`docs/DATA_ACCESS.md` 8.1), a file made by a different organisation from check A's. Script: `scripts/05_add_source.py`. Results:

- All 1,251 cases found in TCIA's table, each exactly once.
- **The 285 seen cases, by source, match their BraTS 2018 names exactly:** 30 named `2013` are all `Collection 4`; 167 named `TCIA01`–`TCIA13` are all TCGA (102 `TCGA-GBM`, 65 `TCGA-LGG`); 88 named `CBICA` are all University of Pennsylvania (86 `UPENN-GBM`, 2 `UPENN-GBM_Additional`). 30 + 167 + 88 = 285.
- **Contradictions: 0.** No unseen case comes from `TCGA-GBM` or `TCGA-LGG`, and no TCIA patient ID belongs to more than one case (UPENN IDs compared without their `_11` timepoint ending).
- 351 cases have no earlier TCIA copy (`new-not-previously-in-TCIA`); all 351, and no other case, appear in TCIA's `NotPreviouslyInTCIA.csv`.
- Institution number agrees between the two files for 1,250 of 1,251 cases. Exception: `BraTS2021_01162` (Collection 9), 24 in TCIA's table, 23 in the Synapse file. It does not affect its status.
- Changed from PLAN.md with Debraj's agreement (Nov 19, 2026): no outside "BraTS 2018 TCGA list" was downloaded. TCIA's table already shows every TCGA case is `seen_2018` and no unseen case is TCGA, so such a list could only re-confirm cases already excluded.

Hand spot-check of 5 cases, chosen by rule (the lowest-numbered case of each kind; `scripts/05_spot_check.py`): `00100` (TCGA, seen), `00115` (IvyGAP, earlier year), `00008` with its second scan `01559` (UCSF two-scan patient), `00155` (UPENN, unseen), `00118` (Collection3, unseen, not in TCIA). Raw rows in both files agree with our list for all 5.

---

## 3. The split (Session 5)

Script: `scripts/05_make_split.py`. numpy 2.5.5, pandas 3.1.1.

- **Seed `20261119`**, fixed before the first run and never changed. Re-running the script gives byte-for-byte identical lists (checked Nov 19, 2026).
- **By patient:** both scans of each of the 118 two-scan patients are on the same side.
- **Stratified** by institution (source collection with `_Additional` removed, since e.g. `UCSF-PDGM` and `UCSF-PDGM_Additional` are the same hospital and a two-scan patient has one scan under each) and by number of scans.
- In each group, round(400 / 886 × patients) go to the locked test set (400 is PLAN.md 5.3's "about 400 cases"). Result: 399 cases.
- `seen_sanity`: 20 of the 285 seen cases, in proportion to institution: 7 TCGA-GBM, 5 TCGA-LGG, 2 Collection 4, 6 UPENN-GBM.

| Group | Patients | Locked test | Dev pool |
|---|---|---|---|
| ACRIN-FMISO-Brain, 1 scan | 4 | 2 | 2 |
| CPTAC-GBM, 1 scan | 33 | 15 | 18 |
| Collection 5, 1 scan | 38 | 17 | 21 |
| Collection 7, 1 scan | 4 | 2 | 2 |
| Collection 9, 1 scan | 1 | 0 | 1 |
| Collection1, 1 scan | 35 | 16 | 19 |
| Collection3, 1 scan | 7 | 3 | 4 |
| UCSF-PDGM, 1 scan | 146 | 66 | 80 |
| UCSF-PDGM, 2 scans | 118 | 53 | 65 |
| UPENN-GBM, 1 scan | 382 | 172 | 210 |

Note: case `BraTS2021_00495` was opened in Session 3 (Nov 16), before these lists existed, to learn the file format (shape, orientation, label values). Nothing was tuned or chosen from it. The seeded split put it in the locked test set, and it was left there rather than moved by hand.

---

## 4. The model and how it is run (Session 7, Dec 18, 2026)

### 4.1 Where the model comes from

- **Model:** MONAI `brats_mri_segmentation`, a SegResNet pretrained by the MONAI team on BraTS 2018 data: of the 285 BraTS 2018 training cases, 200 were used for training, 42 for validation and 43 for testing, in a split whose case lists are not published. **We did not train it.** It outlines (segments) three tumor regions; it does not detect or diagnose anything.
- **Source:** MONAI's official Hugging Face repository, https://huggingface.co/MONAI/brats_mri_segmentation, pinned to commit `370f7f9d062745fbac445e7fe6d6616d35df04ec` ("Upload brats_mri_segmentation version 0.5.4", Jun 30, 2025, signed by `project-monai`). Pinning the commit means every run gets exactly these files. The bundle's own `configs/metadata.json` says `"version": "0.5.4"` (checked inside the Kaggle run).
- **Why not the newest version:** 0.5.5 appeared on Dec 11, 2026. Its only change is "add an optional ROCm inference config for AMD GPUs", which does not affect our runs. PLAN.md names 0.5.4, so we stay on it. The NVIDIA NGC "monaihosting" route lists versions only up to 0.4.5, so it was not used.
- **Licence:** Apache 2.0 (the bundle's `LICENSE` file).
- **Fingerprints (SHA-256) of the files that decide the model's behaviour**, recorded by the Kaggle run `btv-07-gpu-probe`: `models/model.pt` (the weights, 18,840,620 bytes) `860ccb3f1c21c99d0410ad8a1ac4ef6b8fab60cec0a503b0ba42675741a750ae`; `configs/inference.json` `22dead767f9bfcd6e3e7cbf5353ef1641e52f37acd9a20cc346361c1e603cf9e`; `configs/metadata.json` `65322a60a2a3cd49ae773a20f6b3a1bfc25baa906e5bfe784f5fb4557503dc96`. Every later run re-checks the weights' fingerprint.
- **Reported scores** in the bundle README: Dice 0.9026 WT, 0.8559 TC, 0.7905 ET, measured on the authors' own 42-case validation split of BraTS 2018 ("our own split"), not on the official BraTS validation set (PLAN.md section 4).

### 4.2 Software versions

- The bundle's `metadata.json` declares MONAI 1.4.0, PyTorch 2.4.0, numpy 1.24.4, nibabel 5.2.1, pytorch-ignite 0.4.11.
- Kaggle's own environment on Dec 18, 2026: Python 3.13.16, numpy 2.1.3, PyTorch 2.11.0+cu130, nibabel 5.4.2, no MONAI. MONAI 1.4.0 requires numpy below 2.0, and numpy 1.24.4 exists only for Python up to 3.11, so the bundle's versions cannot be installed into Kaggle's own Python.
- **Decision:** every model run builds a separate Python 3.11 environment inside the Kaggle run (with the `uv` installer) holding exactly the bundle's declared versions: MONAI 1.4.0, PyTorch 2.4.0 (CUDA 12.1 build), numpy 1.24.4, nibabel 5.2.1, pytorch-ignite 0.4.11. The bundle is run with the software it was made for.
- Hardware: Kaggle "GPU T4 ×2" (two NVIDIA Tesla T4, 14.6 GB each; only one is used), driver 580.178.04. Kaggle command-line tool 2.2.5.

### 4.3 What `configs/inference.json` does, step by step

Read from the v0.5.4 file itself (fingerprint above).

1. **Load.** The four scans of a case are stacked into one 4-channel grid, in the order the model was trained on: channel 0 **T1c** (the Kaggle/TCIA file `_t1ce`), 1 **T1**, 2 **T2**, 3 **FLAIR** (`metadata.json`, `channel_def`). Grid shape 4 × 240 × 240 × 155. No resampling and no reorientation.
2. **Normalise** (`NormalizeIntensityd`, `nonzero: true`, `channel_wise: true`). For each scan separately, the brain voxels (non-zero ones) have their mean subtracted and are divided by their standard deviation. The background stays 0. Why: MRI brightness has no fixed scale (Session 3 saw maxima from 2,289 to 12,299), so the model needs every scan on a common scale.
3. **Network.** SegResNet with `blocks_down` [1, 2, 2, 4], `blocks_up` [1, 1, 1], 16 initial filters, 4 input channels, 3 output channels, dropout 0.2 (dropout is switched off when predicting). Weights from `models/model.pt`.
4. **Sliding window** (`SlidingWindowInferer`): the model looks at a 240 × 240 × 160 box (`roi_size`), one box at a time (`sw_batch_size` 1), with boxes overlapping by half (`overlap` 0.5). Our scans are 155 deep, so the box is padded to fit and the whole scan is covered in one box. Mixed precision is on (`amp`: some arithmetic in 16-bit numbers on the GPU, which is faster).
5. **Sigmoid** (`Activationsd`): each of the 3 output channels gives every voxel a raw score; the sigmoid squeezes it into a number between 0 and 1.
6. **Threshold 0.5** (`AsDiscreted`): a voxel is marked in a channel when that number is above 0.5. Output channels: 0 **TC** (tumor core), 1 **WT** (whole tumor), 2 **ET** (enhancing tumor). The channels overlap on purpose because the regions are nested.
7. **Label map** (`Lambdad`): the bundle then merges the three channels into one map coded like the reference: 4 where ET is marked; otherwise 1 where TC is marked; otherwise 2 where WT is marked; otherwise 0.
8. **Save** (`SaveImaged`) as `uint8` `.nii.gz`, without resampling, with the input's position information.

`Invertd` (undo the preprocessing) changes nothing here, because normalising is not a change of position. The README says the bundle is "non-deterministic because of the trilinear interpolation used in the network": runs on a GPU may differ slightly.

**A point for `docs/METRIC_RULES.md`:** step 7 means that scores computed from the merged label map can differ from scores computed from the three raw channels whenever the model's channels are not perfectly nested (for example an ET voxel outside its own TC). Which of the two is scored is decided in the metric rules, before any locked-test result exists. Both are saved for every case.

### 4.4 How our runs use it

- Our script (`kaggle/07_one_case/07_one_case.py`) writes steps 1–6 out in plain Python with MONAI's own building blocks, so each step can be read. It also runs the bundle's own pipeline (`python -m monai.bundle run` with `configs/inference.json` untouched apart from file locations) on the same case and counts the voxels where the two predictions disagree.
- Predictions are saved with the input scan's affine and header (the position information), as both a 3-channel file (TC, WT, ET) and a 1/2/4 label map. They are stored in `C:\BrainTumorData`, never in this repo.

### 4.5 The first run, on one seen case (Session 7, Dec 18, 2026)

Kaggle run `btv-07-one-case` (version 2), report in `results/pipeline_checks/session07_one_case_report.json`.

- **Case:** `BraTS2021_00106`, the first case in `data_lists/seen_sanity.csv` (chosen by that rule, before looking). It is one of the BraTS 2018 cases used to develop the model (whether for training, validation or testing is unknown), so every score from it may be optimistic. No locked-test case was used (PLAN.md catch-up rules).
- **Software inside the run:** Python 3.11.18, numpy 1.24.4, PyTorch 2.4.0+cu121, MONAI 1.4.0, nibabel 5.2.1, exactly the bundle's declared versions. Bundle version 0.5.4; the weights' SHA-256 matched the probe run's record.
- **Input:** 4 × 240 × 240 × 155, files stacked as `t1ce, t1, t2, flair` = T1c, T1, T2, FLAIR. Reference label values: 0, 1, 2 and 4 only.
- **Time and memory:** 0.69 s for the model on one case (sliding window, sigmoid and threshold; loading and normalising the files are not counted), peak GPU memory 2,981 MB, on one Tesla T4.
- **Output:** 3 × 240 × 240 × 155. **Channel order confirmed TC, WT, ET:** each output channel overlaps best with the reference region of the same name (Dice of channel 0 with TC 0.93, channel 1 with WT 0.95, channel 2 with ET 0.87; every other pairing is lower).
- **Saved prediction keeps the input's position information:** affine identical to the T1c scan's; orientation codes `L, P, S` before and after.
- **Our code versus the bundle's own pipeline:** the bundle's `inference.json` was run unchanged (through `monai.bundle.run`) on the same case. The two label maps differ in **17 of 8,928,000 voxels** (0.0002%). Expected small differences: the bundle notes GPU non-determinism, and its pipeline also switches on `cudnn.benchmark` (a speed setting that can change the order of arithmetic), which ours does not. Our readable version is a faithful copy.
- A first attempt at the comparison failed because MONAI's command-line form needs an extra package (`fire`); calling the same runner from Python avoided it. Nothing else changed between the two versions of the run.

---

## 5. Regions and Dice (Session 8, Dec 18, 2026)

- **Regions** (`evaluation/metrics.py`, `regions_from_labels`): WT = labels {1, 2, 4}, TC = {1, 4}, ET = {4}. Nested: ET inside TC inside WT. Any label other than 0, 1, 2, 4 stops the code with an error (it would mean the altered 2023 coding, label 3).
- **Dice** (`dice`): 2 × |A ∩ B| / (|A| + |B|). Different grid shapes stop the code with an error. Both masks empty gives "not a number"; what is reported then is decided in `docs/METRIC_RULES.md`.
- **Tests with known answers** (`evaluation/test_metrics.py`, 8 tests, all pass): the 4 × 4 example (two 2 × 2 blocks sharing 2 squares: 2 × 2 / (4 + 4) = 0.5); identical = 1.0; non-touching = 0.0; one empty = 0.0; both empty = nan; different shapes rejected; nesting of the regions on a 5-voxel example; label 3 rejected; the reference against itself = 1.0.
- **Where scoring happens:** on the laptop, from files downloaded from Kaggle (predictions and copies of the reference). So every score is computed by this repo's tested code, and Kaggle only runs the model.
- **Score of the seen case `BraTS2021_00106`** (`scripts/08_score_one_case.py`, `results/seen_sanity/session08_BraTS2021_00106_dice.json`; **optimistic, not the result**): WT 0.9504, TC 0.9329, ET 0.8747. Identical whether scored from the merged label map or from the raw channels; the raw channels were almost perfectly nested (25 ET voxels outside TC, 81 TC voxels outside WT).
- Picture of three slices per region (reference in blue, model in orange dashes) saved as `C:\BrainTumorData\figures\session08_BraTS2021_00106_overlay.png`, not committed (it shows a brain). By eye, the two outlines run together closely on all nine slices.

---

## 6. Proving the pipeline is right (Session 10, Dec 18, 2026)

Kaggle run `btv-10-seen-sanity` (made by `scripts/make_kaggle_run.py` from `kaggle/run_cases_template.py`; the run checked that its pasted case list has the frozen SHA-256 of `seen_sanity.csv` before starting). Scored by `scripts/10_score_seen_sanity.py`. Outputs: `results/seen_sanity/seen_sanity_summary.json`, `seen_sanity_dice_per_case.csv`, `swap_test_per_case.csv`, and the run's own summary `results/pipeline_checks/session10_run_summary.json`.

**Pass/fail rules, written into the script before any of these results existed:** the seen-case mean Dice per region may be at most 0.05 below the bundle's reported number; the channel swap must lower mean Dice by at least 0.20 in every region; the reference scored against itself must give exactly 1.0 in every non-empty region.

### 6.1 Why the seen-case number may be optimistic and is never the result

These 20 cases come from the BraTS 2018 set used to develop the model. The authors split those 285 cases into 200 for training, 42 for validation and 43 for testing, and did not publish which case went where, so for any one of our 20 cases we do not know whether the model learned from it, was chosen with its help, or was tested on it. A score on cases that may have been used in development can be higher than on new patients, so it is never the result. It is used only to show the pipeline (file order, normalisation, channel order, region rules, Dice code) is wired correctly: a badly wired pipeline scores far lower even on these cases.

*Correction, Dec 18, 2026 (audit finding F01):* this section first said the model "learned from these exact scans". That was stronger than the evidence: it is true only for those of the 20 that were in the authors' training group, which is unknown.

### 6.2 Results (all three tests pass)

- **Run:** 20 of 20 cases finished; all 20 reference outlines have label values within {0, 1, 2, 4} (U14, for these cases); all 20 grids 240 × 240 × 155 with orientation `L, P, S`. Model time per case 0.405–0.739 s (median 0.409 s; the first case is slowest while the GPU warms up); peak GPU memory 2,981 MB.
- **Seen-case check (optimistic):** mean Dice WT **0.8923**, TC **0.8661**, ET **0.7619** (bundle's reported: 0.9026, 0.8559, 0.7905). All within the 0.05 allowance. Lowest per case: WT 0.7377, TC 0.5338, ET 0.0.
- **The ET zeros are not a bug.** Three of the 20 cases have **no enhancing tumor in the reference** (`BraTS2021_01480`, `01499`, both TCGA-LGG low-grade gliomas, and `01439`, Collection 4). The model marked 4,587 and 935 ET voxels in the first two, so their ET Dice is 0 by the formula; in `01439` it marked none, so ET is empty in both (0 / 0, left as "not a number" and left out of the mean above). These are exactly the cases `docs/METRIC_RULES.md` must give a rule for, and the rule visibly changes the ET mean.
- **A note on WT:** the seen-case WT mean (0.8923) is slightly below the bundle's reported validation number, although these cases were used to develop the model. Possible reasons, not checked: the BraTS 2021 reference outlines were re-made in 2021 (fused, refined and approved again; `docs/DATA_ACCESS.md` 6.1), so they are not identical to the 2018 outlines the model was developed with; and some of the 20 may have been in the authors' validation or test groups rather than their training group. It is within the rule fixed in advance and does not point to a wiring fault (the channel-swap test below shows the wiring matters and is right).
- **Channel-swap test** (scans fed in reversed order, FLAIR, T2, T1, T1c, on the first 3 seen cases by rule: `00106`, `00107`, `00116`): mean Dice fell from 0.946 to 0.347 (WT), 0.916 to 0.179 (TC) and 0.848 to 0.185 (ET). The model clearly depends on the order, and our normal order is the one it was trained with.
- **Label test:** every non-empty region of every reference scored exactly 1.0 against itself through our own code.

---

## 7. How the 8 demo cases are chosen (approved by Debraj on Dec 18, 2026, before any locked-test case was run)

Written before any locked-test case has been run, so the choice cannot be steered by how the cases look or score. Turns PLAN.md 5.7 into exact steps. It is applied once, by a script, to `results/metrics_per_case.csv` (Session 14). Every step's output is saved.

**Step 1. Which cases may be chosen.**
- Locked-test cases with a complete result for all three regions.
- Only cases with `source_in_tcia` = `yes` in `data_lists/case_status.csv`, that is, cases that came from a named TCIA collection with its own citation: 251 of the 399 (ACRIN-FMISO-Brain 2, CPTAC-GBM 15, UCSF-PDGM 119, UPENN-GBM 115). Reason: each displayed case must cite its own source collection (U7), and the other 148 (`Collection1`, `Collection3`, `Collection 5`, `Collection 7`, `UCSF-PDGM_Additional`, `UPENN-GBM_Additional`) have no TCIA collection to cite (U15, which would block publishing). This is decided now, before results, so it cannot favour good or bad cases. It is a limitation: the demo cases come from four of the source groups only.
- `BraTS2021_00495` is excluded, because it was looked at (in pictures) in Session 3, before the lists existed.

**Step 2. One score per case.** The case score is the mean of its three Dice values (WT, TC, ET), computed under `docs/METRIC_RULES.md` (so a correctly absent ET counts as 1 and a missed or false-alarm ET as 0).

**Step 3. Ties.** Whenever two cases are equally good for a slot, the one with the lower case number (`BraTS2021_xxxxx`) is taken. **One person once:** a case is skipped if a case from the same patient (`patient_id`) has already been taken.

**Step 4. A shortlist of 12, in four groups of 3**, filled in this order (a case can only be in one group):
1. **Typical (near the middle):** the 3 cases whose score is closest to the median case score of all eligible cases.
2. **Good (top quarter):** the 3 cases whose score is closest to the 87.5th percentile of case scores, the middle of the top quarter. (Not the 3 best: the very best cases would make the model look better than it usually is.)
3. **Clear failures of different kinds (bottom tenth):** among cases at or below the 10th percentile of case score, each case's *weakest region* is the region with its lowest Dice (ties: WT, then TC, then ET). The case is an **under-call** if the model marked fewer voxels than the reference in that region (including a complete miss), and an **over-call** if it marked more (including marking a region the reference does not have). Picks: the lowest-scoring under-call, the lowest-scoring over-call, then the next-lowest case of either kind. If the bottom tenth holds only one kind, the 3 lowest are taken and this is stated.
4. **Variety:** (a) the case with the smallest reference whole tumor (fewest WT voxels); (b) the case with no enhancing tumor in the reference whose score is closest to the median of such cases; (c) the case with the largest reference whole tumor. If no eligible case lacks an enhancing tumor, (b) becomes the second-smallest whole tumor, and this is stated.

**Step 5. Check by eye, then the final 8.** Each of the 12 is opened in 3D Slicer with both outlines (Session 14). A case is dropped only for a problem with the files themselves (for example a damaged scan, scans not lined up with each other, or an outline obviously belonging to a different scan), never because it looks good or bad; the reason is written down. The final 8 are the first two remaining cases of each group, in the order listed in Step 4. Debraj confirms the final 8.

**Step 6. Record.** The shortlist, every drop with its reason, the final 8, and each case's source collection (for credit, U7 and U15) are saved in `results/demo_cases.csv` and described on the Methods page.

### 7.1 The rule applied (Session 14, Dec 19, 2026)

The rule above was applied unchanged. Scripts and their saved outputs:

- **Steps 1–4:** `scripts/14_choose_demo_cases.py` → `results/demo_selection/` (`step1_eligible.csv`, `step1_excluded.csv`, `step4_failure_pool.csv`, `shortlist_12.csv`, `selection_log.json`). 250 eligible cases (399 − 148 without a named TCIA collection − `00495`): UCSF-PDGM 118, UPENN-GBM 115, CPTAC-GBM 15, ACRIN-FMISO-Brain 2. Cut-offs: median case score 0.91889, 87.5th percentile 0.95370, 10th percentile 0.80626 (full precision in `selection_log.json`). The bottom tenth held 25 cases, 17 over-calls and 8 under-calls, so both kinds were available.
- **Slot 4(b) used its stated fallback** (second-smallest whole tumor), because 0 of the 250 eligible cases lack enhancing tumor (Limitations).
- **Tie handling, corrected the same day (found by Debraj):** the median of 250 scores is the average of the two middle scores, so `00477` and `00526` are exactly equally far from it, but the computer gave distances differing in the 13th significant digit and put `00526` first. Step 3 puts the lower case number first. The script now rounds distances to 12 decimal places before comparing (the smallest real gap between two different eligible scores is 4.1 × 10⁻⁷, far above that). Rerun: the same 12 cases in the same groups and the same final 8; only the order inside group 1 changed (`00477`, then `00526`). No score, list or rule changed.
- **Fetch:** the 60 files of the 12 (120.9 MB) were copied out of the Kaggle copy by a private CPU-only run (`kaggle/14_fetch_shortlist/`) to `C:\BrainTumorData\cases`. `scripts/14_check_fetched_cases.py` (`results/demo_selection/kaggle_files_check.json`): all 60 arrived unchanged, all 60 have the MD5 that TCIA's `.sums` list gives, each case's 4 scans, reference and AI prediction share one grid, one affine and orientation L, P, S, no scan is empty or holds impossible values, every reference holds only labels 0, 1, 2, 4 and equals, voxel for voxel, the copy the locked-test run scored.
- **Step 5, by eye:** Debraj opened each of the 12 in 3D Slicer 5.12.4, one at a time (`slicer_scripts/check_demo_case.py`), and checked for damaged slices, scans not lining up, and a reference not sitting on abnormal tissue inside the brain; the AI outline was not judged. All 12: files fine (`results/demo_selection/slicer_eye_checks.csv`). Notes: `00077`, "curved streaks on T1, much fainter on T1c, likely an MRI artifact such as patient motion; cause not confirmed" (its files match TCIA's MD5 list, so our processing did not cause it; not a file problem, scans left as they are); `00732`, small AI marks just outside the brain's edge. Counted for all 12 by `scripts/14_count_outside_brain.py` (`results/demo_selection/outside_brain_counts.csv`; "outside" = all four scans 0): AI voxels outside the brain in 4 cases (`00732` 626, all labelled edema, at most 4.1 mm from the brain; `00477` 75; `00006` 27; `01054` 1); **reference voxels outside the brain: 0 in all 12.** Nothing was removed or changed.
- **Drops: none. Final 8, confirmed by Debraj on Dec 19, 2026:** `00477`, `00526` (typical), `00077`, `00006` (good), `00021` (under-call failure), `00753` (over-call failure), `01054` (smallest tumor), `00732` (fallback slot). Reserves: `01074`, `01085`, `00621`, `00605`. By source collection: UCSF-PDGM 7, UPENN-GBM 1. Recorded with descriptions and citations by `scripts/14_record_demo_cases.py` in `results/demo_cases.csv`. (Dec 19, 2026, at Debraj's request, before the descriptions were shown on the site: the descriptions were regenerated with Dice to 3 decimals, as `docs/METRIC_RULES.md` 5 says, instead of 2; only the description column changed. Each case's `case.json` and `cases.json` carry them; the 48 web scan and outline files were re-made and are byte-for-byte unchanged.)
- **TCIA's own files (Dec 19, 2026):** Debraj downloaded the 8 case folders himself from the TCIA package with IBM Aspera in his own browser (40 files, 82,403,500 bytes; kept in `C:\BrainTumorData\tcia_cases`). `scripts/14_compare_tcia_kaggle.py` (`results/demo_selection/tcia_vs_kaggle.json`): every file has the MD5 TCIA's `.sums` list gives and sits in the expected collection folder; every file is byte for byte the Kaggle copy (same MD5); same shape, voxel size, affine and orientation (L, P, S); **all 357,120,000 voxels equal**. So the AI outline, made from the Kaggle copy, sits exactly on TCIA's displayed scans. The check was tested on a scratch copy with one voxel changed on purpose: it reported that file and 1 differing voxel and stopped. Debraj then opened each TCIA case in 3D Slicer, one at a time, with the same four checks: all 8 files fine (`results/demo_selection/slicer_eye_checks_tcia.csv`). Only these TCIA files are made into web files.

---

## 8. Scoring code and its checks (Session 12, Dec 18, 2026)

- **HD95** is implemented in `evaluation/metrics.py` (`edge_voxels`, `hd95`, `score_region`) exactly as `docs/METRIC_RULES.md` section 3 defines it, with the empty-region rules of section 4. scipy 1.18.1 (`ndimage.binary_erosion`, `ndimage.distance_transform_edt`) on the laptop.
- **Tests** (`evaluation/test_metrics.py`, 14 in total, all pass): identical shapes give HD95 0; two single voxels 3 voxels apart give 3 mm, and 6 mm with 2 mm voxels; a 10-voxel cube shifted by 2 gives Dice 0.8 (worked by hand) and the same HD95 as a slow brute-force version that measures every pair of edge points (also with unequal voxel sizes); two irregular random shapes match the brute-force version; a solid 4 × 4 × 4 cube has 56 edge voxels; the four empty-region rules; the penalty is 373.128 mm.
- **Cross-check with MONAI** (Kaggle run `btv-12-monai-check`, `results/pipeline_checks/session12_monai_check.json`): on the first 5 seen cases (15 regions, all present in both outlines), our `metrics.py` as committed (SHA-256 `2de9cd8c…`) and MONAI 1.4.0's `compute_dice` and `compute_hausdorff_distance(percentile=95, directed=False)` agree to within 3 × 10⁻⁸ in Dice and 6 × 10⁻⁵ mm in HD95 (MONAI calculates in 32-bit numbers, which explains the last digits).
- **Cross-check with MONAI on the locked test** (as `docs/METRIC_RULES.md` 3 requires; Kaggle run `btv-13-monai-check-locked`, `results/pipeline_checks/session13_monai_check_locked.json`): the 5 locked-test cases with the lowest case IDs (`00000`, `00002`, `00006`, `00011`, `00014`; 15 regions, all present in both outlines), predictions read from the locked-test run itself. Largest differences 2.7 × 10⁻⁸ in Dice and 4.4 × 10⁻⁷ mm in HD95. "Our" values in that report equal `results/locked_test/metrics_per_case.csv` exactly, and the report's `metrics.py` fingerprint equals the committed file.
- **Scoring a whole run:** `scripts/score_run.py` scores every case in a frozen list, stops if a prediction and its reference are not on the same grid, and records any missing case. On the 20 seen cases (`results/seen_sanity/metrics_per_case.csv`; optimistic, not the result) every case scored; HD95 was mostly 1–12 mm, with a WT outlier of 46.8 mm (`01480`) and the 373.13 mm penalty for the two ET false alarms.
- **Dry run:** the batch script (`kaggle/run_cases_template.py`) was first run on the 20 seen cases in Session 10 (PLAN.md asked for 5), with every check passing, before it was used on the locked test set.

---

## 9. The viewer (Session 16, Dec 18, 2026)

- **Tools and versions:** Vite 8.4.4 (runs the site on the laptop and packs it for the web), NiiVue 0.69.0 (draws the scans with the graphics card through WebGL; BSD-2-Clause licence). Installed with exact versions in `site/package.json`; Node 26.13.1, npm 11.20.0. NiiVue 1.0 exists only as release candidates (1.0.0-rc.304 on Dec 18, 2026), so the stable 0.69.0 is used. NiiVue functions were checked against the type definitions shipped in the 0.69.0 package, not from memory.
- **Where scans come from during development:** `C:\BrainTumorData\web_dev`, served only by the development server at addresses starting `/local-data/` (a small plugin in `site/vite.config.js`, active only for `npm run dev`). A test build (`vite build`, Dec 18) contained no scan files.
- **First check:** seen case `BraTS2021_00106` (T1c), four views (axial, coronal, sagittal, 3D). The crosshair readout in mm matches the file header (file column 90 gives x = −90 mm). NiiVue reorients every scan internally, so its voxel numbers differ from the file's; they are not shown. NiiVue's default display is neurological convention (the patient's left on the screen's left); the switch to radiological convention and the proof against 3D Slicer are Session 18.
- **Outlines (Session 17):** the page loads the AI and reference label maps, refuses them unless they sit on the scan's exact grid and hold only labels 0, 1, 2 and 4, and computes one colour layer from them (regions built as in `evaluation/metrics.py`). One outline: the innermost region switched on decides the colour (WT blue `#338ced`, TC orange `#e76624`, ET aqua `#00a888`). Both, compared: blue = reference only, orange = AI only, aqua = agree, over the regions switched on. The three colours are the first three of a validated categorical palette and passed its colour-blind check against black (worst pair: 12.8 ΔE under deuteranopia simulation, target ≥ 8). Check: on seen case 00106 the number of voxels of each colour equals the count from Python, exactly.
- **"Both, compared" now compares exactly one region** (Dec 18, 2026, audit finding F04). Before, it compared the union of the regions switched on; since ET lies inside TC and TC inside WT, with all three on that union is just WT, so a voxel the AI calls tumor core and the reference calls enhancing tumor was coloured "agree". The visitor now picks one region (WT, TC or ET) for the comparison, and the legend's first line names it ("Comparing: Tumor core (TC)"). The several region switches stay for a single outline; with none switched on the legend says "No overlay selected". The colour rules moved to `site/src/regions.js` and are checked by `site/test/regions.test.mjs` against a hand-written truth table for all 48 comparison cases (4 AI labels × 4 reference labels × 3 regions) and all 32 single-outline cases (`npm --prefix site test`); the old rule disagreed with that table in 19 of the 32 TC and ET label pairs. On locked-test case 01558 (kept on this laptop only, with a blank stand-in scan, because the locked-test run kept no scans), the page's colour counts equal Python's exactly: ET comparison 0 reference only, 468 AI only, 0 both; TC 0, 14,272, 0; WT 591, 7,629, 65,752. Seen case 00106 still gives the counts above.

---

## 10. Locked-test results, read honestly (Session 13, Dec 18, 2026)

Every number below is read from files in `results/`; the files keep full precision. This is a pretrained model (not trained by us) scored on 399 held-out cases from a public dataset, against expert-approved reference outlines.

- **Completeness:** 399 of 399 cases scored, none missing (`results/locked_test/scoring_completeness.json`); every reference held only labels 0, 1, 2, 4; every scan has 1 mm voxels. Scored once, on the laptop, by `scripts/score_run.py` under `docs/METRIC_RULES.md` as approved. No undefined values: under the approved rules every case gets a Dice and an HD95 in every region.
- **Files:** `results/summary.json` (mean ± SD, median, IQR, min, max, case-type counts; all cases and reference-present cases), `results/summary_all_vs_present.csv`, `results/summary_by_institution.csv`, `results/summary_by_source.csv`, `results/held_out_vs_seen.csv`, `results/worst_20_cases.csv`, `results/figures/dice_histograms.png`.
- **Two views and the extra count:** `results/summary_all_vs_present.csv` puts all 399 cases next to the cases whose reference region exists (WT 399, TC 397, ET 397). The two TC/ET false alarms (01179, 01558) carry the 373.13 mm penalty, so mean HD95 drops from 8.2 to 6.3 mm (TC) and 7.3 to 5.4 mm (ET) without them; medians hardly move. An extra count, added after seeing results (`docs/METRIC_RULES.md`, "Changes after approval"), shows cases where both outlines exist but share no voxel: WT 1, TC 2, ET 3 (`results/summary.json`).
- **By institution:** `results/summary_by_institution.csv`, 8 groups as used in the split, every statistic of `docs/METRIC_RULES.md` 5, with patient counts; 3 groups have under 5 cases and are marked too small to compare. Differences between groups may reflect case mix or repeated scans and say nothing about a hospital's quality. The 10-label table `results/summary_by_source.csv` is kept.
- **The long left tail:** in every region the mean is below the median, and the histogram has a few cases far to the left of the main peak. Most cases score high; a small number of failures (Dice under 0.5 in 7 WT, 21 TC and 16 ET cases) pull the mean down. That is why the median and IQR are reported beside the mean. The histogram marks each case below 0.5 with a tick, because bars only one case tall were hard to see.
- **Checks for a bug, because the held-out averages are higher than the seen-case averages** (section 6): pairing each prediction with a *different* case's reference gives Dice about 0 (so files are matched to the right cases); no prediction file is a copy of its reference; all 399 cases are `new_in_2021`, and none of their patients is in the seen or earlier-year groups. MONAI's own functions give the same scores on the 5 lowest-numbered locked-test cases (`results/pipeline_checks/session13_monai_check_locked.json`). None of these found a fault. Possible reasons for the difference are in the Limitations below; none has been tested.

### 10.1 Five of the worst cases (measurements only; no medical cause is guessed)

The 5 lowest case scores (mean of the three Dice values) in `results/worst_20_cases.csv`, a rule fixed before looking. Measured by `scripts/13_describe_worst.py` (`results/worst_5_measurements.csv`). Each case's outlines were also drawn on the slice where the WT outlines disagree most; those pictures are kept outside the repo in `C:\BrainTumorData\figures`.

- **01628** (UCSF-PDGM_Additional): the two outlines share no voxels in any region. AI WT 12,885 voxels in 4 pieces, reference WT 2,808 in 1 piece; their centres are about 49 mm apart. It is the later scan of the same patient as 00753 (`BraTS-GLI-00753`). Checked further in 10.2.
- **00753** (UCSF-PDGM): the AI's WT (56,862 voxels, 10 pieces) is about 8 times the reference's (6,880, 3 pieces); it covers 2,584 of the reference voxels, so Dice is only 0.081; centres 78 mm apart.
- **00621** (UCSF-PDGM): WT partly agrees (Dice 0.43); the AI's tumor core is in a different place (no shared voxels, centres 45 mm apart); the AI marked a single ET voxel where the reference has 3,792.
- **01179** (Collection 5): WT agrees well (Dice 0.83), but the reference has no TC or ET, while the AI marks 16,888 TC voxels including 813 ET: the two TC/ET false alarms in the locked set.
- **01558** (UCSF-PDGM_Additional): WT agrees very well (Dice 0.94), but the reference has no TC or ET, while the AI marks 14,272 TC voxels including 468 ET. A case where the outer outline looks convincing and the inner regions fail.

### 10.2 Case 01628 checked: the files belong together (Dec 18, 2026)

Because the two outlines share no voxel, the case's files were checked before describing it (independent audit, Dec 18, 2026). Nothing was re-run and nothing was tuned. A private CPU-only Kaggle run (`kaggle/13_check_01628/`, no internet) copied the case's five files out of the Kaggle archive; `scripts/13_check_01628.py` checked them on the laptop (`results/pipeline_checks/session13_check_01628.json`). Pictures are kept outside the repo in `C:\BrainTumorData\figures` (`session13_BraTS2021_01628_*_centre.png`).

- **Same case, confirmed three ways:** all five files (T1c, T1, T2, FLAIR and the outline) have the MD5 that TCIA's own list gives for `BraTS2021_01628`; the reference outline the locked-test run saved equals TCIA's outline in every voxel; and the four scans, the reference and the AI prediction share one grid and one affine (axis codes L, P, S). So the zero overlap is not caused by mixed-up files.
- **What the numbers show:** the reference outline is one small piece (2,808 voxels, 2.8 mL), about 22 mm toward the patient's right from the brain's centre and about 32 mm below it. Inside it, the part marked enhancing tumor (800 voxels) is among the brightest voxels of the brain on T1c (median at the 99th percentile). The AI's whole-tumor outline (12,885 voxels in 4 pieces, the largest 11,315) is on the other side, about 20 mm toward the patient's left from the centre, and lower still (about 55 mm below the centre). It is bright on FLAIR (91st percentile) but not on T1c (44th percentile); its 311 enhancing-tumor voxels are not especially bright on T1c (62nd percentile). The closest the two whole-tumor outlines come is 19.6 mm.
- **What is visible** (axial slices through the centre of each outline, T1c and FLAIR): at the reference's centre, the blue outline surrounds a small area with a very bright spot on T1c, on the screen's left (patient's right); the AI outline appears on the same slice only as a small separate area on the other side. At the AI's centre, near the bottom of the scanned brain, the orange outline covers a large part of one side, in an area with a folded, striped pattern; by eye it does not look clearly different from the matching area on the other side on either scan.
- **Not concluded:** why the model outlined this area and missed the reference's is not known, and no medical cause is suggested.

---

## 11. Web files (Session 15 Half B, Dec 19, 2026)

`scripts/prepare_web_case.py` turns one confirmed demo case into web files in `C:\BrainTumorData\web_dev\<case>\` (outside the repo), reading only TCIA's own files (Session 14) and the locked-test AI prediction.

- **Scans** (T1c, T1, T2, FLAIR): for each scan, the 99.5th percentile of its brain (non-zero) voxels is the "top"; values are cut off at the top, scaled to 0–255, rounded and stored as 8-bit. Background stays 0. The header is the TCIA file's own, so the affine, qform and sform are copied unchanged; `cal_min` 0 and `cal_max` 255 tell viewers the display range; the header's description field says it is an 8-bit web copy. What is lost: fine brightness steps, and detail among the brightest 0.5% of brain voxels. The 99.5th percentile, the same for every scan of all 8 cases with no per-case changes, is a display choice **approved by Debraj on Dec 19, 2026**; it is not a scoring rule, and no score is computed from these files (all scores came from the original files). The Results & Methods page says so.
- **Outlines:** TCIA's reference and the AI's label map, copied exactly as 8-bit (values 0, 1, 2, 4), written with the T1c header so all six files share one affine.
- **`case.json`:** scores per region (from `results/locked_test/metrics_per_case.csv`, full precision), group, description, source collection and citation (from `results/demo_cases.csv`), the clip values, and a plain statement of what was changed from TCIA's files (CC BY 4.0 asks for this).
- **Checks in code, after re-reading every written file:** same shape, affine, qform, sform and their codes as the original; same orientation codes; values equal to the conversion recomputed independently; background still 0; correlation with the original inside the brain above 0.99 (a flip or shift would scramble it); outlines equal in every voxel. A second, independent reader, 3D Slicer 5.12.4 (`slicer_scripts/check_web_case.py`, run without a window), found every web file's voxel-to-patient matrix equal to the original T1c's, the reference equal in every voxel, and the same tumor centre in mm.
- **First case, `BraTS2021_00477`** (`results/web_cases/BraTS2021_00477_prepare_report.json`, `..._slicer_check.json`): all checks pass; correlations 0.9969 (T1c), 0.9953 (T1), 0.9998 (T2), 0.9996 (FLAIR); about 8,300 brain voxels per scan (0.5%) clipped to 255, and 4 T2 brain voxels rounded down to 0. Sizes in bytes: `ai_labels.nii.gz` 35,794, `case.json` 3,063, `flair.nii.gz` 1,655,934, `reference_labels.nii.gz` 34,309, `t1.nii.gz` 1,443,175, `t1c.nii.gz` 1,464,634, `t2.nii.gz` 1,491,533; total 6,128,442, against 11,327,707 for TCIA's five originals.
- **The scan check was changed after it failed (Dec 19, 2026, approved by Debraj).** The first version required the 8-bit scan to correlate above 0.99 with the *original* scan inside the brain. On the other 7 cases it failed for the T1c of `00077` (0.9898), `00006` (0.9852) and `00021` (0.9875); all their other checks passed. Cause: these T1c scans have a long tail of very bright voxels (in `00006` the brightest is about twice the clip level), and clipping that tail, which is intended, lowers the correlation with the unclipped original. Against the clipped original the three correlated at 0.99994–0.99996, and the brightness order was kept. The first-run reports, failure included, were committed as they were (`f30c8b5`). The check now requires (a) correlation above 0.999 with the **clipped** original and (b) the brightness order kept (sorting brain voxels by original brightness, the 8-bit values never go down; ties from rounding and clipping allowed); the raw correlation is still reported. The conversion was not changed.
- **The new check was tested on damaged scratch copies** of `00477`'s web T1c (`scripts/15_test_web_checks.py`, `results/web_cases/check_self_test.json`): a good copy passes everything; a left-right flip (correlation with clipped original 0.32) and a one-voxel shift (0.89) both fail the correlation and order checks (and the exact-value and background checks); a wrong affine (left and right swapped in the header) fails the position and orientation checks. The scratch copies were made in `C:\BrainTumorData` and deleted.
- **All 8 cases rerun with the changed script:** all checks pass, and all 48 web image files (4 scans and 2 outlines × 8) have the same SHA-256 as in the first run, so the web files did not change. 3D Slicer's independent check (above), run without a window on all 8 cases (Dec 19, 2026; `results/web_cases/<case>_slicer_check.json`): every web file's voxel-to-patient matrix equals the original T1c's, the reference equals TCIA's in every voxel, and the tumor centre is the same in mm, in all 8.
- **How much enhancing tumor is pure white** on the web T1c (asked for by Debraj): the share of reference ET voxels at 255.

| Case | Web files, bytes | T1c raw correlation (reported only) | T1c correlation with clipped original | Reference ET voxels pure white on web T1c |
|---|---|---|---|---|
| `00477` | 6,128,728 | 0.9969 | 0.999959 | 1,720 of 46,160 (3.7%) |
| `00526` | 6,965,883 | 0.9980 | 0.999959 | 4,990 of 33,037 (15.1%) |
| `00077` | 6,257,567 | 0.9898 | 0.999960 | 668 of 36,917 (1.8%) |
| `00006` | 5,360,074 | 0.9852 | 0.999951 | 1,974 of 26,448 (7.5%) |
| `00021` | 5,125,901 | 0.9875 | 0.999937 | 0 of 6,769 (0.0%) |
| `00753` | 5,439,965 | 0.9971 | 0.999980 | 426 of 2,298 (18.5%) |
| `01054` | 5,209,413 | 0.9942 | 0.999976 | 10 of 2,771 (0.4%) |
| `00732` | 4,828,629 | 0.9947 | 0.999950 | 0 of 2,402 (0.0%) |

  Total for the 8 cases: 45,316,160 bytes.
- **Debraj's check by eye (Dec 19, 2026), 00477:** with the original T1c underneath and the 8-bit web T1c on top at half strength, he faded between them in all three views; nothing moved, jumped or flipped (`results/web_cases/slicer_eye_checks_web.csv`).

## Limitations (notes for the Limitations section, Session 27)

- **The full evaluation runs on the Kaggle copy** of the BraTS 2021 training data (`docs/DATA_ACCESS.md` 8.4), not on files downloaded from TCIA. Only the 8 demo cases are compared value by value with TCIA's own files (Session 14). The checksum comparison of the whole Kaggle copy with TCIA's list is a secondary check, because TCIA said Aspera checksums "have occasionally been unreliable". (Added Nov 19, 2026, at Debraj's request.)
- **The leakage check trusts the organisers' records.** For private-collection cases (351 with no earlier TCIA copy) there is no public patient ID, so "this patient was not in BraTS 2018" rests on the organisers' mapping file alone; check B can confirm the source but not the patient's identity.
- **The reference outlines started as computer output** and were then corrected and approved by experts (`docs/DATA_ACCESS.md` 6.4).
- **`seen_sanity` scores may be optimistic** (cases from the BraTS 2018 set used to develop the model; their individual training assignments are unknown) and are never presented as the result.
- **Our averages are higher than the model card's, but this does not show better performance** (added Dec 18, 2026). Locked test: mean Dice WT 0.908, TC 0.892, ET 0.854 (`results/summary.json`); the model card reports 0.9026, 0.8559, 0.7905 on the authors' own 42-case BraTS 2018 validation group. The cases differ (different patients, hospitals and years), the reference outlines differ (BraTS 2021 outlines were re-made and approved again in 2021), and our scoring rules are our own. The two sets of numbers cannot be compared as a contest.
- **The test patients are new, but not every hospital is** (added Dec 18, 2026). 172 of the 399 locked-test cases come from the University of Pennsylvania (`UPENN-GBM` 115 and `UPENN-GBM_Additional` 57), which also supplied 88 of the 285 BraTS 2018 cases used to develop the model (`data_lists/case_status.csv`). No test patient was in BraTS 2018, but scans from that hospital were, so the result says less about how the model would do at a hospital it has never seen.
- **The held-out averages are higher than those of the 20 sanity cases; the two groups differ in several ways, and no cause has been tested** (added Dec 18, 2026). Mean Dice WT 0.908 vs 0.892 and ET 0.854 vs 0.774 (`results/held_out_vs_seen.csv`). Differences that can be measured: the 20 are a small group, all from different source collections (TCGA-GBM 7, UPENN-GBM 6, TCGA-LGG 5, Collection 4 2; the locked test has no TCGA or Collection 4 case); 3 of the 20 (15%) have no enhancing tumor in the reference, against 2 of 399 (0.5%); and their median reference whole tumor is smaller (61,355 voxels against 92,500). Counting only cases whose reference has an enhancing tumor, mean ET Dice is about the same (0.852 vs 0.858). The sanity ET mean is 0.7619 over 19 cases under the Session 10 rule (both-empty left out) and 0.7738 over 20 under the approved rule (both-empty counts as 1); the change comes from the scoring rule alone.
- **No eligible demo case lacks an enhancing tumor** (checked Dec 18, 2026). The only two locked-test cases whose reference has no enhancing tumor are `01179` (Collection 5) and `01558` (UCSF-PDGM_Additional), and neither has `source_in_tcia` = `yes`. Of the 250 eligible cases, none lacks one. So step 4(b) of the approved demo rule (section 7) will use its stated fallback, the second-smallest whole tumor, under the rule's usual "one person once" condition. The rule is not changed. The demo is a selected teaching set, and an absent region can be explained without showing such a case. (Applied Dec 19, 2026: slot 4(b) is `00732`, section 7.1.)
- **7 of the 8 demo cases come from one collection** (added Dec 19, 2026, at Debraj's request). The final 8 are 7 UCSF-PDGM cases and 1 UPENN-GBM case (`results/demo_cases.csv`), chosen by the approved rule. They do not represent all the sources in the locked test (which also has CPTAC-GBM, ACRIN-FMISO-Brain and six groups with no named TCIA collection), so the demo shows what the model does on mostly one hospital's scans; the headline numbers come from all 399 cases.
