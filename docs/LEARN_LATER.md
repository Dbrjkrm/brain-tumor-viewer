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
- The test case was a *seen* case (from the BraTS 2018 set used to develop the model), chosen by a fixed rule (first in `seen_sanity.csv`). No locked-test case is touched until the metric rules are approved.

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
- Seen-case scores may be optimistic: the cases come from the BraTS 2018 set used to develop the model (200 training, 42 validation, 43 testing; which case was where is unknown). Corrected Dec 18, 2026: this line first said the model trained on them. They test the wiring, never the model's real ability.
- Some tumors have no enhancing part. Then a few predicted ET voxels give ET Dice 0, and an empty prediction gives 0 / 0. The rule for these must be fixed before the locked-test results exist.
- The batch run checks the case list's fingerprint before it starts, so it can only run on the frozen list.

**Files to read**
- `scripts/10_score_seen_sanity.py`, `kaggle/run_cases_template.py`, `scripts/make_kaggle_run.py`
- `docs/METHODS_NOTES.md` section 6, `results/seen_sanity/seen_sanity_summary.json`

**Questions to answer later (no notes)**
1. Why must the pass/fail rules be written down before the results are seen?
2. If the channel-swap test had NOT changed Dice much, what would that suggest about the pipeline?
3. Why can the seen-case number never be presented as the project's result, even though it is a real measurement?

## Session 11 (Half B): the metric rules (Dec 18, 2026)

**Main ideas**
- The rules for scoring were written and approved before any locked-test result existed, so they cannot be bent to make results look better.
- HD95: how far one outline's edge strays from the other's, in mm, ignoring the worst 5% of edge points. The 95th percentile instead of the maximum stops a few stray voxels from dominating.
- Empty regions need fixed rules. A miss or false alarm gets Dice 0 and the worst possible HD95 (373.13 mm); correctly absent gets Dice 1 and HD95 0. Leaving such cases out would hide failures.
- Demo cases are picked by a written rule (typical, good, two kinds of failure, variety), only from cases whose source collection can be credited.

**Files to read**
- `docs/METRIC_RULES.md`, `docs/METHODS_NOTES.md` section 7

**Questions to answer later (no notes)**
1. Draw two small shapes on paper and work out their HD95 by hand. Why use the 95th percentile and not the maximum distance?
2. Why is it dishonest to leave out cases where the model missed a region entirely?
3. Why are the demo cases chosen "closest to the 87.5th percentile" rather than "the best"?

## Session 12: scoring code, tests, and the big run (Dec 18, 2026)

**Main ideas**
- Edge voxels, distance maps and percentiles make HD95. The code was tested on shapes with known answers and against a slow brute-force version.
- Our Dice and HD95 were compared with MONAI's own functions on 5 seen cases and agreed to tiny rounding differences: an independent check that the code does what the rules say.
- Kaggle only runs the model and saves files; all scoring happens on the laptop with the repo's tested code.
- The locked-test run checks the frozen list's fingerprint before starting and saves each case as soon as it finishes.

**Files to read**
- `evaluation/metrics.py` (HD95 part), `evaluation/test_metrics.py`, `scripts/score_run.py`, `kaggle/monai_check_template.py`
- `docs/METHODS_NOTES.md` section 8

**Questions to answer later (no notes)**
1. What is an "edge voxel", and why does HD95 measure between edges rather than between all voxels?
2. Why compare our code with MONAI's if our own tests already pass?
3. Give an example where Dice is high but HD95 is bad.

## Session 13: reading the results honestly (Dec 18, 2026)

**Main ideas**
- All 399 cases were scored; a result is only "complete" when the count matches the frozen list.
- Mean versus median: a few very bad cases pull the mean down, so the mean sits below the median. That shape is a "long left tail".
- When a result is surprising (here: held-out scores higher than the seen cases), first look for a bug: wrong file pairing, a copied file, leakage. Only then think about real reasons.
- A worst case is described by measurements (voxel counts, overlap, distance between centres), not by guessing a medical cause.

**Files to read**
- `results/summary.json`, `results/worst_20_cases.csv`, `results/worst_5_measurements.csv`, `results/figures/dice_histograms.png`
- `docs/METHODS_NOTES.md` section 10

**Questions to answer later (no notes)**
1. Why is the WT mean (about 0.91) lower than its median (about 0.94)?
2. In case 00753, work out Dice from 2,584 shared voxels, 6,880 reference voxels and 56,862 AI voxels.
3. Case 01558 has WT Dice 0.94 but TC and ET Dice 0. How can both be true?
4. Name two checks that would catch a prediction being paired with the wrong case's reference.

## Session 16: first pixels in the browser (Dec 18, 2026)

**Main ideas**
- `index.html` is the page's skeleton (banner, title, a canvas). `src/main.js` is the program that runs in the browser: it creates NiiVue and loads the scan. `package.json` lists the tools the site needs (Vite, NiiVue) and the commands (`npm run dev`, `npm run build`).
- Vite runs the site on the laptop at `http://localhost:5173` and, later, packs it into plain files for the web.
- Scans never go in the project folder: during development, a small rule in `vite.config.js` hands them out from `C:\BrainTumorData\web_dev`, and that rule does not exist in a built site.
- NiiVue draws with the graphics card (WebGL). All four views share one crosshair, so clicking one view moves the others.
- NiiVue starts in neurological convention (patient's left on screen left). The project needs radiological convention, which is Session 18's job.

**Files to read**
- `site/index.html`, `site/src/main.js`, `site/vite.config.js`, `site/package.json`
- `docs/METHODS_NOTES.md` section 9

**Questions to answer later (no notes)**
1. What does each of `index.html`, `main.js` and `package.json` do, in one sentence each?
2. Why do the scans live outside the project folder, and how does the page still get them during development?
3. Clicking the tumor showed "x = −90 mm". Using `docs/ORIENTATION.md`, which side of the patient is that, compared with the middle of the brain?

## Session 17: tumor outlines and region switches (Dec 18, 2026)

**Main ideas**
- The outlines are label maps (0, 1, 2, 4) on the same grid as the scan. The page checks the grid and the labels before showing anything.
- One coloured layer is computed voxel by voxel from the switches: in single view, the innermost region switched on decides the colour; in "both", the colour says who marked the voxel (reference only, AI only, both).
- Colours were chosen with a colour-blind check, and a written legend always says what each colour means, so colour is never the only clue.
- The picture was proven right by counting: the number of voxels of each colour on the page equals the count from the Python code.

**Files to read**
- `site/src/main.js` (functions `singleCode`, `bothCode`, `redraw`), `site/index.html`
- `docs/METHODS_NOTES.md` section 9

**Questions to answer later (no notes)**
1. With only TC switched on, what colour does a voxel with label 4 get in the single view, and why?
2. In "both, compared" for ET, what does an orange voxel mean about the model?
3. Why count voxels to check the viewer, instead of just looking at the picture?

**Correction, Dec 18, 2026 (audit finding F04):** "Both, compared" used to compare all switched-on regions at once, which (because the regions are nested) only ever compared the whole tumor. It now compares one region at a time. Question to answer later: the AI says label 2 and the reference says label 4 at one voxel. Which colour does that voxel get when comparing WT, TC and ET, and why?

## Session 18: left and right, proven (Dec 18, 2026)

**Main ideas**
- NiiVue's default is neurological convention (patient's left on screen left). One setting switches it to radiological, which matches 3D Slicer and radiology practice.
- The proof uses three independent sources that must agree: the file header (our code), 3D Slicer, and the website, on two cases with tumors on opposite sides.
- "Measured, not just seen": clicking the left and right halves of the screen and reading the x position in mm shows which side of the screen is the patient's right.
- The second case was chosen by a rule written before looking, so it was not picked because it "looked right".

**Files to read**
- `docs/ORIENTATION.md` sections 4.1 to 4.3, `site/src/main.js` (the `new Niivue({...})` options)

**Questions to answer later (no notes)**
1. Why test two cases with tumors on opposite sides, instead of one case twice?
2. A brain's centre is at x = −118.6 mm and a click reads x = −85.2 mm. Which side of the patient is that point on?
3. If someone deleted `isRadiologicalConvention: true`, what would visitors see wrongly, and which check would catch it?

## Session 14: choosing and checking the demo cases (Dec 19, 2026)

**Main ideas**
- The 8 cases on the website were chosen by a rule written and approved *before* any locked-test result existed, then applied by a script. That stops anyone (including us) from picking cases that make the model look good.
- The shortlist has four groups: typical (near the median score), good (middle of the top quarter, not the very best), clear failures of two kinds (marked too little, marked too much), and variety (very small or very large tumors).
- A case may only be dropped for a problem with the files, never for how the AI outline looks. The check was done twice: by code (checksums, grids, labels) and by eye in 3D Slicer.
- Computers store numbers with about 16 digits, so two numbers that are equal on paper can differ in the last digit. A rule that says "ties go to the lower case number" has to treat such near-equal numbers as equal, or the computer quietly breaks the tie its own way.
- An image artifact (the streaks on 00077's T1) is not damage to the file: the file is exactly TCIA's (same MD5). It is recorded, not fixed.

**Files to read**
- `docs/METHODS_NOTES.md` sections 7 and 7.1, and the last two Limitations
- `scripts/14_choose_demo_cases.py`, `results/demo_selection/shortlist_12.csv`, `results/demo_cases.csv`

**Questions to answer later (no notes)**
1. Why does the "good" group take cases near the 87.5th percentile instead of the 3 best cases?
2. The median of 250 numbers is the average of the 125th and 126th. Why does that make those two cases tie, and which one does the rule put first?
3. In case 00732 the AI marked 626 voxels outside the brain, and the reference marked none. Is that a reason to drop the case? Why or why not?

**Added after the TCIA download (same day)**
- TCIA's own files were compared with the Kaggle copy in two ways: the MD5 fingerprint (are the bytes identical?) and the picture itself (same grid, same position information, same value in every voxel). Both agreed for all 40 files.
- A check is only trusted after it has been seen to fail: one voxel was changed on purpose in a scratch copy, and the check caught it.

4. If the MD5s of two files are equal, why must every voxel also be equal? And why can two files with equal voxels still have different MD5s (think of Session 3's note on compression)?

## Session 15 Half B: web files (Dec 19, 2026)

**Main ideas**
- A web copy has to be small, so each scan becomes 8-bit: 256 grey levels instead of up to 65,536. The brightest 0.5% of brain voxels are cut off ("clipped") so a few very bright spots don't make everything else dark.
- The position information (affine, qform, sform) is copied unchanged from TCIA's file. That is what keeps left and right correct.
- "Nothing flipped" was checked by two independent readers (nibabel in Python, and 3D Slicer), and by comparing the picture itself: a flip would scramble which voxel holds which brightness.

**Files to read**
- `scripts/prepare_web_case.py` (the comment at the top), `docs/METHODS_NOTES.md` section 11

**Questions to answer later (no notes)**
1. What is lost when a scan is converted to 8-bit, and why does it not affect any score?
2. Why is a voxel-by-voxel correlation between the original and the 8-bit copy a good test for a flip?
3. Why are the outlines copied exactly instead of being converted like the scans?

## Session 15 Half B, addendum: the check that failed (Dec 19, 2026)

- The first flip check (correlation above 0.99 with the original scan) failed on 3 T1c scans. The files were fine; the check was measuring the clipping too. It was changed only with Debraj's approval, after the failure was committed, and the new check was shown to catch a flip, a one-voxel shift and a wrong affine.
- Question to answer later: why must a changed check be tested on deliberately broken copies before it is trusted?

## Session 19: case picker and scores (Dec 19, 2026)

**Main ideas**
- `cases.json` is a menu: it lists the 8 cases. Each case's own `case.json` carries its scores, copied by a script from `results/` and checked equal.
- Only the T1c scan downloads at first; the other three only when asked ("lazy loading"), so a visitor does not wait for files they never look at.
- The panel rounds only for display (Dice 3 decimals, HD95 1 decimal), as `docs/METRIC_RULES.md` says.

**Files to read**
- `site/src/scores.js`, `site/src/main.js` (the parts marked Session 19), `scripts/19_make_cases_json.py`

**Questions to answer later (no notes)**
1. Where does a number in the scores panel come from, step by step, from the Kaggle run to the screen?
2. Why does choosing a case reload the whole page instead of swapping the files?
3. What does HD95 = 26.9 mm mean for case 00021, in plain words?

## Session 20: pages and the disclaimer (Dec 19, 2026)

**Main ideas**
- Three pages share one banner and one navigation bar. The banner is "sticky": it stays at the top of the window while the page scrolls.
- The Results & Methods table is not typed in: the page reads `results/summary.json` and builds the table, rounding only for display. If the results file changed, the page would change with it.
- The development server is only allowed to read `site/` and `results/`, so a typo in an address cannot expose other project files.

**Files to read**
- `site/results.html`, `site/src/summary.js`, `site/about.html`, `site/vite.config.js` (the Session 20 parts)

**Questions to answer later (no notes)**
1. Why is the summary table built from `results/summary.json` instead of typed into the page?
2. The table shows mean ± SD and median (IQR). Why are both shown for HD95?
3. What does the About page say was AI-assisted, and is every word of it true?

## Session 26: Results & Methods text, part 1 (Dec 19, 2026)

The page text is a draft by the AI assistant. Rewriting it in your own words is part of the parked learning.

**Main ideas**
- The Methods section tells a reader exactly what was done, so someone else could repeat it: which data, which model, and how the test cases were kept apart from the model's training data.
- Citations are how a public dataset is "paid for": the licence (CC BY 4.0) requires credit, a link to the licence, and a note of what was changed.
- A number typed into a sentence can go stale or be mistyped. Each one now carries a tag naming the record it comes from, and `scripts/check_site_numbers.py` recomputes it and refuses the page if it differs.

**Files to read**
- `site/results.html` (the dataset, model and "Keeping the test fair" sections), `scripts/check_site_numbers.py`, `docs/DATA_ACCESS.md` 3

**Questions to answer later (no notes)**
1. Why were 365 of the 1,251 cases left out before the split, and what two independent records were used to decide which?
2. Why does the page cite a Kaggle dataset when the viewer shows TCIA's own files?
3. What would `check_site_numbers.py` do if someone typed "400" into the page instead of the tagged 399?

## Session 27: Results, failures and limitations (Dec 19, 2026)

The page text is a draft by the AI assistant, for you to rewrite.

**Main ideas**
- A histogram shows every case, not just the average. Here it shows why the mean is below the median: most cases score high, and a thin tail of failures drags the mean down.
- A failure case is described by what was measured (sizes, overlap, distance), and the cause is called "not known" until someone tests a cause. Guessing a medical reason would be a claim the project cannot support.
- A limitation is not an apology: it tells the reader how far the result can be trusted, for example that the hospital supplying 172 test cases also supplied part of the model's development data.

**Files to read**
- `site/results.html` (Results, Two failure cases, Limitations), `scripts/27_make_charts.py`, `docs/METHODS_NOTES.md` 10 and "Limitations"

**Questions to answer later (no notes)**
1. Why does the HD95 chart stop at 40 mm, and how does it stay honest about the cases beyond that?
2. Case 00753: the model's whole tumor is about 8 times the reference's. Why is that a failure even though the model covers some of the real tumor?
3. Pick one limitation and explain to a PI how it changes what the headline numbers mean.

## Session 28: About page and README (Dec 19, 2026)

The new README and the "Data and credit" text are drafts by the AI assistant, for you to rewrite.

**Main ideas**
- The README is the front door of the repository: a stranger should learn what the project is, what it is not, how to run it and how far to trust it, without reading anything else.
- The README's results table is written by a script from `results/summary.json`, and the number checker fails if anyone edits it by hand. This is the same rule as the site: no hand-typed results.
- Licences are separate for each part: the code (MIT), the scans (CC BY 4.0), the model (Apache 2.0) and the viewer library (BSD-2-Clause). One licence never covers another's work.

**Files to read**
- `README.md`, `scripts/make_readme_results.py`, `site/about.html`

**Questions to answer later (no notes)**
1. Why does the README say the site is not online yet instead of giving a link?
2. What would happen if someone changed a number in the README's results table by hand, and why is that a good thing?
3. Which parts of the project did AI coding assistants do, and which did you do? Say it without notes.

## Website speed review (Dec 22, 2026)

A one-off task outside the numbered sessions. The pictures are identical to before, pixel for pixel; only the work behind them changed.

**Main ideas**
- **Do only the work that changed.** Moving the opacity slider used to recolour all 8.9 million voxels and send the scan and the outline to the graphics card twice. Now it sends only the outline, once, with the new opacity.
- **Lookup table.** A label can only be 0, 1, 2 or 4, so the colour rules have very few possible answers. The site asks `singleCode` or `compareCode` once for each possibility, writes the answers in a small table, and looks them up for every voxel. It is like a times table: work it out once, then read it off. The rules still live in one place, `regions.js`.
- **One redraw per screen frame.** A fast drag sends many changes, but the screen can only show one picture per frame. The first change books a redraw and the rest join it. The redraw reads the controls when it runs, so the last setting always wins.
- **Download together, not in a queue.** The scan, both outlines and the case details now download at the same time. `Promise.all` waits for all of them and stops with an error if any one fails. The grid and label checks still run before anything is drawn.
- **Freeing graphics memory.** NiiVue 0.69.0 makes a new copy of the outline on the graphics card at each redraw and does not delete the old one, so the site now deletes it. This uses parts of NiiVue that could change, so check `drawOutlineLayer`, `freeOldOutline` and `showLayers` again if NiiVue is ever upgraded.
- **A labelling bug.** If you picked T2 while the page was still loading, the page said T2 but showed T1c. The ticked name and the scan on screen are now kept in step.

**Files to read**
- `site/src/main.js`, from `showLayers` to `recolour`, then `showScan` and `start`
- `site/src/regions.js`, the lookup tables at the end, and their test in `site/test/regions.test.mjs`

**Questions to answer later (no notes)**
1. Why does a table with 25 places give exactly the same colours as asking the rule 8.9 million times, and what would break if a label could be any number? (Which check stops that?)
2. If you drag the slider quickly from 0.2 to 0.9, why is it safe to skip most of the positions in between, and how do we know the picture ends at 0.9?
3. How did we check that making the site faster did not change what it shows, and why is "it looks the same to me" not enough?
