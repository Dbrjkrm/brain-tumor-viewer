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
// Session 19: a case picker for the 8 demo cases (listed in cases.json), a
//   "Loading…" message, a scan-type switch (T1c, T1, T2, FLAIR; the other three
//   are downloaded only when asked for), and the case's scores panel.
// Cases: the 8 demo cases' web copies, on this laptop only (not published).
// NiiVue version: 0.69.0 (functions checked against its own type definitions).
// =============================================================================

import { Niivue, NVImage, SLICE_TYPE, MULTIPLANAR_TYPE, SHOW_RENDER } from "@niivue/niivue";
import { REGION_NAMES, singleTable, compareTable, findBadLabel } from "./regions.js";
import { scoreRows } from "./scores.js";

// ---- Where the files come from ------------------------------------------------
// "/local-data/" only exists on the development server (see vite.config.js);
// it reads from C:\BrainTumorData\web_dev. cases.json there lists the 8 demo
// cases (written by scripts/19_make_cases_json.py). The case shown is the one
// named in the address (for example ?case=BraTS2021_00077), or else the first
// in the list; only listed cases can be opened.
const DATA_FOLDER = "/local-data";
const REQUESTED_CASE = new URLSearchParams(window.location.search).get("case");
let CASE_ID = null;
let CASE_FOLDER = null;

// The four scan types and their names on the page.
const SCAN_NAMES = { t1c: "T1c", t1: "T1", t2: "T2", flair: "FLAIR" };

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
const casePicker = document.getElementById("case-picker");
const caseGroupLine = document.getElementById("case-group");
const caseDescriptionLine = document.getElementById("case-description");
const scanPicker = document.getElementById("scan-picker");
const loadingMessage = document.getElementById("loading");
const scoresPanel = document.getElementById("scores");
const scoresRows = document.getElementById("scores-rows");
const caseSourceLine = document.getElementById("case-source");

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
// Scans already downloaded, by type, so switching back costs nothing; and the
// type on screen now.
const loadedScans = {};
let scanOnScreen = "t1c";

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
  const position = findBadLabel(volume.img);
  if (position !== -1) {
    throw new Error(`${name} contains the label value ${volume.img[position]}; only 0, 1, 2, 4 are allowed.`);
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

// Send the outline layer, and only that layer, to the graphics card and draw
// the views again. NiiVue's setOpacity and updateGLVolume would each send the
// scan as well, which has not changed (Dec 22, 2026).
function drawOutlineLayer() {
  freeOldOutline();
  viewer.refreshLayers(displayLayer, 1); // layer 0 is the scan, 1 the outline
  viewer.drawScene();
}

// Put a scan at the bottom (layer 0) with the outline layer on top. Both are set
// first and then sent to the graphics card once; adding, moving and removing
// layers one by one makes NiiVue send everything again at each step.
function showLayers(scan) {
  freeOldOutline();
  viewer.volumes = [scan, displayLayer];
  viewer.setVolume(scan, 0);
}

// NiiVue 0.69.0 makes a new copy of the outline on the graphics card every time
// and never deletes the old one, so delete it here first, or memory fills up.
function freeOldOutline() {
  viewer.gl.deleteTexture(viewer.overlayTexture);
  viewer.overlayTexture = null;
}

// The outline, regions and compared region that displayLayer is coloured for now.
let colouredFor = null;

// Bring the picture up to date with the controls. The voxels are only
// recoloured (8.9 million of them) if the outline or a region changed; a change
// of opacity alone just draws the same colours more or less see-through.
function redraw() {
  const { source, regions, compareRegion, opacity } = readControls();
  const wanted = JSON.stringify([source, regions, compareRegion]);
  if (wanted !== colouredFor) {
    recolour(source, regions, compareRegion);
    writeLegend(source, regions, compareRegion);
    colouredFor = wanted;
  }
  displayLayer.opacity = opacity;
  drawOutlineLayer();
}

// Dragging the slider sends many changes between two screen frames, but only
// one picture can be shown per frame. So the first change books one redraw for
// the next frame and the rest wait for it. redraw() reads the controls when it
// runs, so the last setting is always the one shown.
let redrawBooked = false;
function bookRedraw() {
  if (redrawBooked) return;
  redrawBooked = true;
  requestAnimationFrame(() => {
    redrawBooked = false;
    redraw();
  });
}

// Work out the colour code of every voxel in the drawn layer. The rules
// (regions.js) are asked once per possible label, into a small table; the loop
// then only looks the answer up.
function recolour(source, regions, compareRegion) {
  // Show only the region controls that apply to this view.
  singleRegionsBox.hidden = source === "both";
  compareRegionBox.hidden = source !== "both";
  const out = displayLayer.img;
  const ai = aiLabels.img;
  const reference = referenceLabels.img;
  if (source === "both") {
    const table = compareTable(compareRegion);
    for (let i = 0; i < out.length; i++) out[i] = table[ai[i] * 5 + reference[i]];
  } else {
    const table = singleTable(regions);
    const labels = source === "ai" ? ai : reference;
    for (let i = 0; i < out.length; i++) out[i] = table[labels[i]];
  }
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

// ---- Loading message -----------------------------------------------------------------
function showLoading(text) {
  loadingMessage.textContent = text;
  loadingMessage.hidden = false;
}
function hideLoading() {
  loadingMessage.hidden = true;
}

// Read a small JSON file (the case list or a case's details).
async function fetchJson(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} could not be loaded (${response.status}).`);
  return response.json();
}

// ---- Case picker -----------------------------------------------------------------------
// Fill the picker from cases.json and decide which case to show. Choosing
// another case reloads the page with that case in the address: the simplest
// way to be sure nothing from the previous case is left on screen.
async function chooseCase() {
  const listing = await fetchJson(`${DATA_FOLDER}/cases.json`);
  const ids = listing.cases.map((entry) => entry.case_id);
  CASE_ID = REQUESTED_CASE || ids[0];
  if (!ids.includes(CASE_ID)) throw new Error(`${CASE_ID} is not one of the demo cases.`);
  CASE_FOLDER = `${DATA_FOLDER}/${CASE_ID}`;
  listing.cases.forEach((entry, index) => {
    const option = document.createElement("option");
    option.value = entry.case_id;
    option.textContent = `${index + 1}. ${entry.case_id} (${entry.group.replace(/^\d+ /, "")})`;
    option.selected = entry.case_id === CASE_ID;
    casePicker.append(option);
  });
  caseGroupLine.textContent = listing.cases[ids.indexOf(CASE_ID)].group_label;
  caseDescriptionLine.textContent = listing.cases[ids.indexOf(CASE_ID)].description;
  casePicker.addEventListener("change", () => {
    window.location.search = `?case=${encodeURIComponent(casePicker.value)}`;
  });
}

// ---- Scan switch -----------------------------------------------------------------------
// Put another scan type behind the outlines. It is downloaded the first time
// it is asked for, checked to be on the same grid as the outlines, and then
// swapped in as the bottom layer (layer 0); the outline layer stays on top.
// Scans already downloaded are kept in loadedScans, so going back to one
// downloads nothing.
async function showScan(type) {
  if (type === scanOnScreen) return;
  scanPicker.disabled = true;
  try {
    if (!loadedScans[type]) {
      showLoading(`Loading the ${SCAN_NAMES[type]} scan…`);
      const scan = await NVImage.loadFromUrl({ url: `${CASE_FOLDER}/${type}.nii.gz`, colormap: "gray" });
      if (!sameGrid(scan, aiLabels)) throw new Error(`The ${SCAN_NAMES[type]} scan is not on the outlines' grid.`);
      loadedScans[type] = scan;
    }
    showLayers(loadedScans[type]);
    scanOnScreen = type;
  } finally {
    hideLoading();
    scanPicker.disabled = false;
    // If the new scan could not be loaded, the old one is still on screen: move
    // the tick back to it, so the page never names a scan it is not showing.
    scanPicker.querySelector(`input[value="${scanOnScreen}"]`).checked = true;
  }
}

// Show whichever scan type is ticked: "t1c", "t1", "t2" or "flair".
function showTickedScan() {
  showScan(scanPicker.querySelector("input:checked").value).catch(reportError);
}

// ---- Scores panel ----------------------------------------------------------------------
// Fill the table from the case's case.json (its numbers are copied from
// results/locked_test/metrics_per_case.csv by scripts/prepare_web_case.py and
// checked by scripts/19_make_cases_json.py), and credit the scan's source.
function showScores(caseInfo) {
  scoresRows.innerHTML = "";
  for (const row of scoreRows(caseInfo.scores)) {
    const line = document.createElement("tr");
    for (const text of [row.region, row.dice, row.hd95, row.sentence]) {
      const cell = document.createElement("td");
      cell.textContent = text;
      line.append(cell);
    }
    scoresRows.append(line);
  }
  caseSourceLine.textContent =
    `Scans and reference outline: ${caseInfo.source_collection} collection, via the ` +
    `RSNA-ASNR-MICCAI BraTS 2021 dataset on The Cancer Imaging Archive. ` +
    `Cite: ${caseInfo.source_collection_citation} Also cite: ${caseInfo.also_cite}.`;
  scoresPanel.hidden = false;
}

// ---- Start-up --------------------------------------------------------------------
async function start() {
  showLoading("Loading the case list…");
  await chooseCase();
  showLoading(`Loading ${CASE_ID}: the T1c scan and both outlines…`);
  // Set up the viewer and download the scan, both outlines and the case's
  // details all at the same time. Promise.all waits for every one of them, and
  // stops with the error message if any one fails. Nothing is drawn yet.
  const [scan, ai, reference, caseInfo] = await Promise.all([
    NVImage.loadFromUrl({ url: `${CASE_FOLDER}/t1c.nii.gz`, colormap: "gray" }),
    NVImage.loadFromUrl({ url: `${CASE_FOLDER}/ai_labels.nii.gz` }),
    NVImage.loadFromUrl({ url: `${CASE_FOLDER}/reference_labels.nii.gz` }),
    fetchJson(`${CASE_FOLDER}/case.json`),
    viewer.attachTo("viewer-canvas"),
  ]);
  loadedScans.t1c = scan;
  aiLabels = ai;
  referenceLabels = reference;
  if (!sameGrid(aiLabels, referenceLabels) || !sameGrid(aiLabels, scan)) {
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
  viewer.setSliceType(SLICE_TYPE.MULTIPLANAR);
  showLayers(scan);

  controls.addEventListener("input", bookRedraw);
  redraw();
  showScores(caseInfo);
  scanPicker.addEventListener("change", showTickedScan);
  hideLoading();

  // Development only (removed from built sites): let testing tools count the
  // coloured voxels, to check them against the Python scoring code.
  if (import.meta.env.DEV) {
    window.btvForTesting = { viewer, displayLayer, aiLabels, referenceLabels, loadedScans };
  }
  statusLine.textContent =
    `Case ${CASE_ID} (on this laptop only; not published yet).`;
  // Another scan type may already be ticked: the visitor clicked it while the
  // files were loading, or the browser remembered it from last time.
  showTickedScan();
}

// If anything fails (file missing, grids differ, bad labels, no WebGL), say so
// on the page instead of failing silently.
function reportError(error) {
  hideLoading();
  statusLine.textContent = "Could not load the case: " + error.message;
  console.error(error);
}
start().catch(reportError);
