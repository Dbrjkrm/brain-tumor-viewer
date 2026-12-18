# Orientation: which side is left, and how we know

**What this file is for.** The reference for left and right in this project. The website must show every case the same way 3D Slicer shows it (radiological convention: the patient's left on the screen's right). Any change that touches orientation is re-checked against this file (`docs/PROJECT_RULES.md`).

**How it fits the project.** Session 9 records the reference (this page). Session 18 proves the website matches it on two cases with tumors on opposite sides. The main review (Session 33) re-checks three cases.

**Why pictures are not in this file.** Screenshots show a patient's brain, and scan pictures are never committed to this repo (catch-up rule 4). They are saved in `C:\BrainTumorData\figures` and described here in words.

---

## 1. Words used here

- **Radiological convention:** the axial (horizontal) slice is shown as if looking up from the patient's feet, so the patient's **right** is on the screen's **left**. This is how radiologists read scans. The opposite, "neurological convention", shows the patient's right on the screen's right.
- **RAS:** the patient coordinate system that 3D Slicer and nibabel use, in millimetres: +x towards the patient's **R**ight, +y towards the front (**A**nterior), +z towards the top (**S**uperior).
- **Affine:** the small table inside every NIfTI file that converts a voxel's grid position into RAS millimetres. It is the file's own statement of where each voxel sits in the patient, so it does not depend on any viewer.
- **Orientation codes:** nibabel's short summary of the affine. For every BraTS 2021 file seen so far they are `L, P, S`: going up along grid axis 0 moves towards the patient's left, axis 1 towards the back, axis 2 towards the top.

## 2. Case 1: BraTS2021_00106 (Session 9, Dec 18, 2026)

A seen case (in `data_lists/seen_sanity.csv`), chosen because it was the Session 7 test case (first in that list). Not a locked-test case.

### 2.1 From the file header (no viewer involved)

`scripts/09_tumor_side.py`, nibabel 5.5.0:

- Orientation codes `L, P, S`. Affine: x = −i, y = 239 − j, z = k (1 mm voxels).
- Centre of the brain (non-zero T1c voxels): R/A/S = (−118.5, 100.9, 72.4) mm. Centre of the whole tumor (reference labels 1, 2, 4): (−92.9, 123.3, 97.2) mm.
- The tumor's centre is 25.7 mm towards +x, the patient's **right**, from the brain's centre, and 97.6% of its voxels lie on the right of that line.
- **Result: the tumor is on the patient's RIGHT side.**

### 2.2 In 3D Slicer 5.12.4

Loaded with `slicer_scripts/load_case.py` (T1c scan; reference outline filled; model prediction as outlines; Slicer's "human figure" orientation marker switched on in each slice view). Slicer's log (`C:\BrainTumorData\figures\session09_BraTS2021_00106_slicer_log.txt`):

- Slicer finds the tumor centre at R/A/S (−92.9, 123.3, 97.2) mm, the same as nibabel to 0.1 mm. Two independent programs read the same position from the file.
- Axial (red) view: moving right on the screen moves towards RAS (−1, 0, 0), the patient's **left**. Moving up on the screen moves towards the front. **So Slicer shows the axial view in radiological convention by default.**
- Screenshot `C:\BrainTumorData\figures\session09_BraTS2021_00106_slicer_Red.png` (axial view through the tumor centre): the tumor is on the **left half of the screen**, which in radiological convention is the patient's right. That agrees with the header (2.1).
- The model's outline (drawn as lines) sits on the reference outline (filled) in all three planes.

### 2.3 Confirmation by eye (Debraj, Dec 18, 2026)

Done by Debraj in 3D Slicer 5.12.4, in his own words summarised here:

- **BraTS2021_00106.** The tumor is on the **left of the screen** in the red (axial) view. The small human figure in the red view is seen from its feet, so the slice is viewed from below; that is radiological convention (the patient's right on the screen's left). Hovering over the tumor, the Data Probe read **L 103.3, A 144.7, S 80.0**; the brain's middle is at about L 118, so a smaller "L" number is further toward the patient's right: the tumor is on the **patient's right**. The healthy side read around **L 134** (some spots higher, some lower), on the patient's left.
- **BraTS2021_00107.** The tumor is on the **right of the screen** and read **L 165.0**, further to the patient's left than the middle (about L 118.6): the tumor is on the **patient's left**.

Slicer writes positions as letters plus distances: "L 103.3" is x = −103.3 mm in RAS. These readings agree with the header results in 2.1 and 4.2 (brain centres at x = −118.5 and −118.6 mm). The exact numbers differ from the earlier estimate ("about L 93 and L 145") only because different points were hovered; the side does not.

## 3. What the website must do (Session 18)

- Show axial slices in radiological convention, with "L" and "R" labels on screen.
- For BraTS2021_00106 (or the cases chosen in Session 18), show the tumor on the same side of the screen as Slicer does, and confirm the side in code from the header, as in 2.1.
- Repeat on a second case whose tumor is on the patient's left.

## 4. The website (Session 18, Dec 18, 2026)

**Setting.** NiiVue 0.69.0, `isRadiologicalConvention: true`, orientation letters on (`site/src/main.js`). NiiVue's own default is the opposite (neurological), so this setting must never be removed. Letters on all four edges of each 2D view (`showAllOrientationMarkers: true`, added Dec 18, 2026, at Debraj's request; before that NiiVue showed only the left and top letters). With radiological convention the axial and coronal views show **R** on the screen's left and **L** on the screen's right; a 12-pixel gap between views (`multiplanarPadPixels`) keeps one view's letters from running into the next. Checked on case 00107: the tumor (patient's left by the header) sits on the side labelled L in the axial and coronal views.

**Pictures are kept out of the repo.** Screenshots of the viewer show a brain, so they are saved in `C:\BrainTumorData\figures\` and described here in words.

### 4.1 Case 1: BraTS2021_00106 (tumor on the patient's right)

- **Same point as Slicer.** The viewer's crosshair was placed at Slicer's tumor centre, (−92.9, 123.3, 97.2) mm; reading it back gave the same numbers.
- **Picture against picture.** Viewer (`session18_BraTS2021_00106_viewer_at_tumor_centre.jpg`) and Slicer (`session09_BraTS2021_00106_slicer_Red.png`), axial view, same slice: in both the tumor fills the **screen-left** half, the front of the head is at the top, and the shape matches (a large swelling reaching backward, the tumor core near the front, beside the midline). The viewer shows "R" on the screen's left.
- **Measured, not just seen.** Clicking the screen-left half of the axial view read x = −67.8 mm; the screen-right half read x = −165.8 mm (same row). Larger x is further toward the patient's right, and this brain's centre is at x = −118.5 mm, so the screen's left is the patient's right: radiological convention. The coronal view gave the same two x values.

### 4.2 Case 2: BraTS2021_00107 (tumor on the patient's left)

Chosen by a rule fixed before looking at any picture: the lowest-numbered seen case with at least 90% of its reference whole tumor on the patient's left of the grid's middle (00107: 100%). Its five files were fetched from the Kaggle copy and match their recorded fingerprints; its reference outline is identical, voxel for voxel, to the copy saved by the Session 10 run.

- **Header (`scripts/09_tumor_side.py BraTS2021_00107`):** codes L, P, S; brain centre (−118.6, 104.6, 72.7) mm; tumor centre (−155.7, 126.5, 88.1) mm; 0.0% of tumor voxels on the patient's right; **tumor on the patient's LEFT**, 37.1 mm from the midline.
- **3D Slicer 5.12.4 (`slicer_scripts/load_case.py BraTS2021_00107`):** tumor centre read as (−155.7, 126.5, 88.1) mm, the same as our code; axial screen-right = RAS (−1, 0, 0), so radiological; the axial picture (`session09_BraTS2021_00107_slicer_Red.png`) shows the tumor on the **screen's right**.
- **Website:** crosshair placed at (−155.7, 126.5, 88.1) mm and read back unchanged; the axial and coronal views (`session18_BraTS2021_00107_viewer_at_tumor_centre.jpg`) show the tumor on the **screen's right**, with "R" on the screen's left, as in Slicer. Measured: screen-left half x = −85.2 mm, screen-right half (on the tumor) x = −162.2 mm, against a brain centre of −118.6 mm.

### 4.3 Result

On two cases with tumors on opposite sides, the website, 3D Slicer and the file header agree: the website shows the patient's right on the screen's left (radiological convention). **Debraj's check of the viewer by hand (Dec 18, 2026):** zooming, scrolling through slices, moving the crosshair and rotating the 3D view all work. His Slicer check by eye is recorded in 2.3. **Still to do:** the same check on the published demo cases once they exist (Session 20).
