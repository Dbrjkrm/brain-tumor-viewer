# PLAN.md: Brain Tumor Viewer

Written Nov 16, 2026 by the planning session (AI-assisted) from PROJECT_BRIEF.md and two rounds of questions with Debraj.

**Wording note (Dec 16, 2026).** AI tool and model names in this file were replaced with generic terms: "the AI assistant" for the AI coding assistant, "the build model" for the model used in build sessions, "the review model" for the stronger model used for planning and reviews, and "the project rules file" for the standing-rules file, now `docs/PROJECT_RULES.md`. Nothing else changed; the original wording is in the Git history.

**How to use this file.** Start each build session with "Do session N from PLAN.md". Tick the boxes at the end. If a session is not finished, leave its boxes unticked and finish it in the next buffer session. Never skip ahead past an unticked box without writing why in the Session log at the bottom.

---

## 1. The project in one paragraph

A free, open-source website where anyone can open 8 real brain MRI cases, see an AI model's outline of the tumor in 3D and in slices, and compare it to the expert-approved outline. The model is a pretrained one (not trained by me), evaluated on several hundred cases it has never seen, with Dice and HD95 reported honestly, including failures. Research and education only, not for diagnosis.

## 2. Target dates (a pace guide, not deadlines)

**No hard deadline (Debraj, Dec 18, 2026).** This is a personal project he wants to do, not a school assignment, and nothing happens if a date is missed. The dates in this file, including Jan 31, 2027, are self-set targets. They show how fast to move so the project does not drag on longer than it needs to. If a date slips, move it and carry on. Never cut rigor or understanding to hit one. Only outside dates, such as exams and travel, are truly fixed.

| Dates | What happens |
|---|---|
| Mon Nov 16 – Wed Dec 9 | Core build: data, leakage check, inference, evaluation, viewer |
| Thu Dec 10 – Fri Dec 18 | Exam period. Light work only: review and writing, no new concepts. Exam days (Dec 11, 12, 13, 18) are optional |
| Sat Dec 19 | Aim: site feature-complete. Anything unfinished moves to January |
| Sun Dec 20 – Tue Dec 22 | Main review |
| Dec 23 – Jan 9 | Thailand. Zero planned work |
| Sun Jan 10 – Sun Jan 31 | Review fixes, MedMNIST warm-up, stretch goal (if chosen), polish, write-up, full checkpoints |
| Thu Jan 28 | Short final check |
| Sun Jan 31 | Target finish (self-set; can move) |
| Feb 1 – 14 | Outreach (checklist in section 9; outside the build scope) |

**Changed Nov 30, 2026 (Debraj's decision): exams come first.** All project work is paused from Nov 21 until exams end on Fri Dec 18 (MAT135 make-up test Fri Dec 4; CHM110 last). Nothing from Session 6 onward is done yet. Catch-up is Sat Dec 19 – Tue Dec 22, full days at home: Sessions 6–18 (see the block before Session 31). Sessions 19–34 move to January and are re-planned at Session 35 (Jan 10). Jan 31 was always a self-set target, not a real deadline; finishing in early-to-mid February is fine. Grades come before this project.

Session shape: 1 hour, split into Half A and Half B (30 minutes each, around Fajr). Each half ends at a natural stopping point. On days with 1.5–2 hours, use the extra time on the "If you have extra time" list in section 8, or start the next session's Half A.

Every Sunday is a **buffer session**: finish anything unticked from the week. If nothing is unticked, do an item from the extra-time list or rest.

## 3. What the planning session verified

| Claim in the brief | Finding | Source |
|---|---|---|
| Model: MONAI `brats_mri_segmentation`, SegResNet, trained on BraTS 2018 | Confirmed. Bundle v0.5.4, Apache 2.0 licence. Developed on the 285 BraTS 2018 training cases: 200 training, 42 validation, 43 testing, assignments not published (corrected Dec 18, 2026, audit F01) | Bundle README and metadata.json |
| Input: T1c, T1, T2, FLAIR. Output: WT, TC, ET | Confirmed. Input order is T1c, T1, T2, FLAIR. Output channel order is **TC, WT, ET** (not WT first) | metadata.json |
| Dice about 0.90 WT, 0.86 TC, 0.79 ET | Confirmed as reported: 0.9026 / 0.8559 / 0.7905. But measured on the authors' **own 42-case split** of the 285 cases, not the official BraTS validation set | Bundle README |
| BraTS 2021 on TCIA is CC BY 4.0 | Confirmed for the challenge NIfTI package, which includes the labels. Scans are brain-extracted | TCIA collection page (version of 2023-08-25) |
| A BraTS-to-TCIA crosswalk exists | Confirmed: `BraTS2021_MappingToTCIA.xlsx`, small direct download | TCIA collection page |

Source links:
- https://huggingface.co/MONAI/brats_mri_segmentation
- https://github.com/Project-MONAI/model-zoo/tree/dev/models/brats_mri_segmentation
- https://www.cancerimagingarchive.net/analysis-result/rsna-asnr-miccai-brats-2021/ (DOI 10.7937/jc8x-9874)
- https://www.synapse.org/Synapse:syn25829067 (BraTS 2021 on Synapse)

**Not verified yet (each has a hands-on check in a session):**
- ~~The exact name and columns of the mapping file.~~ Answered in Session 2: `BraTS2023_2017_GLI_Mapping.xlsx` (Synapse syn51615438, in the BraTS 2023 project, not the 2021 one). Columns in `docs/DATA_ACCESS.md` 8.3.
- ~~Whether the TCIA Aspera package lets you download single cases.~~ Answered in Session 2: single files can be selected in the browser listing; an actual transfer (needs the Aspera client) is tested in Buffer B1.
- NiiVue's left-right handling and phone performance. Checked in Sessions 18 and 34.
- Current free GPU limits on Kaggle and Colab. Kaggle answered in Session 3: the account shows 30 GPU hours a week, usable only after phone verification (done by Debraj, confirmed Nov 19, 2026; first GPU run is Session 7). Colab was not checked; it is the fallback and is checked only if Kaggle fails.
- The bundle's exact inference settings (normalisation, sliding window). Read from `inference.json` in Session 7.

## 4. Where the brief was wrong or unrealistic

1. **"Verify these Dice numbers yourself" cannot be done exactly.** The authors' 200/42/43 split is made at run time without a properly fixed seed and the case IDs are not published. So nobody can re-run their validation set. What we do instead: run the model on about 20 cases it has certainly seen (BraTS 2018 training cases), as a pipeline sanity check. Those numbers are optimistic by design and are labelled that way.
2. **The split being unrecoverable means all 285 BraTS 2018 training cases count as "seen".** We cannot use the authors' 43 "test" cases as held-out data.
3. **The TCIA crosswalk alone does not prove a case is unseen.** It maps BraTS 2021 IDs to TCIA IDs, not to BraTS 2018 IDs. The plan uses two independent checks (section 5.3).
4. **The TCIA download is a single 142 GB Aspera package.** It will not be downloaded to the laptop. Heavy data stays in the cloud.
5. **"Never commit scan files to Git" conflicts with static hosting.** The 8 demo cases must live somewhere public. Decision in section 5.6: a separate small data repo. Debraj confirmed this on Nov 16, 2026.
6. **"Expert outline" needs careful wording.** The BraTS 2021 labels were, as I understand the BraTS 2021 paper, produced by fusing earlier algorithms' outputs and then manually refined and approved by neuroradiologists. Session 2 confirms this in the paper. The site should say "expert-approved reference outline", not "drawn by hand by an expert".
7. **HD95 has undefined cases.** Some tumors have no enhancing region. The rule for those cases must be written down before any results are seen (Session 11).
8. **3-hour sessions and 2–4 hours/week** are replaced by daily 1-hour sessions, per Debraj's update.
9. **The Colab notebook deliverable** will need the reader's own Kaggle or Synapse login to fetch the data. That is normal for BraTS and gets stated in the README.
10. **Phone support** stays a nice-to-have. 3D volume rendering on a phone may be slow; slices should work.

## 5. Answers to "Questions the plan must answer"

### 5.1 Which viewer: NiiVue

| | NiiVue | vtk.js | three.js |
|---|---|---|---|
| Built for NIfTI brain scans | Yes | Partly | No |
| Slices and 3D in one synced canvas | Built in | Build it yourself | Build it yourself |
| Overlays (tumor on brain) | Built in | Possible, more code | Build it yourself |
| Beginner readability | A few dozen lines | Steep | Very steep for medical data |
| Phone | Runs where WebGL2 runs; to be tested | Heavy | Depends on what you build |

Choice: **NiiVue**, in a plain **Vite + JavaScript** site with no framework (no React). Reason: the least code Debraj has to be able to explain. Hosting: **GitHub Pages**. Build sessions must check NiiVue's current docs rather than rely on memory of its API.

### 5.2 Volume sizes, compression, hosting

- One BraTS volume is 240 × 240 × 155 voxels. Each case has 4 scans plus a label map. Expect roughly 10–15 MB per case as downloaded (compressed). Measure in Session 3.
- For the web: convert each scan to 8-bit (0–255) after clipping extreme intensities, and save as `.nii.gz`. Expect roughly 1–2 MB per scan. Label maps compress to well under 1 MB.
- 8 cases × (4 scans + AI mask + expert mask) is expected to be 50–100 MB total. The site loads one case at a time, and loads T1c first.
- GitHub Pages limits: 100 MB per file, about 1 GB per site. We are far below both.

### 5.3 Leakage: which cases count as held out

A case is **held out** only if it passes both checks:

- **Check A (ID mapping):** in the BraTS 2021-to-earlier-years mapping file, the case has no ID in any earlier BraTS year (2017–2020). This is stricter than "not in 2018" and also protects against the same patient appearing twice.
- **Check B (source collection):** using the TCIA crosswalk and `NotPreviouslyInTCIA.csv`, record which institution or collection each case came from. Report results by source, and confirm no held-out case traces to a TCIA subject that appears in the BraTS 2018 TCGA-GBM/LGG lists.

If the mapping file for Check A cannot be obtained, the fallback is Check B alone, restricted to collections that were not part of BraTS 2018 at all, with that limitation stated on the Methods page.

The held-out pool is then split once, with a recorded random seed, stratified by source:

- **Locked test set** (about 400 cases, or 60% of the pool if it is smaller than expected). All headline numbers and all demo cases come from here. It is never used to tune anything.
- **Development pool** (the rest). Reserved for the fine-tuning stretch goal and for v2.

The ID lists are committed to Git **before** any inference on them. Only IDs, never scans.

### 5.4 Does inference fit on a free GPU

Expected yes. SegResNet is small, and one case should take seconds on a free T4. About 400 cases should take 1–2 hours as an unattended Kaggle run. **Primary platform: Kaggle** (BraTS 2021 is already hosted there as a dataset, and the weekly GPU quota is predictable). Fallbacks, in order: Colab free tier; CPU inference on Kaggle (minutes per case, run overnight on fewer cases); one month of Colab Pro (within budget).

### 5.5 Data route (brief question 9)

- **Licence we rely on for public display:** TCIA's CC BY 4.0 release, with full attribution (dataset DOI, the three BraTS papers, six source-dataset citations, the TCGA acknowledgement sentence).
- **Where compute reads the data:** a cloud copy (the Kaggle-hosted BraTS 2021 dataset, or the official Synapse copy pulled straight into the cloud notebook).
- **The gap to close in Session 2:** show that the files we display are the same files TCIA licenses. First choice: download only the 8 demo cases from the TCIA package and compare checksums. If the package is all-or-nothing, ask the TCIA helpdesk to confirm in writing, and record the answer in `docs/DATA_ACCESS.md`.
- **Changed Nov 19, 2026 (agreed with Debraj).** The 8 demo cases are downloaded straight from the TCIA package (single files can be selected) and only those files are displayed. Kaggle is for compute only. Each of the 8 is compared value by value with its Kaggle copy (grid, orientation header, every voxel), which shows the AI outline (made from the Kaggle copy) sits exactly on the displayed scan. The Kaggle-vs-TCIA checksum comparison in Buffer B1 becomes a secondary check, because TCIA said Aspera checksums "have occasionally been unreliable"; the 3D Slicer check by eye in Session 14 is the main check that the files look right. The full evaluation still runs on the Kaggle copy; that is stated as a limitation.
- **Synapse terms:** read them in Session 2 and write down what they say about redistribution. If they forbid redistributing files obtained through Synapse, the displayed files must come from TCIA or from a copy shown to be identical.

### 5.6 Where the demo files live

A second public repo, `brain-tumor-viewer-data`, served by GitHub Pages. It contains only the 8 curated, web-compressed demo cases, their masks, metrics JSON, and a LICENSE/ATTRIBUTION file. The code repo `brain-tumor-viewer` contains **no scan files at all**. This is a narrow, deliberate exception to "no scan files in Git": the files are public, de-identified, CC BY 4.0, and a few MB each.

### 5.7 Case selection for the demo

Chosen by a rule written down before looking at pictures, to avoid cherry-picking: from the locked test set, 2 cases near the median Dice, 2 from the top quarter, 2 clear failures of different kinds (bottom tenth), and 2 chosen for variety (for example a very small tumor, or one with no enhancing region). Every pick is checked slice by slice in 3D Slicer. The Methods page says how they were chosen.

### 5.8 Metrics

Dice and HD95 for WT, TC and ET, per case. Reported as mean ± SD (as the brief asks) and also median with interquartile range, because HD95 is skewed. Number of cases, number of undefined cases and the rule used for them are always shown next to the numbers. Also reported: results by source collection, and the seen-case sanity numbers, clearly labelled as not held out.

### 5.9 Risks and the cut list

| Risk | Likelihood | Response |
|---|---|---|
| Mapping file not obtainable | Medium | Fallback in 5.3 |
| Cannot show displayed files match the TCIA release | Medium | Changed Nov 19, 2026: display TCIA's own files for the 8 demo cases, compared value by value with the Kaggle copy. Hosting question (U6) asked of TCIA (answered Nov 19, 2026, recorded Dec 19: TCIA cannot advise or assess; not permission, not a refusal), and UTM Library's copyright office asked by Debraj (sent Dec 19, 2026, waiting); site launch waits on both, the build does not. Dec 19, 2026, Debraj's decision: the project stops waiting on TCIA (not permission); real scans stay offline until (1) the UTM Library replies without an objection (U16), (2) the audit's "Needed before any public release" items are fixed (PLAN.md section 8: F05, F10, F11, F12, F18) and (3) Debraj approves going public |
| Kaggle GPU needs phone verification or quota runs out | Low | Colab; CPU run |
| Pipeline bug (wrong channel order, wrong labels) | Medium | Session 10 tests: seen-case sanity run and channel-swap test |
| Left-right flipped in the viewer | Medium | Session 18 proof against 3D Slicer; re-checked in the main review |
| Exams or travel eat more time than planned | High | Sunday buffers; Dec 19 is an aim, not a wall |
| Understanding falls behind the code | Medium | Daily three-sentence explain-back; 8 full checkpoints; a session does not count as done until the explain-back passes |

**Cut list, first to go at the top:**
1. Fine-tuning stretch goal
2. Custom domain
3. Phone support
4. 3D surface meshes for the tumor (keep volume overlay)
5. Results by source collection
6. Demo cases reduced from 8 to 5
7. MedMNIST warm-up

**Never cut:** the leakage check, the locked test set, correct metrics, two failure cases, left-right correctness, the disclaimer, attribution, and the explain-backs.

### 5.10 The stretch goal (fine-tuning)

**Does it fit in January with the Jan 31 target?** A small version fits, on two conditions: the site was feature-complete by Dec 19 (or within two sessions of it), and the main review produced at most three sessions of must-fix work.

- **Decision date: Wed Jan 13**, after the review fixes are triaged. **Latest safe date to say yes: Fri Jan 15.**
- **Planned stop: Sun Jan 24 (a scope limit, so the project does not drag on; it moves if the schedule moves).** If there is no finished, checked comparison by then, the stretch goal leaves v1 and is not mentioned in the write-up except as a next step.
- **What "small version" means:** fine-tune the pretrained model for a few epochs on the development pool, then compare it to the baseline on the same locked test set, case by case. Report it whatever the outcome, including "no improvement".
- If the answer on Jan 13 is no, Sessions 37–40 become the polish track instead.

### 5.11 Budget

Required spend: $0. Optional: a domain (about $15/year), one month of Colab Pro only if both free platforms fail.

---

## 6. Explain-back rules

- **Every session** ends with: "Explain today in three sentences": what we built, why, and one thing that could go wrong with it. The AI assistant corrects gently and asks one follow-up. About 5 minutes.
- **Full checkpoints (8)** are interviewer-style. The AI assistant plays a PI, asks the listed questions plus follow-ups, and Debraj answers without notes. The AI assistant then says plainly which answers were solid and which need work. Weak answers are written into the Session log and re-asked at the next checkpoint.

---

## 7. Sessions

From Nov 18, 2026 (Session 4 onward), the AI assistant does every step in the boxes below and runs every command, explaining as it goes; Debraj follows along. Steps only Debraj can do (sign-ins, accepting terms, phone verification, API tokens, sending email, approving a download over 2 GB) are listed together at the start of each session. See "How a session runs" in the project rules file. The explain-backs and full checkpoints are unchanged.

### Stage 0: Setup and data access

#### Session 1: Mon Nov 16. Project skeleton
Half A
- [x] Check whether this project folder is really syncing to OneDrive. If it is, decide with the AI assistant whether to move the repo to a non-synced folder (thousands of small build files sync badly)
- [x] `git init`, add `.gitignore` (node_modules, .venv, *.nii, *.nii.gz, data folders), first commit
- [x] Create the public GitHub repo `brain-tumor-viewer` and push

Half B
- [x] Create `C:\BrainTumorData` with a short README saying what belongs there
- [x] Add README.md stub with the not-for-diagnosis statement, and LICENSE (MIT for code, unless Debraj prefers another)
- [x] Confirm the data-repo decision in section 5.6 (confirmed by Debraj on Nov 16, 2026: yes, separate data repo)
- [x] Fill in the "Commands" section of the project rules file with what was actually run
- [x] Explain today in three sentences

Works when: the repo is visible on GitHub with README, LICENSE, PLAN.md, the project rules file and PROJECT_BRIEF.md.

#### Session 2: Tue Nov 17. Data route and licence gate
Half A
- [x] Read the TCIA BraTS 2021 page together. Write `docs/DATA_ACCESS.md`: licence, required citations, what is and is not allowed
- [x] Download the small files to `C:\BrainTumorData\meta`: `BraTS2021_MappingToTCIA.xlsx`, `NotPreviouslyInTCIA.csv` (well under 2 GB)
- [x] Open the TCIA Aspera package link and see whether single cases can be selected. Do not download anything large

Half B
- [x] On Synapse, find the file mapping BraTS 2021 IDs to earlier years. Record its exact name, location and columns. Download it (small)
- [x] Read the Synapse data-use terms. Record what they say about redistribution and public display
- [x] If single-case TCIA download is impossible, draft the TCIA helpdesk email (Debraj sends it himself). Single cases can be selected, but the email was drafted anyway for other reasons: `docs/TCIA_HELPDESK_EMAIL.md`. **Sent by Debraj on Nov 18, 2026**; waiting on TCIA's reply
- [x] In the BraTS 2021 paper (arXiv 2107.02314), find how the labels were made and note the exact wording
- [x] Explain today in three sentences

Works when: `docs/DATA_ACCESS.md` states the chosen route, what is still unconfirmed, and who was asked.

#### Session 3: Wed Nov 18. First look at a real case (in the cloud)
Half A
- [x] On Kaggle: confirm GPU access is enabled (phone verification if asked) and note the weekly quota shown in the account. Half done on Nov 16, 2026: quota noted (30 GPU hours a week); the account was not phone-verified yet. **Phone verification done by Debraj himself (some time before Nov 19); he confirmed it on Nov 19, 2026.** GPU access has not been tested with a run on purpose: Session 7 is the first GPU run
- [x] Find the hosted BraTS 2021 training dataset. Record its exact name, uploader and case count in `docs/DATA_ACCESS.md`
- [x] New notebook: list one case's files and their sizes

Half B
- [x] Load one case with nibabel. Print shape, voxel size, data type and the orientation codes
- [x] Plot one slice of each of the 4 scans and the label map. Print the label values present (expect 0, 1, 2, 4; if 3 appears instead of 4, note it)
- [x] Save the notebook to the repo under `notebooks/` (saved with its text outputs and without the scan picture)
- [x] Explain today in three sentences. Attempted on Nov 16, 2026 and not passed; repeated at the start of Session 4 on Nov 18, 2026 and passed (see the Session log)

Works when: Debraj can point at the four scan types and say what each label value means.

### Stage 1: The held-out list

#### Session 4: Thu Nov 19. Leakage check A (ID mapping)
Half A
- [x] Load the mapping file with pandas. Look at 10 rows together and explain each column
- [x] Count cases by "earliest BraTS year they appeared in"

Half B
- [x] Mark every BraTS 2021 training case as `seen_2018`, `in_earlier_year_not_2018`, or `new_in_2021`
- [x] Save `data_lists/case_status.csv` (IDs and status only; changed Nov 18, 2026, with Debraj's agreement, to add a `patient_id` column and to decide the status per patient). Check the totals add up to the dataset's case count
- [x] Explain today in three sentences

Works when: there is a table of counts per status that sums correctly.

#### Session 5: Fri Nov 20. Leakage check B and locking the test set
Half A
- [x] Join the TCIA crosswalk to `case_status.csv`. Add a `source` column (collection or institution, or "not in TCIA")
- [x] Look for contradictions: any `new_in_2021` case whose TCIA subject is in the BraTS 2018 TCGA lists. Resolve each one by treating it as seen. (Changed Nov 19, 2026, with Debraj's agreement: no outside TCGA list is downloaded; the check uses the TCIA crosswalk and the mapping file already on the laptop, plus a count of the 285 seen cases by source. Reason in the Session log)
- [x] Spot-check 5 cases by hand, end to end

Half B
- [x] Split the held-out pool into locked test set and development pool, stratified by source, with a recorded seed. Split by patient (`patient_id` in `case_status.csv`): both scans of a two-scan patient go on the same side (added Nov 18, 2026)
- [x] Save `data_lists/locked_test.csv`, `data_lists/dev_pool.csv`, `data_lists/seen_sanity.csv` (20 seen cases)
- [x] Commit and push the lists **now**, before any inference. Note the commit hash in `docs/METHODS_NOTES.md`
- [x] Explain today in three sentences

Works when: the three lists are on GitHub with a commit date earlier than any results.

#### Session 6: Sat Nov 21. FULL CHECKPOINT 1: data and leakage
Half A: checkpoint. Questions a PI would ask:
- [ ] What is BraTS, and where do these scans come from?
- [ ] What are the four MRI sequences and why does a tumor look different in each?
- [ ] What is data leakage, in one sentence, and why would it make your numbers look better than they are?
- [ ] How exactly did you decide a case was unseen? What would make that check wrong?
- [ ] Why can't you use the model authors' own test split?
- [ ] Why lock a test set before running anything?
- [ ] Under what licence are you showing these scans, and what do you owe in return?

Half B
- [ ] Write the "Dataset" and "Leakage check" paragraphs in `docs/METHODS_NOTES.md`, in Debraj's own words, the AI assistant editing only for accuracy
- [ ] Log weak answers in the Session log

#### Buffer B1: Sun Nov 22
Start-of-session list for Debraj (one-time, if not already done): ~~phone-verify the Kaggle account~~ (done; confirmed by Debraj Nov 19, 2026); ~~create a Kaggle API token~~ (done Nov 18, 2026); be ready to approve anything the IBM Aspera installer or download page asks of the browser.
- [x] Set up the Kaggle command-line tool in `.venv` and check it can see the account. Record its version. Done early, Nov 18, 2026: `kaggle` 2.2.5 (plus `six` 1.17.0), login works (see the project rules file)
- [x] Aspera test (moved from Session 2): install the IBM Aspera client, download `RSNA-ASNR-MICCAI-BraTS-2021.sums` (47.5 MB) and one 125 KB label file. Record the checksum type in `docs/DATA_ACCESS.md` (Dec 18, 2026: downloaded by Debraj in his own browser; MD5, confirmed; `docs/DATA_ACCESS.md` 8.5)
- [x] Compare the Kaggle copy's checksums against the `.sums` list (needs Session 3's Kaggle dataset; run through the Kaggle command-line tool). Record the result. (Dec 18, 2026: 6,255 of 6,255 NIfTI files match by MD5; `docs/DATA_ACCESS.md` 8.6) **Secondary check (changed Nov 19, 2026):** a mismatch is recorded and reported, but does not block launch; see section 5.5

### Stage 2: Running the model

#### Session 7: Mon Nov 23. Download the model and run one case
Half A
- [x] In the Kaggle notebook, install MONAI and download the bundle. Record bundle version and MONAI version (Dec 18, 2026: bundle v0.5.4 from MONAI's Hugging Face repo, pinned commit; MONAI 1.4.0 in a Python 3.11 environment with the bundle's exact versions; run as Kaggle scripts from the command line; `docs/METHODS_NOTES.md` 4.1–4.2)
- [x] Write the `inference.json` settings into `docs/METHODS_NOTES.md` (4.3)
- [ ] Read `inference.json` together, line by line in plain English: loading, normalisation, sliding window, sigmoid, threshold (parked: catch-up rules)

Half B
- [x] Run the model on one ~~locked-test~~ seen case on GPU (`BraTS2021_00106`, changed by the catch-up rules). Record time and GPU memory used (0.69 s, 2,981 MB; `docs/METHODS_NOTES.md` 4.5)
- [x] Print the output shape and say what each of the 3 channels is (TC, WT, ET) (3 × 240 × 240 × 155; order confirmed against the reference)
- [ ] Explain today in three sentences

Works when: one prediction exists and its shape matches the input scan.

#### Session 8: Tue Nov 24. From model output to regions, and a first Dice by hand
Half A
- [x] Convert the expert label map (1, 2, 4) into the three nested regions WT, TC, ET (`evaluation/metrics.py`)
- [ ] Draw the nesting on paper (parked: catch-up rules)
- [x] Plot AI vs expert-approved outline on three slices for each region (picture kept in `C:\BrainTumorData\figures`, not committed)

Half B
- [x] Write a 5-line Dice function and check it on a tiny example with a known answer (`evaluation/test_metrics.py`, 8 tests pass)
- [ ] Work the tiny example on paper by hand (parked: catch-up rules)
- [x] Compute Dice for the three regions on this case (seen case, optimistic: WT 0.9504, TC 0.9329, ET 0.8747)
- [x] Save the prediction as a NIfTI file with the same orientation information as the input
- [ ] Explain today in three sentences

Works when: three Dice numbers exist for one case and Debraj can compute Dice on a 4×4 grid by hand.

#### Session 9: Wed Nov 25. Check it in 3D Slicer
Half A
- [x] Install 3D Slicer (about 1 GB installer; allowed, it is under 2 GB) (5.12.4, Dec 18, 2026)
- [x] Download that one case and its prediction to `C:\BrainTumorData\cases` (tens of MB)

Half B
- [x] Load scans, expert labels and AI prediction in Slicer. Scroll all three planes (Debraj checked by eye, Dec 18, 2026)
- [x] Record in `docs/ORIENTATION.md`: which side of the brain the tumor is on, with a screenshot, and how Slicer labels left and right. This is the reference the website must match (screenshots kept in `C:\BrainTumorData\figures`, described in words)
- [ ] Explain today in three sentences

Works when: the tumor's side is written down with a screenshot.

#### Session 10: Thu Nov 26. Prove the pipeline is right
Half A
- [x] Run the model on the 20 `seen_sanity` cases. Compare mean Dice to the bundle's reported numbers. They should be in the same range; if far lower, stop and find the bug (WT 0.8923, TC 0.8661, ET 0.7619; within the rule set in advance)
- [x] Write down why this number is optimistic and must never be presented as the result (`docs/METHODS_NOTES.md` 6.1)

Half B
- [x] Channel-swap test: feed the scans in a wrong order on 3 cases and confirm Dice drops sharply
- [x] Label test: confirm a perfect prediction (the expert labels themselves) scores Dice 1.0 through our own code
- [x] Record all three test results in `docs/METHODS_NOTES.md` (section 6)
- [ ] Explain today in three sentences

Works when: the three tests pass and are written up.

### Stage 3: Evaluation

#### Session 11: Fri Nov 27. FULL CHECKPOINT 2, then metric rules
Half A: checkpoint (model and inference). PI questions:
- [ ] What does this model take in and give out? Why three overlapping regions rather than three separate ones?
- [ ] In broad strokes, what is a U-Net-style network doing? What is SegResNet's variation?
- [ ] Why does the scan get normalised before the model sees it?
- [ ] You did not train this model. What exactly is your contribution?
- [ ] How do you know you fed the scans in the right order?
- [ ] Why were the "seen case" numbers higher, and why is that expected?
- [ ] What is a sigmoid and what does thresholding at 0.5 mean here?

Half B
- [ ] Learn HD95 on paper with two small shapes. Why the 95th percentile and not the maximum (parked: catch-up rules)
- [x] Write `docs/METRIC_RULES.md` **before seeing results**: voxel spacing used, what happens when a region is empty in the reference, in the prediction, or in both, and what gets reported (approved by Debraj Dec 18, 2026)
- [x] Commit it

#### Session 12: Sat Nov 28. Metrics code, tests, and launch the big run
Half A
- [x] Write the metrics module (Dice and HD95 per region), following `METRIC_RULES.md`
- [x] Tests with known answers: identical shapes, shifted cube, empty region. Cross-check our Dice against MONAI's on 5 cases (5 seen cases; Dice and HD95 both match)

Half B
- [x] Assemble the batch notebook: loop over `locked_test.csv`, save each prediction and one row of metrics per case (Kaggle saves predictions; `scripts/score_run.py` makes the metrics rows on the laptop)
- [x] Dry run on 5 cases. Then start the full run as a background Kaggle job (dry run: the 20 seen cases in Session 10; full run finished Dec 18, 2026, 399 of 399)
- [ ] Explain today in three sentences

Works when: tests pass and the full run is running or finished.

#### Buffer B2: Sun Nov 29
- [x] Also: confirm the batch run finished and download `metrics_per_case.csv` (small) (Dec 18, 2026: predictions downloaded, scored on the laptop, 399 of 399)

#### Session 13: Mon Nov 30. Read the results honestly
Half A
- [x] Mean ± SD and median with IQR for Dice and HD95, per region. Count undefined cases (none under the approved rules)
- [x] Histograms of Dice per region. What does a long left tail mean?

Half B
- [x] Table by source collection. Table of held-out vs seen-sanity
- [x] List the 20 worst cases. Look at 5 of them in the notebook and write one line each on what went wrong (by script, not notebook: `scripts/13_describe_worst.py`; `docs/METHODS_NOTES.md` 10.1)
- [x] Save tables and figures to `results/`. Every number on the site will come from these files
- [ ] Explain today in three sentences

Works when: `results/summary.json` and the figures exist and are committed.

#### Session 14: Tue Dec 1. Choose and check the demo cases
Half A
- [x] Write the selection rule from section 5.7 into `docs/METHODS_NOTES.md` first (section 7; approved Dec 18, 2026, before the locked-test run)
- [x] Apply it. Produce a shortlist of 12 (Dec 19, 2026: `scripts/14_choose_demo_cases.py`, every step in `results/demo_selection/`)

Half B
- [x] Download the 12 shortlisted cases and predictions to `C:\BrainTumorData\cases` (expected under 300 MB; check the size before downloading) (120.9 MB checked first; predictions were already on the laptop from the locked-test run)
- [x] Check each in 3D Slicer. Pick the final 8. Write 2 sentences per case on what it shows. This check by eye is the main check that the files look right (TCIA's advice, Nov 19, 2026) (all 12 checked by Debraj, none dropped; final 8 confirmed by him Dec 19, 2026; `results/demo_cases.csv`)
- [x] Download the final 8 cases from the TCIA package (Aspera, about 8 MB each) to `C:\BrainTumorData\tcia_cases`. Compare each with its Kaggle copy value by value (grid, orientation header, every voxel); if any differ, stop and discuss. Open each TCIA case in Slicer and check it by eye. Only these TCIA files are made into web files (changed Nov 19, 2026; replaces "compare checksums for these 8") (Dec 19, 2026: downloaded by Debraj; all 40 files match TCIA's MD5 list and equal the Kaggle copies in every voxel; all 8 checked by eye by Debraj)
- [ ] Explain today in three sentences

Works when: 8 case IDs are fixed, with notes, including at least 2 failures.

#### Session 15: Wed Dec 2. FULL CHECKPOINT 3, then prepare web files
Half A: checkpoint (metrics and results). PI questions:
- [ ] Define Dice. What Dice would two half-overlapping equal shapes get?
- [ ] What does HD95 capture that Dice misses? Give an example where Dice is high and HD95 is bad
- [ ] Why is ET the hardest region?
- [ ] Your numbers versus the reported ones: higher or lower, and why might that be?
- [ ] What did you do when a tumor had no enhancing region, and when did you decide that?
- [ ] Why report median as well as mean?
- [ ] Show me a failure. What do you think went wrong, and how sure are you?
- [ ] How did you pick the cases on the website? Could you have made the model look better?

Half B
- [x] Write `scripts/prepare_web_case.py`: clip intensities, convert to 8-bit, keep orientation information, save `.nii.gz`; write masks and a per-case `case.json` with its metrics (Dec 19, 2026)
- [x] Run it on one case, reading the TCIA file (Session 14). Record file sizes (00477: 6,128,442 bytes for 6 files and `case.json`; `docs/METHODS_NOTES.md` 11)
- [x] Reload the output in Slicer and confirm nothing flipped (confirmed in code by nibabel and by 3D Slicer's own reader; Debraj's check by eye of 00477 done Dec 19, 2026: nothing moved, jumped or flipped)

### Stage 4: The viewer

#### Session 16: Thu Dec 3. First pixels in the browser
Half A
- [x] Create the Vite project in `site/`. Run the dev server. Explain what `index.html`, `main.js` and `package.json` each do (explanations in `docs/LEARN_LATER.md`)
- [x] Add NiiVue (check its current docs for the install and API) (0.69.0, checked against its own type definitions)

Half B
- [x] Show one T1c scan in a four-panel layout: axial, coronal, sagittal, 3D (seen case 00106, development only)
- [x] Scroll, rotate, zoom. Confirm the crosshair moves all views together (confirmed by Debraj by hand, Dec 18, 2026)
- [ ] Explain today in three sentences

Works when: a real brain is on screen at localhost.

#### Session 17: Fri Dec 4. Tumor overlays and region toggles
Half A
- [x] Load the AI mask as an overlay with a fixed colour per region. Choose colours that work for colour-blind viewers (blue, orange, aqua; passed a colour-blind palette check)
- [x] Toggles for WT, TC, ET

Half B
- [x] Load the expert-approved mask. Add the switch: AI, reference, or both (both shown as fill plus outline, or two colours) ("both" uses three colours: reference only, AI only, agree)
- [x] Opacity slider
- [ ] Explain today in three sentences

Works when: any region of either outline can be shown or hidden in every view.

#### Session 18: Sat Dec 5. Left-right proof
Half A
- [x] Turn on radiological convention (patient's left on screen right) and on-screen L/R labels (letters on all four edges: "R" on the screen's left, "L" on the right, added at Debraj's request)
- [x] Compare against the Session 9 Slicer screenshot, for the same case and slice

Half B
- [x] Repeat for a second case with the tumor on the other side (seen case 00107, chosen by rule)
- [x] Add both comparisons to `docs/ORIENTATION.md` with screenshots (screenshots show a brain, so they stay in `C:\BrainTumorData\figures` and are described in words)
- [x] Add a one-line note under the viewer explaining the convention to visitors
- [ ] Explain today in three sentences

Works when: two side-by-side screenshot pairs agree.

#### Buffer B3: Sun Dec 6

#### Session 19: Mon Dec 7. Case picker and scores
Half A
- [x] Run `prepare_web_case.py` for all 8 cases, from the TCIA files. Write `cases.json` listing them (Dec 19, 2026; `scripts/19_make_cases_json.py`)
- [x] Case picker in the page. Loading indicator while a case downloads

Half B
- [x] Panel showing that case's Dice and HD95 per region, with a plain-language line for each region
- [x] Scan-type switch (T1c, T1, T2, FLAIR), loading the others only when asked
- [ ] Explain today in three sentences

Works when: all 8 cases load and show their own numbers.

#### Session 20: Tue Dec 8. Pages and the disclaimer
Half A
- [x] Not-for-diagnosis banner visible without scrolling on every page (checked on all three pages, at desktop and phone width, at the top and scrolled to the bottom; Dec 19, 2026)
- [x] Site navigation: Viewer, Results & Methods, About

Half B
- [x] Results & Methods page skeleton, with the summary table generated from `results/summary.json` (no hand-typed numbers)
- [x] About page skeleton: Debraj Karmaker, independent personal project, not affiliated with or endorsed by any institution (no institution named; changed Dec 19, 2026, at Debraj's request), what was AI-assisted (no AI tool named)
- [ ] Explain today in three sentences

Works when: three pages exist and the banner cannot be missed.

#### Session 21: Wed Dec 9. Put it on the internet
Half A
- [ ] Create `brain-tumor-viewer-data` with the 8 web cases and LICENSE/ATTRIBUTION. Enable GitHub Pages. (Skip if the TCIA confirmation (U6) is still open [Dec 19, 2026: TCIA answered that it cannot advise or assess, so no confirmation will come; Debraj decided on Dec 19, 2026 to stop waiting on TCIA; this is not permission. Real scans stay offline until (1) the UTM Library replies without an objection (U16), (2) the audit's "Needed before any public release" items are fixed (PLAN.md section 8: F05, F10, F11, F12, F18) and (3) Debraj approves going public], or if UTM Library's copyright office has objected or not yet replied: then deploy with one placeholder case and note it. Changed Nov 19, 2026: the library gate is "no objection", not an explicit yes; whatever the library says is recorded in `docs/DATA_ACCESS.md` section 10)
- [ ] Point the site at the data URL

Half B
- [ ] Deploy `site/` to GitHub Pages. Open the live link on the laptop
- [ ] Open it on a phone once and write down what happens (no fixing today)
- [ ] Explain today in three sentences

Works when: a public URL shows the viewer.

### Stage 5: Exam period (light work, no new concepts)

**Paused Nov 30, 2026: no project work until Dec 19. Sessions 22–30 below are not done on their dates; they move to January.**

#### Session 22: Thu Dec 10. FULL CHECKPOINT 4: the viewer
PI questions:
- [ ] What happens, step by step, between someone opening the link and seeing a brain?
- [ ] Why is there no server running the model?
- [ ] What is a NIfTI file and what is in its header that matters for left and right?
- [ ] How do you know your left and right are correct?
- [ ] Why did you convert the scans to 8-bit, and what was lost?
- [ ] Why NiiVue and not building it yourself?
- [ ] Where do the numbers on the page come from? Could one be mistyped?

#### Sessions 23–25: Fri Dec 11, Sat Dec 12, Sun Dec 13 (exam days, optional)
- [ ] Optional, 15–30 minutes: reread one of `METHODS_NOTES.md`, `METRIC_RULES.md`, `ORIENTATION.md` and explain it aloud

#### Session 26: Mon Dec 14. Results & Methods text, part 1
- [x] Dataset, model and leakage-check sections, adapted from `METHODS_NOTES.md` (Dec 19, 2026. **DRAFT by the AI assistant, for Debraj to rewrite in his own words**; every number in the text is tagged and checked against the records by `scripts/check_site_numbers.py`)
- [x] Full citations and attribution block as TCIA requires, including each demo case's own source collection (U7, U15) and the Kaggle compute-data credit (`docs/DATA_ACCESS.md` 3.5, added Nov 19, 2026) (Dec 19, 2026; DRAFT. Citations copied from `docs/DATA_ACCESS.md` 3.1–3.5; the Synapse acknowledgement sentence copied from the Kaggle dataset page's own text on Dec 19, 2026; the per-case source table is filled from `results/web_cases/cases.json`)
- [ ] Explain today in three sentences

#### Session 27: Tue Dec 15. Results & Methods text, part 2
- [x] Results section with the generated table and two figures (Dec 19, 2026; DRAFT text by the AI assistant for Debraj to rewrite. The two figures are charts only, drawn by `scripts/27_make_charts.py` from `results/locked_test/metrics_per_case.csv`; re-running it gives identical files)
- [ ] Two failure cases with images and an honest explanation, including what is not known (Dec 19, 2026: the text part is drafted for `00021` and `00753`, what happened and what is not known, with links to each case in the viewer. **Left unticked: no images**, at Debraj's instruction that no brain pictures are added; the image part is still open)
- [x] Limitations section (include the notes in `docs/METHODS_NOTES.md` "Limitations", among them that the full evaluation runs on the Kaggle copy and only the 8 demo cases are compared value by value with TCIA's files) (Dec 19, 2026; DRAFT. Every note under "Limitations" in `docs/METHODS_NOTES.md` is included, plus reference outlines from computer drafts, scans versus patients, GPU run-to-run variation and display copies)
- [ ] Explain today in three sentences

#### Session 28: Wed Dec 16. About page and README
- [x] Finish the About page (Dec 19, 2026: Debraj's Part 1 wording kept; a "Data and credit" section added as a DRAFT for him to rewrite; skeleton note removed)
- [ ] README: what it is, live link, how to run the site locally, how to reproduce the evaluation, results summary, licences, attribution (Dec 19, 2026: DRAFT written with everything except the live link: it says the site is not online yet. The results block is generated by `scripts/make_readme_results.py` and checked by `scripts/check_site_numbers.py`. **Left unticked until the live link exists**)
- [ ] Explain today in three sentences

#### Session 29: Thu Dec 17. Reproducibility notebook
- [ ] Tidy the notebook so it runs top to bottom: get data, load lists, run model, compute metrics, make the tables (Dec 19, 2026, Debraj's decision: no such notebook exists yet. It will be a **Kaggle notebook, written from scratch after Jan 10, 2027**. Not started)
- [ ] Add an "Open in Colab" link and a note that the reader needs their own data access
- [ ] Start a clean run in the background
- [ ] Explain today in three sentences

#### Session 30: Fri Dec 18 (last exam, optional)
- [ ] Optional: check the clean notebook run reproduced `summary.json` (small differences are expected; the bundle is documented as non-deterministic. Note the size of the difference)

### Catch-up block: Sat Dec 19 – Tue Dec 22 (added Nov 30, 2026; replaces Sessions 31–34 on these dates)

Full days at home, about 4–5 one-hour sessions a day with real breaks. Stop at a session boundary if understanding falls behind; explain-backs still decide whether a session counts as done. The sessions themselves are unchanged; only their dates move.

- **Sat Dec 19: re-entry and running the model.** Session 6 (Full Checkpoint 1, done cold on purpose), Buffer B1 (Aspera test, secondary checksum comparison), Session 7, Session 8, Session 9
- **Sun Dec 20: prove it, then evaluate.** Session 10, Session 11 (Full Checkpoint 2, then metric rules before any results), Session 12 (launch the big Kaggle run; take a break while it runs, about 1–2 hours), Session 13
- **Mon Dec 21: demo cases and first pixels.** Session 14, Session 15 (Full Checkpoint 3), Session 16, Session 17
- **Tue Dec 22: lighter, the day before the flight.** Session 18; then from Session 34: commit and push everything, and write the "where I left off" note for Jan 10. Session 19 only if there is energy left

Moves to January (re-planned at Session 35): Sessions 19–30 (case picker, pages, deploy, Checkpoint 4, Results & Methods text, README, reproducibility notebook), Session 31 (Checkpoint 5) and the three main reviews (Sessions 32–34). Proposed to make room: cut the stretch goal (Sessions 38–45); decide at Session 35.

**Catch-up rules (approved by Debraj on Dec 18, 2026; temporary, they end when the catch-up ends).** These replace the paragraph above where the two differ.

- **Dates.** Building starts Fri Dec 18 (after his last exam) and runs to Tue Dec 22. Main target: Buffer B1 and Sessions 7–18 (real results, and a working viewer on the laptop). Only if there is time, in this order: Sessions 19–21, then 26–30. Sessions 31–34 and everything later are not started. Whatever is not done continues after Jan 10.
- **One-time exception: building without explain-backs.** During this catch-up a session's building work may be finished without its explain-back. The AI assistant runs everything and, after each session, gives Debraj a 3–5 sentence plain summary (what was built, what the result means, what could be wrong). For each session it also adds the main ideas, the files to read and 3 questions (no answers) to `docs/LEARN_LATER.md`.
- **Parked, not cancelled.** Full Checkpoints 1–4 (Session 6, Session 11 Half A, Session 15 Half A, Session 22), Sessions 23–25, every "Explain today in three sentences" box, the by-hand paper exercises, and the paragraphs Debraj must write in his own words. All stay unticked and are listed in section 8 under "Parked learning". Where one box mixes building with a parked paper exercise, the box is split in two: the building half can be ticked, the paper half stays unticked.
- **Not shown to anyone yet.** The project is not shown to professors, TAs or labs until the parked learning and the main review (Sessions 32–34) are done.
- **Sessions 7–10 use `seen_sanity.csv` cases, not the locked test set.** Reason: PLAN.md had Session 7 run, and Session 8 score, a locked-test case before the metric rules exist (Session 11). The Session 12 dry run and the Dice cross-check against MONAI also use seen cases. No locked-test case goes through the model until `docs/METRIC_RULES.md` and the exact demo-case selection rule are written, approved by Debraj, committed and pushed.
- **Nothing real goes public.** No real case on the public internet until the UTM Library replies without an objection (U16; sent Dec 19, 2026, waiting), the audit's "Needed before any public release" items are fixed, and Debraj approves going public (decided Dec 19, 2026; TCIA declined to assess the plan, so U6 is no longer waited on, and that is not permission), and the `brain-tumor-viewer-data` repo is not created. No scan pictures, screenshots showing a brain, predictions, scan files or model weights in this repo: they are saved in `C:\BrainTumorData` and described in words here. Charts and number tables are fine.
- **Seen-case scores** are always labelled optimistic and not the real result.

#### Session 31: Sat Dec 19. FULL CHECKPOINT 5 and feature-complete pass
Half A
- [ ] Go through the brief's "Website features" list. Tick what exists. Write everything unfinished into the January list (section 8)
- [ ] Debraj's own review: read every page as a skeptical PI and list what he would attack

Half B: checkpoint (whole project, 10 minutes, no notes)
- [ ] Give the 2-minute version of the project
- [ ] What is the single weakest part of it?
- [ ] What would you do with three more months?
- [ ] What did you learn about reading brain MRI?

### Stage 6: Main review (run these three on the review model)

#### Session 32: Sun Dec 20. Review 1: is the evaluation true?
- [ ] Re-derive the held-out list from the raw mapping files independently and compare to the committed lists
- [ ] Confirm the lists were committed before the results (Git history)
- [ ] Recompute metrics for 10 random cases with independent code. Compare to `metrics_per_case.csv`
- [ ] Check `METRIC_RULES.md` was followed for every undefined case
- [ ] Check every number on the site against `results/`
- [ ] Explain today in three sentences

#### Session 33: Mon Dec 21. Review 2: orientation, claims, licence
- [ ] Left-right re-check on 3 cases against Slicer
- [ ] Read every sentence on the site and README for overclaiming. Nothing may imply diagnosis or clinical use
- [ ] Attribution complete against the TCIA requirements. Data-route question from Session 2 closed, or launch blocked on it
- [ ] Code read-through: comments in every file, nothing Debraj cannot explain
- [ ] Explain today in three sentences

#### Session 34: Tue Dec 22. Review 3: triage and pack up
- [ ] Sort findings into must-fix, should-fix, won't-fix (with reasons). Write them into section 8
- [ ] Phone test properly; record results
- [ ] Commit and push everything. Confirm the live site matches the repo
- [ ] Write a "where I left off" note at the top of the Session log for Jan 10
- [ ] Explain the review's three most important findings in three sentences each

### Trip: Dec 23 – Jan 9. No sessions.
If Wi-Fi is good and you feel like it: reread the docs and explain them aloud. Do not build.

### Stage 7: January (build model; review model where marked)

#### Session 35: Sun Jan 10. Re-entry
- [ ] Before opening anything: explain the whole project aloud from memory. Note what was fuzzy
- [ ] Reread the "where I left off" note and the must-fix list
- [ ] Run the site locally and open the live link. Confirm nothing broke

#### Session 36: Mon Jan 11. Must-fix, part 1
- [ ] Work the must-fix list from the top
- [ ] Explain today in three sentences

#### Session 37: Tue Jan 12. Must-fix, part 2
- [ ] Finish must-fix. Re-run any affected results
- [ ] Explain today in three sentences

#### Session 38: Wed Jan 13. Stretch-goal decision, then MedMNIST part 1
Half A
- [ ] Decide the stretch goal using section 5.10. Write the decision and the reason in the Session log

Half B
- [ ] MedMNIST in Colab: load a tiny dataset, look at images and labels, define a very small network
- [ ] Explain today in three sentences

#### Session 39: Thu Jan 14. MedMNIST part 2
- [ ] Train it. Watch the loss go down. Plot training vs validation accuracy
- [ ] Break it on purpose: train too long, or with too little data, and see overfitting
- [ ] Explain today in three sentences

#### Session 40: Fri Jan 15. FULL CHECKPOINT 6: what training is
PI questions:
- [ ] What is a loss function? What was it for the tumor model?
- [ ] What happens in one training step?
- [ ] Training, validation, test: what is each for? Map them onto this project
- [ ] What is overfitting and how did you see it?
- [ ] What is fine-tuning and why might it help on BraTS 2021 data?
- [ ] Why does training need a GPU when your website does not?

Half B
- [ ] Should-fix items, or start the track below

#### Session 41: Sat Jan 16. Track day 1
**If stretch = yes:** 
- [ ] Split the development pool into fine-tune-train and fine-tune-validation. Commit the lists. The locked test set is not touched
- [ ] Set up the fine-tuning notebook from the bundle's training config. Run 1 epoch as a test

**If stretch = no (polish track):**
- [ ] Visual design pass: type, spacing, colour, a real landing section

#### Buffer B4: Sun Jan 17

#### Session 42: Mon Jan 18. Track day 2
**Stretch:** 
- [ ] Launch the fine-tuning run in the background. While it runs, write down the hypothesis and what result would count as "no improvement"

**Polish:** 
- [ ] Loading states, error messages, keyboard use, readable on a small laptop

#### Session 43: Tue Jan 19. Track day 3
**Stretch:** 
- [ ] Pick the checkpoint using the validation split only. Run it once on the locked test set

**Polish:** 
- [ ] Phone layout: slices first, 3D optional

#### Session 44: Wed Jan 20. Track day 4
**Stretch:** 
- [ ] Case-by-case comparison with the baseline on the same cases: how many improved, how many got worse, size of the difference, and a paired statistical test explained in plain words
- [ ] Add a short, honest section to the Results page

**Polish:** 
- [ ] Optional 3D surface meshes for the tumor, or deeper failure-case write-ups

#### Session 45: Thu Jan 21. FULL CHECKPOINT 7
If stretch: PI questions:
- [ ] What exactly did you change and what stayed fixed?
- [ ] Why is it fair to compare on the locked test set? What would have made it unfair?
- [ ] Is the difference real or noise? How do you know?
- [ ] If it did not improve, why might that be?

If no stretch: failure-analysis checkpoint:
- [ ] Walk through both failure cases on screen. What anatomy is involved? What would a radiologist say? What would you test next?

#### Session 46: Fri Jan 22. Design polish 1
- [ ] Visual design pass (or second pass). Compare against two real product sites Debraj likes
- [ ] Explain today in three sentences

#### Session 47: Sat Jan 23. Design polish 2
- [ ] Remaining should-fix items. Check the site on a second browser
- [ ] Decide on the custom domain (optional)
- [ ] Explain today in three sentences

#### Buffer B5: Sun Jan 24
- [ ] Stretch planned stop (moves if the schedule moves): if the comparison is not finished and checked, remove it from v1 today

#### Session 48: Mon Jan 25. Write-up draft
- [ ] Debraj drafts the 1–2 page write-up himself from the docs: motivation, dataset and licence, method in plain language, results, failure cases, limitations, next steps, what he learned about reading brain MRI
- [ ] The AI assistant checks every number against `results/` and flags any overclaiming. Wording stays modest: "a pretrained model that achieved X on N held-out cases from a public dataset"

#### Session 49: Tue Jan 26. Write-up final, README final, notebook final
- [ ] Revise the write-up. Export to PDF
- [ ] Final README. Final clean notebook run
- [ ] Explain today in three sentences

#### Session 50: Wed Jan 27. FULL CHECKPOINT 8: mock interview, no notes
- [ ] 20 minutes as a PI, 10 minutes as a med-school interviewer. Questions drawn from all earlier checkpoints, plus every weak answer in the Session log
- [ ] "Why should I take a first-year into my lab on the strength of this?"
- [ ] "What part of this did the AI do and what part did you do?"
- [ ] List anything still shaky. Those get reviewed on Jan 29–30

#### Session 51: Thu Jan 28. Final check (run on the review model)
- [ ] Confirm every must-fix from December is closed
- [ ] Re-check: held-out lists unchanged since Nov 20 (Git), site numbers match `results/`, left-right, disclaimer, attribution, write-up claims
- [ ] If the stretch goal is included: locked test set was used exactly once for the fine-tuned model
- [ ] Final list of fixes, each small enough for one session

#### Session 52: Fri Jan 29. Final fixes
- [ ] Apply the fixes. Redeploy
- [ ] Review the shaky answers from Session 50

#### Session 53: Sat Jan 30. Release
- [ ] Explain the whole project without notes one last time, start to finish
- [ ] Tag `v1.0` on GitHub. Check the live link, the README link, the notebook link and the PDF in a private browser window
- [ ] One-page CV has the project line and link

#### Sun Jan 31: Target finish (self-set; can move). Last buffer if needed.

---

## 8. Running lists

**If you have extra time (in rough priority order):**
- Re-explain an earlier stage aloud without notes
- Read the Myronenko 2018 paper's abstract and figure 1, and the BraTS 2021 paper's data section
- Glossary in `docs/GLOSSARY.md`, one term per day in your own words
- Start the next session's Half A

**Parked learning (catch-up exception, Dec 18, 2026; parked, not cancelled).** All of these stay unticked until Debraj does them himself. The project is not shown to professors, TAs or labs until this list and the main review (Sessions 32–34) are done. Study notes and questions for each session are in `docs/LEARN_LATER.md`.
- Full Checkpoint 1 (Session 6 Half A), and Session 6 Half B: the "Dataset" and "Leakage check" paragraphs in his own words, and logging weak answers
- Full Checkpoint 2 (Session 11 Half A)
- Full Checkpoint 3 (Session 15 Half A)
- Full Checkpoint 4 (Session 22)
- Sessions 23–25 (reread and explain aloud `METHODS_NOTES.md`, `METRIC_RULES.md`, `ORIENTATION.md`)
- Every "Explain today in three sentences" box from Session 7 on
- By-hand paper exercises: draw the WT/TC/ET nesting (Session 8); Dice on a tiny grid by hand, then check the function (Session 8); HD95 on paper with two small shapes (Session 11)
- Reading `inference.json` together, line by line (Session 7)
- Paragraphs in his own words: Session 6 paragraphs; any draft text from Sessions 26–28 marked "rewrite in your own words"

**Moved to January (filled in on Dec 19):**
- Consider 00605 (largest tumor) as a clearly labelled extra case outside the rule. (Debraj, Dec 19, 2026)

**Independent audit of commit `2791eec` (Dec 18, 2026).** An outside review of the code, results and documents; its recalculation matched all 1,197 region scores. The report itself is kept outside Git in `exports/audits/`. Fixed on Dec 18: F01 (training wording), F02 (count of outlines sharing no voxel), F03 (institution-group table), F04 (compare one region), F07 (demo fallback disclosed, rule unchanged), plus the locked MONAI check and the 01628 file check. Not built yet; one line each:
- **Needed before any public release with real cases:**
  - F05: define the accepted grid the same way in Python and the browser: compare the active affine in mm with one stated tolerance, refuse non-finite or sheared affines, and say why a case was refused.
  - F10: a resumed Kaggle run treats a record file as "done"; tie each record to the case, input fingerprints, list, code version and output fingerprints, and check them before skipping a case.
  - F11: the run's label check turns values into whole numbers before checking (1.5 would pass as 1); check exact values first, then convert.
  - F12: `score_run.py` crashes if every case is missing, and `13_summarize.py` trusts its input; check IDs, duplicates and blanks against the frozen list, and always write a failure record.
  - F18: the site still reads cases from the laptop-only `/local-data/` route; a public build needs an explicit placeholder or an approved case list, and must never request `/local-data/` or open a seen case by default.
  - F17 (already tracked as U6 and U16): no real case goes public until TCIA's hosting answer and the UTM copyright review are in. (Dec 19, 2026: TCIA's answer is in and is neither permission nor refusal; Debraj decided to stop waiting on TCIA, which is not permission. Library email sent, waiting; no real case goes public until it replies without an objection, the items above are fixed and Debraj approves.)
- **Should-fix:**
  - F06: describe tumor side as distance from the image centre, report "unclear" for empty or borderline cases, and keep the Slicer checks.
  - F08: the worst-case pictures show the WT slice even when TC or ET failed; draw the weakest region, with orientation letters and units.
  - F09: our run thresholds at "greater than 0.5", the bundle's settings may use "0.5 or more"; record the exact MONAI 1.4.0 behaviour, and test it only in a separately approved study (never on the locked test).
  - F13: move file paths to arguments and put script steps inside functions, so scripts can be tested without the laptop's folders.
  - F14: moving the opacity slider recomputes all 8.9 million voxels and redraws twice; change only the opacity when only the opacity changes.
  - F16: disable the comparison until the case has loaded, announce loading and errors to screen readers, add keyboard help and a text summary of counts.
  - F19: the README still says there are no results; add current status, setup, the test commands, a Python version list, and data-free automatic tests (CI).
  - F21: the MONAI check takes the first matching folder (`found[0]`); require exactly one, and report any skipped region.
- **Won't-fix, with reason:**
  - F15 (faster HD95 by cropping): scoring all 399 cases takes about an hour once; not worth the risk of changing tested code.
  - F20 (faster set lookup in `05_make_split.py`): the script made the frozen lists; it stays exactly as it was when they were made.
  - F22 and the research directions (volume analysis, repeated scans, radiomics, new training): ideas for later versions (section 10), not this build.

**Review findings (filled in on Dec 22 and Jan 28):**
- Must-fix:
- Should-fix:
- Won't-fix, with reason:

## 9. Feb 1–14 outreach checklist (outside the build scope)

- [ ] List 3–5 possible reviewers (UTM profs, TAs, course instructors). Send short critique requests with the live link and the write-up. Ask one specific question each
- [ ] Shortlist 5–10 UofT labs with active funding and recent papers in imaging, neuro or computational work
- [ ] For each lab: read the latest paper, note one specific method or figure, and find the grad students and postdocs as well as the PI
- [ ] Draft each email: what you can concretely help with, the live site link, the one-page CV attached
- [ ] Apply reviewer critique that is quick to apply before sending. Log the rest as v2 notes
- [ ] Send in small batches. Track replies in a simple sheet

## 10. Room for later versions

- **v2 (own model):** the development pool and the locked test set already exist, so a trained or fine-tuned model can be compared fairly on day one. nnU-Net is the benchmark to beat.
- **v3 (head-trauma bleeds on CT):** the viewer takes any NIfTI volume plus label maps and a `case.json`, so a CT module is a new data folder and a new set of region names, not a rewrite. Dataset and licence still to be researched.

## 11. Session log

Add one line per session: date, session number, what got done, anything carried over, weak explain-back answers to revisit.

- **Nov 16, 2026, Session 1 (run on the review model at Debraj's request, for today only).** Done: folder confirmed not syncing to OneDrive (it sits outside the OneDrive folder; no move needed); `.gitignore`, first commit `340e7eb`; public repo https://github.com/Dbrjkrm/brain-tumor-viewer created and pushed; README stub, MIT LICENSE, `C:\BrainTumorData` with README, Commands section in the project rules file. Change from plan: the repo was created with GitHub CLI (`gh` 2.104.0, installed with winget at Debraj's request) instead of in the browser. Incident: `git init` was first run in `C:\Users\debra` by mistake (the AI assistant had not given the `cd` command); stopped, the stray `.git` deleted, nothing committed or uploaded. Lesson: check the prompt shows the project folder before any Git command. Nothing carried over. **Weak explain-back answers to revisit:** (1) described the whole project instead of today's work; (2) said "detection" and "building a model": it is *segmentation* (outlining where the tumor is; every case already has one) by a pretrained model we *evaluate*, not build; (3) called the data "MRI photos from the internet" rather than 3D scans from a public, licensed research dataset (BraTS 2021); (4) gave tidiness as the reason for `.gitignore` and missed the main one: scan files, model weights and login tokens must never become public. Solid: the model is pretrained; research only; named both error directions (healthy tissue marked as tumor, tumor marked as healthy).
- **Nov 16, 2026, Session 2 (run on the review model at Debraj's request; switched to the build model for the explain-back and wrap-up).** Done: `docs/DATA_ACCESS.md` written from primary sources with exact quotes and CONFIRMED/UNCONFIRMED labels; `BraTS2021_MappingToTCIA.xlsx`, `NotPreviouslyInTCIA.csv` and `BraTS2023_2017_GLI_Mapping.xlsx` saved to `C:\BrainTumorData\meta` with SHA-256 fingerprints; TCIA helpdesk email drafted (`docs/TCIA_HELPDESK_EMAIL.md`, not sent yet). Labels confirmed in the paper: fused output of three algorithms, refined by volunteer neuroradiologists, approved by two senior neuroradiologists, so "expert-approved reference outline" stands. **Plan changes agreed with Debraj:** (1) Synapse BraTS 2021 page is archived; the mapping file is in the BraTS 2023 project and needed his sign-in and acceptance of CC BY-NC post-challenge terms; (2) display route is TCIA only, or files proven identical to TCIA's by checksum; Synapse is used for the mapping file only, because its copy is CC BY-NC and altered (ET label 3, renamed cases); (3) compute on the Kaggle copy, verified against TCIA's `.sums` checksum list instead of downloading 8 demo cases by hand; (4) Aspera test moved to Buffer B1. New finding: TCIA's policy adds duties for anyone hosting a copy (link the policy, ask reusers to do the same); this is one of the helpdesk questions. Carried over: send the helpdesk email; Aspera test and checksum comparison (B1). **Weak explain-back answers to revisit:** (1) said we were "grabbing all of that information and storing it": we downloaded only ~400 KB of ID spreadsheets and no scans, on purpose; (2) said the data is "a basis to learn and train from": the same slip as Session 1; we evaluate a pretrained model, we do not train; (3) described the licence risk as data being "only for research and larger places" instead of the real difference, CC BY 4.0 (TCIA) versus CC BY-NC (Synapse); (4) follow-up: could not say why the mapping file is needed (it tells us which cases the model saw in BraTS 2018 training, for the leakage check). Solid: the check-question answer "licence is permission, citation is credit, and we need both"; named licensing as the main risk.
- **Nov 16, 2026, Session 3 (both halves and the explain-back run on the review model at Debraj's request).** Done: Kaggle copy identified and written up in `docs/DATA_ACCESS.md` section 8.4: "BRaTS 2021 Task 1 Dataset" by Darien Schettler (`dschettler8845/brats-2021-task1`, dataset ID 1541666, version 1, uploaded 2021-08-19, 13,417,502,720 bytes, three `.tar` archives, licence field "Data files © Original Authors", source the 2021 Synapse page). Counted in a Kaggle notebook: 1,251 cases, 5 files each, TCIA's file names, one junk `.DS_Store`; cases 00495 and 00621 are identical duplicates of copies inside the big archive; case 00118's five file sizes equal TCIA's listed sizes. One case (00495) opened with nibabel 5.4.2: 240 × 240 × 155 voxels of 1 mm, orientation L, P, S, label values 0, 1, 2 and 4 with no 3. Measured size per case (section 5.2 asked for this): 7.9 MB for case 00118, 10.3 MB for case 00495, about 10.7 MB on average. Notebook saved as `notebooks/01_first_look.ipynb`. **Changes from plan, agreed with or asked for by Debraj:** (1) Debraj signed in to Kaggle in the AI assistant's browser pane and the AI assistant ran the notebook while he watched, instead of Debraj typing the cells himself; (2) the repo copy of the notebook keeps the real text outputs but has the scan picture removed, because the Kaggle copy came through the Synapse door and scan images are never committed; Debraj's full download stays outside the project folder; (3) one idea was added that the plan did not expect: the data is packed in `.tar` archives, so a case has to be unpacked to scratch space before it can be opened. **Notes for later:** case 00495 was looked at before the locked test set exists (format check only, nothing tuned); the Kaggle session restarts and loses its memory when the notebook is renamed. **Carried over:** phone-verify the Kaggle account (GPU and internet stay off until then; Half A's first box is unticked for this reason); send the TCIA helpdesk email; Aspera test and checksum comparison (B1). **Explain-back not passed; the box is unticked and it is repeated at the start of Session 4 before any new work.** Weak answers to revisit: (1) described today as "matching the identifier to the photo of the brain" and a way to "upload a photo of a brain and identify where it is in the data set": nothing is uploaded, ever, and the ID matching is Session 4's job; today was identifying and checking the Kaggle copy and opening one case; said himself that it was a guess; (2) "photo" again (third session running): scans are 3D grids of numbers; (3) first read the five panels as five different slices from top to bottom, then corrected himself: they are one slice shown five ways; (4) called T1ce "grayed out" and T2 and FLAIR "another edit": they are four separate scans, T1ce is taken after a contrast dye is injected, T2 and FLAIR make fluid and swelling bright; (5) could not say what label values 0, 1, 2 and 4 mean (not tumor, necrotic core, edema, enhancing tumor); (6) said the tumor is at the "back left": left and right are not verified until Session 18. Solid: worked out unprompted that `seg` shows only the tumor and that its colours stand for different parts of the tumor; saw that the same region shows up differently in each scan; was honest about guessing.
- **Nov 18, 2026, rules change (agreed with Debraj, made during Session 4 Half A, run on the build model).** At his request, the project rules file "How a session runs" now says: The AI assistant does all the building and runs every command itself, explaining in plain English as it goes; Debraj no longer runs commands, clicks through steps or types mid-session ("He runs commands himself where practical" removed). Steps that truly need him (sign-ins, accepting terms, phone verification, API tokens, sending email, approving a download over 2 GB) are listed together at the start of each session; one that comes up unexpectedly is collected and asked at a natural stopping point. The end-of-session explain-back and the full PI-style checkpoints are unchanged and stay non-negotiable. New the project rules file section "Running Kaggle notebooks": The AI assistant will run Kaggle notebooks with the official Kaggle command-line tool (`kaggle kernels push`, `status`, `output`), planned from the official docs and not yet tested; the one-time phone verification and API token are on the start-of-session list of Buffer B1; the token stays in `C:\Users\debra\.kaggle\`, and `.gitignore` now also blocks `access_token` and `.kaggle/`. `.gitignore` also blocks `exports/` (the private study packs and nightly digests, added Nov 16). Left unchanged on purpose and flagged to Debraj: the tasks that ask for his own words (Session 6 Methods paragraphs; the write-up he drafts himself), because they are about his understanding and authorship, not about running commands.
- **Nov 18, 2026, Session 4 (run on the build model; one day ahead of the plan's Thu Nov 19).** Started with the repeated Session 3 explain-back: **passed**, with one correction (he described opening a case but missed Session 3's main job, checking the Kaggle copy, and its real risk, that the copy may not be identical to TCIA's files); his follow-up answer was right ("anyone can upload anything to Kaggle and name it anything"). Done: project virtual environment `.venv` with pandas 3.1.1, openpyxl 3.1.5, numpy 2.5.5 (first pip try timed out on the connection; worked with `--timeout 60 --retries 5`); scripts `04_look_at_mapping.py`, `04_count_by_earliest_year.py`, `04_check_repeat_scans.py`, `04_make_case_status.py`; `data_lists/case_status.csv` (1,251 cases: `seen_2018` 285, `in_earlier_year_not_2018` 80, `new_in_2021` 886; 1,133 patients, 768 of them in the unseen pool) and `data_lists/README.md`. Findings: the mapping file holds exactly the 1,251 training cases plus 4 BraTS 2020 IvyGAP cases not in 2021; 285 cases in 2018 matches the model's 285 training cases; no case skips a year; no empty year cells. **Correction to an earlier record:** Session 2 recorded the mapping file as 2,040 case rows; it has 1,255 data rows (Session 2 counted Excel's formatted area); fixed in `docs/DATA_ACCESS.md` 8.3, file fingerprint unchanged. **Plan changes agreed with Debraj:** (1) 118 patients have two scans (BraTS 2023 names end `-000` and `-001`; the official BraTS 2023 submission page defines the 5 digits as the case ID and the 3 as the timepoint); `case_status.csv` gets a `patient_id` column and the status is decided per patient (any scan in 2017–2020 marks all of that patient's scans); Debraj asked for a Local ID and Site No check first: Site No and Cohort match for all 118 pairs, but Local ID is `N/A` for every private case, so it could not confirm the pairing; the evidence is the official naming rule; (2) the patient rule removed **0** cases from the unseen pool (all 236 two-scan cases are new in 2021); (3) Session 5 splits by patient, keeping both scans of a person on the same side. Carried over: send the TCIA helpdesk email; Kaggle phone verification and API token (start of B1); Aspera test and checksum comparison (B1). **Explain-back passed.** Weak point to revisit at Checkpoint 1: on why the `patient_id` column matters when it changed nothing, he said it is proof the check ran (a fair second reason); the main reason is the Session 5 split, so one person cannot be in both the locked test set and the development pool or be counted twice. Solid: the three statuses and why leakage fakes good results; named a real risk (a wrong mapping file); the four scan types and the label values 0, 1, 2, 4 all correct at the start of the session; "photo" slip gone.
- **Nov 18, 2026, after Session 4 (two updates from Debraj).** (1) **TCIA helpdesk email sent** by Debraj on Nov 18, 2026, from his university email account, with small edits to the draft ("converted to 8-bit" wording; numbered questions). Recorded in `docs/DATA_ACCESS.md` section 10 and `docs/TCIA_HELPDESK_EMAIL.md`. **Waiting on TCIA's reply** (open items U4, U6, U7); site launch waits on it, the build does not. (2) **Kaggle API token** saved by Debraj at `C:\Users\debra\.kaggle\access_token` (outside the repo; never printed). The AI assistant installed the Kaggle command-line tool in `.venv` (`kaggle` 2.2.5, plus `six` 1.17.0, which kaggle needs but did not install itself) and confirmed the login with two read-only commands: the dataset's three archives are listed at the recorded sizes, and `kernels list --mine` shows the Session 3 notebook under Debraj's account. The first box of Buffer B1 is ticked early. Still carried over: Kaggle phone verification (GPU and internet stay off until then); Aspera test and checksum comparison (B1).
- **Nov 19, 2026, Session 5 (run on the build model; one day ahead of the plan's Fri Nov 20).** **Updates first, from Debraj:** (1) Kaggle phone verification done by him, confirmed today; Session 3 Half A's first box ticked, B1 start list and the project rules file updated; no GPU run done (Session 7 is the first). (2) TCIA replied (Tracy Nolan, TCIA Support Team, ticket TH-60610); reply and Debraj's follow-up recorded word for word in `docs/DATA_ACCESS.md` 10.1 and 10.2. U7 closed (cite each case's source collection from TCIA's mapping table, plus the BraTS papers); U4 and U5 note that Aspera checksums "have occasionally been unreliable"; U6 still open (not answered; his follow-up asks again); new U15 (cases with no TCIA source collection to cite). **TCIA said the first email read as AI-written. From now on Debraj writes all outside emails himself; the AI assistant only checks the facts** (added to the project rules file). **Plan changes agreed with Debraj today:** (a) the 8 demo cases are downloaded straight from the TCIA package and only those files are displayed; Kaggle is for compute only; each of the 8 is compared value by value with its Kaggle copy (Session 14); (b) the Kaggle-vs-TCIA checksum comparison (B1) becomes a secondary check and U4/U5 no longer block launch; the 3D Slicer check by eye (Session 14) is the main check; Limitations note added to `docs/METHODS_NOTES.md`: the full evaluation runs on the Kaggle copy and only the 8 demo cases are compared with TCIA's files; (c) Debraj emails UTM Library's copyright office himself this week (U16); Session 21 creates the data repo only if the reply raises no objection (an explicit yes is not needed); no reply by Session 21 does not count as no objection, so the placeholder fallback is used until a reply comes; if no reply a week after sending, he sends one follow-up himself; (d) the Kaggle copy is credited as compute data (`docs/DATA_ACCESS.md` 3.5); (e) the outside "BraTS 2018 TCGA lists" step was replaced: TCIA's table already showed every TCGA case is `seen_2018` and no unseen case is TCGA, so such a list could only re-confirm excluded cases; instead the 285 seen cases were counted by source and had to come to 285 (they did: 30 `2013` = Collection 4, 167 `TCIA..` = TCGA-GBM 102 + TCGA-LGG 65, 88 `CBICA` = UPENN-GBM 86 + UPENN-GBM_Additional 2). **Done:** `scripts/05_add_source.py` (source and `source_in_tcia` columns added to `case_status.csv`; check B: 0 contradictions; 351 not-in-TCIA cases all match `NotPreviouslyInTCIA.csv`; Site ID disagrees for one case, 01162, 24 vs 23, no effect); `scripts/05_spot_check.py` (5 cases by rule, all agree); `scripts/05_make_split.py` (by patient, stratified by institution and scan count, seed 20261119, reproducible byte for byte): `locked_test.csv` 399 cases / 346 patients, `dev_pool.csv` 487 / 422, `seen_sanity.csv` 20; frozen in commit `93f180b`, pushed before any inference, hash and fingerprints in `docs/METHODS_NOTES.md`. Case 00495 (opened in Session 3 for the file format only) landed in the locked test set and was left there. Carried over: Aspera test and secondary checksum comparison (B1); U6 and U16 replies. **Explain-back passed.** Corrections: (1) Git does not lock the lists, it makes any later change visible; (2) for the baseline scores the main leak is a 2018 training patient in the test set (checks A and B); a patient split across test and dev matters for the fine-tuning stretch goal (the per-patient split). Follow-up (why shuffle within each institution instead of all 768 patients together?), answered the same day: **solid**. He said one shuffle could leave an institution mostly on one side, and shuffling within each institution keeps every institution's share the same on both sides. Two points to add at Checkpoint 1: it also makes the results-by-source table possible (each institution needs cases in the test set), and it cannot help an institution with one patient (Collection 9). Small slip: called the development pool "the data set". Solid: the order (cross-check, split, commit before any model run) and naming a leaky split as the risk.
- **Nov 30, 2026, plan change (Debraj's decision; no session run).** Project paused until exams end on Dec 18 (MAT135 make-up test Dec 4, CHM110 last), because grades come first. Status today: Sessions 1–5 done; Session 6 (Checkpoint 1), Buffer B1's Aspera and checksum boxes, and everything from Session 7 on are open. New catch-up block Dec 19–22 covers Sessions 6–18 (block added before Session 31); Sessions 19–34 move to January and are re-planned at Session 35 on Jan 10; cutting the stretch goal is proposed, to be decided then. Jan 31 is a soft, self-set target; early-to-mid February is fine. Google Calendar updated to match: Nov 30 – Dec 18 sessions removed, Dec 19–22 set as full catch-up days; January events left unchanged until Session 35. The daily Notion sync and 4 a.m. report will show no activity until Dec 19; that is expected.
- **Dec 18, 2026, plan change (Debraj's decision; no session run).** No hard deadline. This is a personal project, not a school assignment, so there are no consequences for missing a date. All project dates, including Jan 31, 2027, are self-set pace targets, kept so the project does not drag on longer than it needs to. Section 2 retitled and reworded; "deadline" and "hard stop" wording changed in section 5.10, Buffer B5 and the Jan 31 heading; a pace rule added to `docs/PROJECT_RULES.md`; a note added to `PROJECT_BRIEF.md`. No session, method or case list changed.
- **Dec 18, 2026, catch-up starts (Debraj's decision; build model).** Pending edits from Nov 30 and Dec 18 committed (`00e402f`). Frozen lists re-checked: the SHA-256 fingerprints of `locked_test.csv`, `dev_pool.csv`, `seen_sanity.csv` and `case_status.csv` as stored in Git at HEAD are identical to those recorded in `docs/METHODS_NOTES.md` section 1; the only later commit touching `data_lists/` (`a5997c9`) changed `data_lists/README.md` only. **Catch-up rules approved by Debraj today** (catch-up block before Session 31, section 8 "Parked learning", temporary exception in `docs/PROJECT_RULES.md`): building may finish without explain-backs during the catch-up; Checkpoints 1–4, Sessions 23–25, every explain-back box, the paper exercises and his own-words paragraphs are parked, not cancelled; the project is not shown to professors, TAs or labs until the parked learning and the main review are done; Sessions 7–10 use `seen_sanity` cases, not the locked test set, because the plan had a locked-test case scored before the metric rules (Session 11). New file `docs/LEARN_LATER.md` for study notes and questions. Committed and pushed before any model run.
- **Dec 18, 2026, Buffer B1 (part), Sessions 7, 8, 10 and most of 9 (catch-up; build model; no explain-backs, per the catch-up exception).** **B1:** IBM Aspera desktop client 1.1.2 installed (winget, IBM's own installer; Debraj accepted the licence). The built-in browser pane cannot reach the Aspera app on the laptop, so the test download (`.sums` file and `BraTS2021_00118_seg.nii.gz`) is being done by Debraj in his own browser; still open. **Session 7:** Kaggle command-line GPU runs work (private script kernels, "GPU T4 ×2", kaggle 2.2.5). Bundle v0.5.4 from MONAI's official Hugging Face repo, pinned to commit `370f7f9` (0.5.5 exists since Dec 11, 2026, adding only an AMD config). Kaggle now runs Python 3.13 / numpy 2.1, which cannot hold the bundle's MONAI 1.4.0, so every run builds a Python 3.11 environment with the bundle's exact declared versions (MONAI 1.4.0, PyTorch 2.4.0, numpy 1.24.4, nibabel 5.2.1, pytorch-ignite 0.4.11): a change in how the model is run, not in the method. Seen case `BraTS2021_00106` (not locked-test, per the catch-up rules): 0.69 s, 2,981 MB GPU memory; input order T1c, T1, T2, FLAIR and output order TC, WT, ET confirmed; our readable code and the bundle's own pipeline differ in 17 of 8,928,000 voxels. **Session 8:** `evaluation/metrics.py` (regions, Dice) with 8 known-answer tests passing; seen-case Dice WT 0.9504, TC 0.9329, ET 0.8747 (optimistic); prediction saved with the input's affine. Scoring is done on the laptop from downloaded files (nibabel 5.5.0, scipy 1.18.1, matplotlib 3.11.2 added to `.venv`). **Session 9:** 3D Slicer 5.12.4 installed; header says the tumor of 00106 is on the patient's right; Slicer reads the same tumor position and shows the axial view in radiological convention with the tumor on the screen's left; `docs/ORIENTATION.md` started; **waiting on Debraj's check by eye** (two boxes unticked). **Session 10:** all 20 seen cases run; seen-case mean Dice WT 0.8923, TC 0.8661, ET 0.7619 (optimistic; within the rule set in advance); channel swap drops mean Dice to 0.35 / 0.18 / 0.19; reference-vs-itself = 1.0; three seen cases have no ET in the reference (two score ET 0, one is 0 / 0), to be handled in `METRIC_RULES.md`. A wrong comment in the Session 8 picture script (said "front at top" when it was at the bottom) was found and fixed; scores unaffected. Parked: Session 7 "read inference.json together", Session 8 paper exercises, explain-backs (section 8). Study notes in `docs/LEARN_LATER.md`.
- **Dec 18, 2026, Session 11 Half B and Session 12 (catch-up; build model).** `docs/METRIC_RULES.md` and the exact demo-case selection rule (`docs/METHODS_NOTES.md` 7) drafted before any locked-test case was run, explained to Debraj and **approved by him on Dec 18, 2026**; committed and pushed before the locked-test run. Choices: score the merged label map; symmetric HD95 at the 95th percentile, defined as MONAI's; empty regions: miss or false alarm = Dice 0 and HD95 373.13 mm (scan-box diagonal; our own choice; the BraTS 2021 paper gives no rule and the BraTS 2023 scoring code uses 374), both empty = Dice 1 and HD95 0; a second view over cases with the region present; demo cases only from the 251 locked-test cases with a named TCIA collection (U7, U15). Session 12: HD95 in `evaluation/metrics.py`, 14 tests pass (including a brute-force check); our Dice and HD95 match MONAI 1.4.0 on 5 seen cases; `scripts/score_run.py` scores whole runs; the batch script's dry run was the 20-case seen run. Parked: HD95 on paper (Session 11). Still open: Session 9 check by eye and the B1 TCIA download (both waiting on Debraj).
- **Dec 18, 2026, Session 12 run launched and Session 16 (catch-up; build model).** The 399-case locked-test run was built from the frozen list (fingerprint checked) and started on Kaggle at 16:52 ET, 20 seconds after the approved metric rules were pushed (commit `16b8ecc`). `scripts/13_summarize.py` written and tested on seen-case data only. **Session 16:** site in `site/` written by hand (no starter template): `index.html`, `src/main.js`, `src/style.css`, `vite.config.js`, `package.json`; Vite 8.4.4 and NiiVue 0.69.0 (stable; 1.0 is still a release candidate), exact versions. Scans for development are served only by the development server from `C:\BrainTumorData\web_dev` (a test build held no scan files). Seen case 00106's T1c shows in the 2 × 2 layout; click and scroll move one shared crosshair; 3D rotates; crosshair position readout added (mm match the file header; NiiVue's own voxel numbers do not, because it reorients scans, so they are not shown). Zoom left for Debraj to check by hand. NiiVue's default is neurological convention (L on screen left); Session 18 changes it.
- **Dec 18, 2026, Session 17 (catch-up; build model).** Outlines added to the viewer for seen case 00106 (development only): the AI and expert-approved reference label maps are loaded into memory, checked (same grid as the scan; labels only 0, 1, 2, 4) and drawn through one colour layer the page computes itself. One outline: each voxel takes the colour of the innermost region switched on (WT blue, TC orange, ET aqua). "Both, compared": the same three colours mean reference only, AI only, and agree, over the regions switched on. Colours passed the colour-blind palette check against a dark background; a written legend always says what each colour means. The coloured voxel counts on the page equal the Python counts exactly (for example ET: 2,395 / 10,694 / 45,667). NiiVue's own outline settings apply to all layers at once, which is why "both" uses colours, not fill plus outline (an option PLAN.md allows). The "not for diagnosis" banner is now pinned to the top of the window. Opacity slider works; no console errors; a test build holds no scans and no testing hook.
- **Dec 18, 2026, Session 18 (catch-up; build model).** Viewer switched to radiological convention (NiiVue `isRadiologicalConvention: true`; NiiVue's default is the opposite), with a note for visitors; NiiVue shows one side letter per 2D view ("R" on the screen's left), not both. Proof on two seen cases with tumors on opposite sides: 00106 (patient's right) and 00107 (patient's left, chosen by a written rule). For each, the file header, 3D Slicer and the website agree on the side, the crosshair placed at Slicer's tumor centre reads back the same mm, and clicking either half of the axial view gives x values that place the patient's right on the screen's left. Screenshots kept in `C:\BrainTumorData\figures` (they show a brain) and described in `docs/ORIENTATION.md` section 4. The development page can load a case from its address (`?case=`). Still open: Debraj's checks by eye (Session 9, and the viewer).
- **Dec 18, 2026, Buffer B1 (Aspera test) and Debraj's checks.** Debraj downloaded `RSNA-ASNR-MICCAI-BraTS-2021.sums` and `BraTS2021_00118_seg.nii.gz` through IBM Aspera in his own browser and checked them; the AI assistant checked again: 407,245 lines of MD5 plus path; the seg file's MD5 matches its line (U3, U4 closed; `docs/DATA_ACCESS.md` 8.5). TCIA's 00118 outline equals the Kaggle copy in every voxel. Copies in `C:\BrainTumorData\meta` and `C:\BrainTumorData\tcia_cases`, not in the repo. **Session 9 finished:** Debraj's Slicer check by eye agrees with the header on both cases (00106 tumor at L 103.3, patient's right; 00107 at L 165.0, patient's left; `docs/ORIENTATION.md` 2.3). Viewer checked by Debraj by hand (zoom, scroll, crosshair, 3D rotation). At his request the viewer now shows side letters on all four edges (R left, L right). Still open in B1: the MD5 comparison of the whole Kaggle copy (U5).
- **Dec 18, 2026, Buffer B1 finished (secondary checksum check).** A private CPU-only Kaggle run computed the MD5 of every file in the Kaggle copy (6,266 files, 91 s); compared on the laptop with TCIA's `.sums` list by file name: 6,255 of 6,255 NIfTI files match, none differ, none missing. Checked by an independent anchor (00118's outline) and by a planted difference that was caught. U5 closed (`docs/DATA_ACCESS.md` 8.6).
- **Dec 18, 2026, Session 13 (catch-up; build model; no explain-back, per the catch-up exception).** All 399 locked-test cases scored, none missing (`a7af7a9`). Summary, by-source and held-out-vs-seen tables, Dice histograms and the worst-20 list in `results/`; the 5 worst cases measured (`docs/METHODS_NOTES.md` 10). Histogram fixed so single failed cases are visible. Held-out averages are higher than the 20 seen cases; checked as a possible bug (file pairing, copies, leakage, MONAI cross-check on 5 locked cases): nothing found. Stopped before Session 14 at Debraj's request.
- **Dec 18, 2026, correction after the independent audit (finding F01).** Earlier entries and documents said the model was trained on all 285 BraTS 2018 cases and learned from the 20 sanity cases. The model card splits the 285 into 200 training, 42 validation and 43 testing, with no published case list, so the correct meaning is: cases from the BraTS 2018 set used to develop the model; their individual training assignments are unknown, so all 285 are excluded from the test. Corrected in `docs/METHODS_NOTES.md`, `docs/METRIC_RULES.md` (label wording, recorded under "Changes after approval"), `docs/LEARN_LATER.md`, `data_lists/README.md`, PLAN.md section 3, script comments and the generated seen-case labels. Old log entries are left as written. No score, list or file name changed.
- **Dec 18, 2026, results completed after the audit (findings F02, F03).** Added: the count of cases where both outlines exist but share no voxel (WT 1, TC 2, ET 3; recorded in `docs/METRIC_RULES.md` under "Changes after approval"; no score changed); the 8-institution-group table with every statistic of METRIC_RULES 5 and patient counts (`results/summary_by_institution.csv`; the 10-label table kept); all cases next to reference-present cases (`results/summary_all_vs_present.csv`). MONAI cross-check on the 5 lowest-numbered locked-test cases done as the rules require: agrees to 2.7 × 10⁻⁸ in Dice (`results/pipeline_checks/session13_monai_check_locked.json`).
- **Dec 18, 2026, limitations added after the audit.** In `docs/METHODS_NOTES.md` Limitations: our averages versus the model card's (different cases, not better performance); 172 of 399 test cases from the University of Pennsylvania, which also supplied 88 of the 285 BraTS 2018 cases; how the held-out and sanity groups differ, with no cause claimed; and no eligible demo case lacks enhancing tumor (verified: 0 of 250), so the approved rule's fallback will be used in Session 14 (finding F07). The rule is unchanged.
- **Dec 18, 2026, comparison view fixed (audit finding F04).** "Both, compared" now compares exactly one region chosen by the visitor and names it in the legend; the region switches stay for single outlines; "No overlay selected" when none is on. Colour rules moved to `site/src/regions.js`, tested against a hand-written truth table for all 48 comparison and 32 single-outline cases (`npm --prefix site test`). Locked-test case 01558 (laptop only): ET comparison gives 468 AI-only voxels, as Python counts. 00106 counts unchanged. Build checked: no scan files, no testing hook.
- **Dec 18, 2026, worst case 01628 checked (audit request).** A private CPU-only Kaggle run copied the case's five files; all five match TCIA's MD5 list, the run's reference equals TCIA's outline voxel for voxel, and scans, reference and prediction share one grid and affine. The zero overlap is real, not a file mix-up: the reference is a small outline on the patient's right, the AI's outline sits lower on the patient's left, 19.6 mm away at the closest. Described in `docs/METHODS_NOTES.md` 10.2, with no medical cause suggested. Model not re-run.
- **Dec 18, 2026, audit findings sorted.** The other findings of the independent audit of `2791eec` are listed in section 8: F05, F10, F11, F12 and F18 (with F17, already U6/U16) are needed before any public release with real cases; F06, F08, F09, F13, F14, F16, F19 and F21 are should-fix; F15, F20 and F22 won't be done now, with reasons. Nothing in that list was built. The audit report is kept outside Git in `exports/audits/`. Stopped before Session 14 at Debraj's request; Session 14 (picking the demo cases) starts Dec 19.
- **Dec 19, 2026, Session 14 (most of it; catch-up; build model; no explain-back, per the catch-up exception).** Laptop matched GitHub at `fbfe65f`. The approved demo rule (`docs/METHODS_NOTES.md` 7) applied by `scripts/14_choose_demo_cases.py`: 250 eligible cases; shortlist of 12 in four groups; slot 4(b) used its stated fallback (no eligible case lacks enhancing tumor). The 12 cases' 60 files (120.9 MB) fetched from the Kaggle copy by a CPU-only run; all match TCIA's MD5 list, share one grid per case, and every reference equals the scored copy. Debraj checked all 12 in 3D Slicer, one at a time: files fine, none dropped. Notes: 00077 has curved streaks on T1 (fainter on T1c), likely an MRI artifact, cause not confirmed; 00732 has 626 AI voxels just outside the brain (0 reference voxels outside the brain in any of the 12). At his request the Slicer script now fits the whole brain in every view. **Corrections found by Debraj:** (1) ties: 00477 and 00526 are exactly equally far from the median, but computer rounding put 00526 first; the script now treats distances equal to 12 decimals as ties; rerun gave the same 12 and the same final 8, only the order in group 1 changed; (2) the AI assistant first said the 8 came 6 from UCSF-PDGM and 2 from UPENN-GBM; it is 7 and 1 (Limitations note added). **Final 8 confirmed by Debraj:** 00477, 00526, 00077, 00006, 00021, 00753, 01054, 00732; reserves 01074, 01085, 00621, 00605 (`results/demo_cases.csv`, with source collections and citations; `docs/DATA_ACCESS.md` 3.6; U15 does not arise for the demo). Carried over: Debraj downloads the 8 from TCIA with Aspera; the AI assistant compares them with the Kaggle copies (MD5, grid, orientation, every voxel); Debraj checks them in Slicer. Session 15 waits for that.
- **Dec 19, 2026, Session 14 finished (TCIA files).** Debraj downloaded the 8 demo case folders from TCIA with Aspera in his own browser (40 files, 82,403,500 bytes); the AI assistant moved them from Downloads to `C:\BrainTumorData\tcia_cases`. `scripts/14_compare_tcia_kaggle.py`: all 40 files have TCIA's listed MD5, are byte for byte the Kaggle copies, and match in shape, voxel size, affine, orientation and all 357,120,000 voxels; a planted one-voxel change in a scratch copy was caught. Debraj checked all 8 TCIA cases in 3D Slicer, one at a time: files fine. Source collections and citations recorded (`docs/DATA_ACCESS.md` 3.6, 8.7). Session 14's building boxes are all ticked; its explain-back stays parked.
- **Dec 19, 2026, Session 15 Half B (catch-up; build model; Half A, Checkpoint 3, stays parked).** Debraj stepped away and asked the AI assistant to continue through Sessions 15B, 19 and 20, committing after each, with no deployment and stopping before Session 21. `scripts/prepare_web_case.py` written and run on TCIA case 00477: 4 scans clipped at their 99.5th-percentile brain brightness and stored as 8-bit, outlines copied exactly, `case.json` with scores and source; 6.1 MB against 11.3 MB of originals. Nothing flipped or moved: every written file re-read and checked by nibabel (position, values, correlation above 0.99, outlines equal) and by 3D Slicer's own reader (same voxel-to-patient matrix, same outline, same tumor centre). **Waiting on Debraj:** his check by eye in Slicer (box unticked); whether the 99.5th-percentile clip is acceptable (a display choice made by the AI assistant).
- **Dec 19, 2026, Session 15 Half B, check fixed (Debraj's decisions).** Running the web script on the other 7 cases, the AI assistant's own check (correlation above 0.99 with the original) failed on the T1c of 00077, 00006 and 00021; work stopped and Debraj was told. Cause: clipping a long bright tail, which is intended. First-run reports committed as they were (`f30c8b5`). **Approved by Debraj:** (1) compare with the clipped original (above 0.999) and require the brightness order kept, raw correlation still reported; proven to fail on a flipped, a shifted and a wrong-affine scratch copy, which were deleted; all 8 rerun, all pass, all 48 web image files unchanged; (2) the 99.5th-percentile clip is kept for every scan of all 8 cases, as a display choice he approved; share of reference ET pure white on the web T1c recorded per case (0.0% to 18.5%). Debraj's Slicer check of 00477 opened for him; box stays unticked until he answers.
- **Dec 19, 2026, Session 19 (catch-up; build model; explain-back parked).** `scripts/19_make_cases_json.py` writes `cases.json` (the 8 demo cases in rule order) after checking each case's web files passed and are unchanged (SHA-256) and that each `case.json`'s scores equal `results/locked_test/metrics_per_case.csv` exactly. Site: case picker (only listed cases open; choosing one reloads the page), "Loading…" message, scan switch (T1c on start; T1, T2, FLAIR downloaded only when asked, checked to be on the outlines' grid, cached), scores panel (Dice 3 decimals, HD95 1 decimal, one plain sentence per region, wording for misses, false alarms and both-empty in `site/src/scores.js`, tested by `site/test/scores.test.mjs`), source collection and citation per case. Checked in the browser on this laptop: all 8 cases load and show their own numbers; 24 table rows and 8 AI coloured-voxel counts equal the results file (0 differences, `results/web_cases/site_check_session19.json`); all four scans switch in both directions with the outline kept on top. **Left for Debraj:** the two-sentence case descriptions in `results/demo_cases.csv` are not shown on the site, because they round Dice to 2 decimals and `docs/METRIC_RULES.md` 5 says 3; this includes the 00077 image-quality note.
- **Dec 19, 2026, Session 20 (catch-up; build model; explain-back parked). Stopped here, before Session 21, as Debraj asked.** Three pages: Viewer, Results & Methods (`site/results.html`), About (`site/about.html`), each with the not-for-diagnosis banner as the first thing on the page (pinned while scrolling) and the same navigation. Results & Methods: what was tested (pretrained model, not trained by this project), the locked-test summary table built by `site/src/summary.js` straight from `results/summary.json` (tested by `site/test/summary.test.mjs`; cross-checked in the browser against the file by separate Python code: 27 cells and 1 sentence, 0 differences, `results/web_cases/site_check_session20.json`), the display-copy statement Debraj asked for, and the data citation. About: Debraj Karmaker, independent and not affiliated with or endorsed by the University of Toronto or UTM, and a draft of what was AI-assisted. Vite: the development server may read only `site/` and `results/` (a file elsewhere, PLAN.md, was refused with 403); the three pages are listed for the build. A test build on this laptop packed the three pages with no scan files and was deleted; nothing published. Found and fixed: on a phone the wide table made the page shrink; it now scrolls sideways in its own box. **For Debraj:** review the About page wording (his name, UTM, the AI-assistance statement) before anything is published.
- **Dec 19, 2026, after Session 20 (Debraj's checks and decisions).** (1) Debraj's Slicer check by eye of 00477's web T1c over the original: nothing moved, jumped or flipped; Session 15 box ticked (`results/web_cases/slicer_eye_checks_web.csv`). (2) 3D Slicer's no-window check run on the other 7 web cases: all pass. (3) Case descriptions regenerated with Dice to 3 decimals (METRIC_RULES 5) and shown on the viewer page, with the 00077 streak note and the 00732 outside-the-brain note; only the description column of `results/demo_cases.csv` changed; `case.json` and `cases.json` updated; 48 web image files unchanged (SHA-256). (4) About page: no institution named ("a first-year Life Sciences student"; "not affiliated with or endorsed by any institution"), no AI tool named ("AI coding assistants"), and the sentence saying he wrote all outside emails himself removed because it was not true (the first TCIA email was AI-drafted; `docs/DATA_ACCESS.md` 10). `docs/PROJECT_RULES.md` and this plan updated to match. Statements on the About page that the records do not fully support were listed for Debraj. Nothing published; Session 21 not started.
- **Dec 19, 2026, records (Part 1 of Debraj's run list).** TCIA's answer to his follow-up (Thu Nov 19, 2026, 10:27 AM, Tracy Nolan, TH-60610), missed at the time, recorded word for word in `docs/DATA_ACCESS.md` 10.3: TCIA cannot advise or assess; not permission and not a refusal; the Data Analysis Center question stays unanswered; no second follow-up. U6 updated everywhere; **how the launch gate reads now is Debraj's decision (open)**. Library email sent Dec 19, 2026 to Yayo Umetsubo, UTM Library (first draft by Debraj, corrected by an AI assistant): U16 sent and waiting; no reply is not "no objection"; one follow-up after Jan 9, 2027 if no reply. "De-identified" source recorded (TCIA's 2017 *Scientific Data* paper, checked on PubMed; about TCIA in general; the collection page says "brain-extracted"). About page: Debraj's wording for what the project does and what was AI-assisted; "reviewed the work" left out until Sessions 32-34. `docs/PROJECT_RULES.md`: UTM removed from his description.
- **Dec 19, 2026, Slicer saves of Dec 18 checked (Part 2 of Debraj's run list; look only, nothing changed, moved or deleted).** `scripts/check_slicer_saves.py`, `results/pipeline_checks/dec19_slicer_save_check.json`. Found one save, Dec 18, 2026, 6:59 PM: a scene file `C:\Users\debra\OneDrive\Documents\2026-12-18-Scene.mrml` (Slicer's default scene folder; it points only to 00106's T1c, a new `Reference (expert-approved).seg.nrrd` in 00106's case folder and a new `Model prediction.seg.nrrd` in `kaggle_out\07_one_case\predictions`), its thumbnail `2026-12-18-Scene.png` (not opened; probably a picture of the brain, in a OneDrive-synced folder, private), and a second new `Reference (expert-approved).seg.nrrd` in 00107's case folder. All are new files next to the originals; no original was overwritten. Checks: all 111 original scans and reference outlines in `C:\BrainTumorData\cases` and `tcia_cases` (including 00106 and 00107) match TCIA's MD5 list; every file of the locked-test run (1,597, including all 399 prediction label maps) and of the one-case run, and the copies of 00106's prediction, are byte-for-byte identical to a fresh download of the same Kaggle runs' output (`C:\BrainTumorData\kaggle_out\recheck_dec19`, about 107 MB, downloaded Dec 19, 2026; no model run). No Slicer file is in the repo. **For Debraj:** whether to keep or delete the five saved files (his files; not touched).
- **Dec 19, 2026, Session 26 (Part 3 of Debraj's run list, catch-up exception, no explain-back).** Results & Methods page: dataset, model and fair-test sections drafted from `docs/METHODS_NOTES.md` 1–6 and 8, and the full citation block from `docs/DATA_ACCESS.md` 3.1–3.6. All page text is a **draft by the AI assistant for Debraj to rewrite**. New `scripts/check_site_numbers.py`: every number in a sentence is tagged with the record it comes from and recomputed from `results/` and `data_lists/`; any other number must be on a short allowlist with a reason (versions, licence names, the 0.5 threshold); it was shown to fail on a wrong number and an untagged one. The Synapse acknowledgement sentence (DATA_ACCESS 3.6 said to copy it from the Kaggle page) was copied from the page text the Kaggle tool returns. Not stated because no record supports it: a GitHub link for NiiVue, an author name for the MONAI bundle.
- **Dec 19, 2026, Session 27 (Part 4 of Debraj's run list, catch-up exception, no explain-back).** Results & Methods page: a Results section (table from `results/summary.json`, two charts drawn by `scripts/27_make_charts.py` as SVG in `results/figures/`, no brain pictures), two failure cases (`00021` marked too little, `00753` marked too much; measurements only, cause stated as not known, links to each case in the viewer) and a Limitations section with every note from `docs/METHODS_NOTES.md`. All text is a **draft by the AI assistant for Debraj to rewrite**. `scripts/check_site_numbers.py` now checks 88 numbers in the text against the records. Failure-case box left unticked (no images). Removed while checking claims: a guessed reason why 7 of 8 demo cases are UCSF-PDGM, and the statement that a file mix-up was ruled out for the two failure cases (the records show the files match TCIA's, not more).
- **Dec 19, 2026, Session 28 (Part 5 of Debraj's run list, catch-up exception, no explain-back).** About page finished (his wording unchanged; a "Data and credit" section added). README rewritten as a **draft by the AI assistant for Debraj to rewrite**: status (not online yet, no link), what it is and is not, a results block generated from `results/summary.json` by the new `scripts/make_readme_results.py`, how the evaluation was done, how to run the site and the tests, licences, attribution and the AI Assistance Disclosure (About-page wording, no AI tool named). `scripts/check_site_numbers.py` now also checks the README: the results block must equal the script's output (shown to fail when one value was changed), and any other number must be a date, a section pointer, list numbering or on the allowlist. README box left unticked: no live link yet.
- **Dec 19, 2026, end of Debraj's run list (Parts 1–5 done; Part 6 not started).** Final checks: `evaluation/test_metrics.py` 14 of 14 pass; `npm --prefix site test` all pass; `scripts/check_site_numbers.py` 88 numbers equal the records. All three pages checked in the browser at desktop and phone width (375 px): the banner stays at the top, nothing is wider than the screen after one fix (long citation links now wrap). Test build: 3 pages and the 2 chart files, no scan or picture files; build folder deleted. **Part 6 (Session 29) not started, waiting for Debraj:** there is no reproducibility notebook to tidy yet (only `notebooks/01_first_look.ipynb` from Session 3), so it would have to be written new, and its form (a Kaggle notebook, or Colab with an "Open in Colab" link as PLAN says) is his decision. Session 29 boxes left unticked.
- **Dec 19, 2026, fixes after Debraj's review of the run list.** (1) Results & Methods, "Two failure cases": the text said they were the lowest-scoring of their kind, which is false for the whole test (00753 is second lowest; `BraTS2021_01628`, mean Dice 0, is lowest but was not eligible). Now: lowest of their kind among the 250 cases eligible for the demo, one sentence on what eligible means, and 01628 named as lowest in the whole test (both checked by `scripts/check_site_numbers.py`). Checked for the same mistake: README, case descriptions, `cases.json` group label ("one of the lowest overall scores": true, 00021 is 8th and 00753 2nd lowest of 399) and the docs; no other instance. (2) Charts: each Dice case below 0.5, and each HD95 case from 10 to 40 mm, is also drawn as one dot below the axis (overlapping dots stacked); bars, bins and scales unchanged; the script counts the dots in the saved SVG against the printed counts (Dice 7, 21, 16; HD95 56, 48, 40) and stops if they differ. (3) README sentence replaced with "This project checks which cases the model had not seen, evaluates it on them, and shows examples in a viewer." No other sentence conflicts with the AI disclosure. (4) **Clean-up approved by Debraj:** the five files Slicer saved on Dec 18 (`2026-12-18-Scene.mrml` and `.png` in OneDrive Documents; `Reference (expert-approved).seg.nrrd` in the 00106 and 00107 case folders; `Model prediction.seg.nrrd` in `kaggle_out\07_one_case\predictions`) and the folder `kaggle_out\recheck_dec19` were each confirmed by size and time against the Part 2 report, then moved to the Recycle Bin (not deleted permanently). Afterwards: 111 of 111 original scans and outlines match TCIA's MD5 list; the locked-test run still has 1,597 files with 399 prediction label maps and the one-case run 2 files, none changed since Dec 19. (5) **Decisions recorded:** U6, stop waiting on TCIA, not permission; real scans stay offline until (1) the UTM Library replies without an objection (U16), (2) the audit's "Needed before any public release" items are fixed (PLAN.md section 8: F05, F10, F11, F12, F18) and (3) Debraj approves going public. Session 29: a Kaggle notebook written from scratch after Jan 10, 2027; not started.
- **Dec 22, 2026, one-off speed review of the website (outside the numbered sessions, at Debraj's request; no explain-back, waived for this task).** Changed only `site/src/main.js`, `site/src/regions.js` and `site/test/regions.test.mjs`. Case BraTS2021_00006 on this laptop, median times before → after: load 2.16 s → 0.64 s; switch a region 844 → 54 ms; one opacity step 1,076 → 43 ms; a fast 20-step opacity drag 19.9 s → 0.04 s; switch to a scan already downloaded 714 → 181 ms; one 3D redraw 22 → 17 ms. Also fixed: old outline copies were left on the graphics card at every redraw, and the ticked scan type could differ from the scan shown (picked while loading, or after a failed download). Checks: colour-code counts and every pixel identical to before in 22 outline settings and 4 scan types; side letters and crosshair position unchanged; 8 error messages unchanged; all 8 demo cases open; site tests, number check and test build pass, no scan files in the build. Study notes in `docs/LEARN_LATER.md`.
