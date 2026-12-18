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

### 2.3 Confirmation by eye (Debraj)

**Pending.** In Slicer, Debraj checks: (1) in the axial view the tumor appears on the left of the screen; (2) the small human figure in the corner of the axial view faces the viewer with its right side on the screen's left; (3) hovering the mouse over the tumor, then over the same spot on the healthy side, the Data Probe at the bottom left reads about "L 93" on the tumor and about "L 145" on the healthy side. Both say "L" only because this file's zero point is at a corner of the grid, outside the head. What matters is the comparison: a smaller "L" number is further towards the patient's right, so the tumor is on the right. His answer is recorded here with the date.

## 3. What the website must do (Session 18)

- Show axial slices in radiological convention, with "L" and "R" labels on screen.
- For BraTS2021_00106 (or the cases chosen in Session 18), show the tumor on the same side of the screen as Slicer does, and confirm the side in code from the header, as in 2.1.
- Repeat on a second case whose tumor is on the patient's left.
