// =============================================================================
// site/src/main.js: the JavaScript that runs in the browser. It creates the
// NiiVue viewer, loads one case (a T1c scan and two outlines), and colours the
// outlines according to the controls on the page.
//
// Session 16: one T1c scan in four linked views (axial, coronal, sagittal, 3D).
// Session 17: the AI outline and the expert-approved reference outline, region
//   switches (WT, TC, ET), a "both, compared" view, and an opacity slider.
// Session 18: radiological convention (patient's left on screen right).
// Dec 18, 2026 (audit finding F04): "both, compared" compares exactly one
//   region, chosen by the visitor; the colour rules live in regions.js.
// Cases: development cases on this laptop only (00106 by default; never published).
// NiiVue version: 0.69.0 (functions checked against its own type definitions).
// =============================================================================

import { Niivue, NVImage, SLICE_TYPE, MULTIPLANAR_TYPE, SHOW_RENDER } from "@niivue/niivue";
import { REGION_NAMES, singleCode, compareCode } from "./regions.js";

// ---- Where the files come from ------------------------------------------------
// "/local-data/" only exists on the development server (see vite.config.js);
// it reads from C:\BrainTumorData\web_dev.
// During development the case can be chosen in the address, for example
// http://localhost:5173/?case=BraTS2021_00107 (the case picker is Session 19).
const CASE_ID = new URLSearchParams(window.location.search).get("case") || "BraTS2021_00106";
const CASE_FOLDER = `/local-data/${CASE_ID}`;

// ---- Label values allowed in an outline (the regions are in regions.js) -------
const ALLOWED_LABELS = new Set([0, 1, 2, 4]);

// ---- Colours ---------------------------------------------------------------------
// Three colours checked for colour-blind viewers against a dark background (the
// palette checker's "all pairs" test passed, Dec 18, 2026). The same three are
// used in every view; the legend on the page says what each means right now.
const COLOURS = {
  1: { rgb: [0x33, 0x8c, 0xed], css: "#338ced", name: "blue" },
  2: { rgb: [0xe7, 0x66, 0x24], css: "#e76624", name: "orange" },
  3: { rgb: [0x00, 0xa8, 0x88], css: "#00a888", name: "aqua" },
};
// What colour codes 1, 2, 3 mean in each view.
const MEANINGS = {
  single: { 1: REGION_NAMES.WT, 2: REGION_NAMES.TC, 3: REGION_NAMES.ET },
  both: {
    1: "Only in the expert-approved reference (the model missed it)",
    2: "Only in the AI outline (the model added it)",
    3: "In both (they agree)",
  },
};

const statusLine = document.getElementById("status");
const locationLine = document.getElementById("location");
const controls = document.getElementById("controls");
const legendList = document.getElementById("legend");
const singleRegionsBox = document.getElementById("regions-single");
const compareRegionBox = document.getElementById("regions-compare");

// ---- The viewer ------------------------------------------------------------------
// isRadiologicalConvention: show the patient's left on the screen's RIGHT in
// the axial and coronal views, as radiologists and 3D Slicer do (Session 18;
// proof in docs/ORIENTATION.md). NiiVue's own default is the opposite
// ("neurological": patient's left on screen left).
const viewer = new Niivue({
  backColor: [0, 0, 0, 1],
  isRadiologicalConvention: true,
  isOrientationTextVisible: true,
  // Letters on all four edges of each 2D view (added Dec 18, 2026, at Debraj's
  // request): with radiological convention NiiVue puts "R" on the left edge and
  // "L" on the right edge of the axial and coronal views.
  showAllOrientationMarkers: true,
  // A gap between the views, so one view's right-edge letter cannot run into
  // the next view's left-edge letter (they read as "LP" without it).
  multiplanarPadPixels: 12,
  multiplanarShowRender: SHOW_RENDER.ALWAYS,
  multiplanarLayout: MULTIPLANAR_TYPE.GRID,
  show3Dcrosshair: true,
});

// Every time the crosshair moves, show where it is in the patient, in mm, from
// the file header (x grows toward the patient's right, y toward the front, z
// toward the top; see docs/ORIENTATION.md). These match the file header exactly
// (checked Dec 18, 2026: file column 90 gives x = -90 mm). NiiVue's own voxel
// numbers are not shown: NiiVue turns every scan to a standard orientation
// first, so they can differ from the file's.
viewer.onLocationChange = (data) => {
  const mm = Array.from(data.mm.slice(0, 3), (v) => v.toFixed(1)).join(", ");
  locationLine.textContent = `Crosshair at x, y, z = ${mm} mm`;
};

// These are filled in by start(): the two outlines as label maps (kept in
// memory, never drawn directly) and the one layer that is drawn.
let aiLabels = null;
let referenceLabels = null;
let displayLayer = null;

// ---- Checks on the files -----------------------------------------------------------
// Two label maps can only be compared voxel by voxel if they sit on exactly the
// same grid: same size and same position information (the affine).
function sameGrid(a, b) {
  for (let axis = 1; axis <= 3; axis++) {
    if (a.hdr.dims[axis] !== b.hdr.dims[axis]) return false;
  }
  for (let row = 0; row < 4; row++) {
    for (let col = 0; col < 4; col++) {
      if (Math.abs(a.hdr.affine[row][col] - b.hdr.affine[row][col]) > 1e-4) return false;
    }
  }
  return true;
}

// Stop with a message if a label map holds any value other than 0, 1, 2, 4.
function checkLabels(volume, name) {
  for (const value of volume.img) {
    if (!ALLOWED_LABELS.has(value)) {
      throw new Error(`${name} contains the label value ${value}; only 0, 1, 2, 4 are allowed.`);
    }
  }
}

// ---- Turning the controls into colours ----------------------------------------------
// Read the controls: which outline, which regions (one outline), which single
// region (both, compared), what opacity.
function readControls() {
  const form = new FormData(controls);
  return {
    source: form.get("source"),
    regions: form.getAll("region"),
    compareRegion: form.get("compareRegion"),
    opacity: Number(form.get("opacity")),
  };
}

// Recalculate the drawn layer voxel by voxel (8.9 million voxels; takes a
// fraction of a second), then ask NiiVue to redraw.
function redraw() {
  const { source, regions, compareRegion, opacity } = readControls();
  // Show only the region controls that apply to this view.
  singleRegionsBox.hidden = source === "both";
  compareRegionBox.hidden = source !== "both";
  const out = displayLayer.img;
  const ai = aiLabels.img;
  const reference = referenceLabels.img;
  for (let i = 0; i < out.length; i++) {
    if (source === "both") out[i] = compareCode(ai[i], reference[i], compareRegion);
    else if (source === "ai") out[i] = singleCode(ai[i], regions);
    else out[i] = singleCode(reference[i], regions);
  }
  viewer.setOpacity(viewer.volumes.indexOf(displayLayer), opacity);
  viewer.updateGLVolume();
  writeLegend(source, regions, compareRegion);
}

// The legend: a colour swatch plus words for each colour in use right now.
// In "both, compared" the first line names the one region being compared.
function writeLegend(source, regions, compareRegion) {
  legendList.innerHTML = "";
  if (source !== "both" && regions.length === 0) {
    const item = document.createElement("li");
    item.textContent = "No overlay selected";
    legendList.append(item);
    return;
  }
  if (source === "both") {
    const item = document.createElement("li");
    item.className = "legend-title";
    item.textContent = `Comparing: ${REGION_NAMES[compareRegion]}`;
    legendList.append(item);
  }
  for (const code of [1, 2, 3]) {
    if (source !== "both" && !regions.includes(["WT", "TC", "ET"][code - 1])) continue;
    const item = document.createElement("li");
    item.innerHTML = `<span class="swatch" style="background:${COLOURS[code].css}"></span>`;
    const meaning = source === "both" ? MEANINGS.both[code] : MEANINGS.single[code];
    item.append(`${meaning} (${COLOURS[code].name})`);
    legendList.append(item);
  }
}

// ---- Start-up --------------------------------------------------------------------
async function start() {
  if (!/^BraTS2021_\d{5}$/.test(CASE_ID)) throw new Error("unknown case name " + CASE_ID);
  await viewer.attachTo("viewer-canvas");
  await viewer.loadVolumes([{ url: `${CASE_FOLDER}/t1c.nii.gz`, colormap: "gray" }]);

  // Load both outlines into memory without drawing them.
  aiLabels = await NVImage.loadFromUrl({ url: `${CASE_FOLDER}/ai_labels.nii.gz` });
  referenceLabels = await NVImage.loadFromUrl({ url: `${CASE_FOLDER}/reference_labels.nii.gz` });
  if (!sameGrid(aiLabels, referenceLabels) || !sameGrid(aiLabels, viewer.volumes[0])) {
    throw new Error("The scan and the two outlines are not on the same grid.");
  }
  checkLabels(aiLabels, "The AI outline");
  checkLabels(referenceLabels, "The reference outline");

  // The drawn layer: a blank copy of the AI label map (same grid), coloured by
  // a fixed table: code 0 see-through, codes 1-3 the three colours.
  displayLayer = aiLabels.clone();
  displayLayer.zeroImage();
  displayLayer.setColormapLabel({
    R: [0, COLOURS[1].rgb[0], COLOURS[2].rgb[0], COLOURS[3].rgb[0]],
    G: [0, COLOURS[1].rgb[1], COLOURS[2].rgb[1], COLOURS[3].rgb[1]],
    B: [0, COLOURS[1].rgb[2], COLOURS[2].rgb[2], COLOURS[3].rgb[2]],
    A: [0, 255, 255, 255],
    I: [0, 1, 2, 3],
  });
  viewer.addVolume(displayLayer);
  viewer.setSliceType(SLICE_TYPE.MULTIPLANAR);

  controls.addEventListener("input", redraw);
  redraw();

  // Development only (removed from built sites): let testing tools count the
  // coloured voxels, to check them against the Python scoring code.
  if (import.meta.env.DEV) {
    window.btvForTesting = { viewer, displayLayer, aiLabels, referenceLabels };
  }
  statusLine.textContent =
    `Case ${CASE_ID} (development only, on this laptop; this case is not shown publicly).`;
}

// If anything fails (file missing, grids differ, bad labels, no WebGL), say so
// on the page instead of failing silently.
start().catch((error) => {
  statusLine.textContent = "Could not load the case: " + error.message;
  console.error(error);
});
