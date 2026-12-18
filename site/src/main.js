// =============================================================================
// site/src/main.js: the JavaScript that runs in the browser. It creates the
// NiiVue viewer, attaches it to the canvas in index.html, and loads one scan.
//
// Session 16 (first pixels): one T1c scan of a SEEN case (BraTS2021_00106),
// shown as axial, coronal and sagittal slices plus a 3D view in a 2 x 2 grid.
// Overlays, toggles and the left-right proof come in Sessions 17 and 18.
// NiiVue version: 0.69.0 (functions checked against its own type definitions).
// =============================================================================

import { Niivue, SLICE_TYPE, MULTIPLANAR_TYPE, SHOW_RENDER } from "@niivue/niivue";

// Where the scan comes from. "/local-data/" only exists on the development
// server (see vite.config.js); it reads from C:\BrainTumorData\web_dev.
const SCAN_URL = "/local-data/BraTS2021_00106/t1c.nii.gz";

const statusLine = document.getElementById("status");

// Create the viewer. Options: black background, and a 3D view in the
// four-panel layout ("multiplanar" = several planes at once).
const viewer = new Niivue({
  backColor: [0, 0, 0, 1],
  multiplanarShowRender: SHOW_RENDER.ALWAYS,
  multiplanarLayout: MULTIPLANAR_TYPE.GRID,
  show3Dcrosshair: true,
});

// Every time the crosshair moves (click, scroll, arrow keys), NiiVue calls this
// function with the new position. data.mm is the position in the patient in
// millimetres, from the file header (x grows toward the patient's right, y toward
// the front, z toward the top; see docs/ORIENTATION.md). These match the file
// header exactly (checked Dec 18, 2026: file column 90 gives x = -90 mm).
// Not shown: data.vox, because NiiVue first turns every scan to a standard
// orientation, so its voxel numbers can differ from the file's (its column 149
// was the file's column 239 - 149 = 90 for this case).
const locationLine = document.getElementById("location");
viewer.onLocationChange = (data) => {
  const mm = Array.from(data.mm.slice(0, 3), (v) => v.toFixed(1)).join(", ");
  locationLine.textContent = `Crosshair at x, y, z = ${mm} mm`;
};

// "await" means: wait for this step to finish before going on. Loading a scan
// over the network takes a moment, so the page waits for it.
async function start() {
  await viewer.attachTo("viewer-canvas");
  await viewer.loadVolumes([{ url: SCAN_URL, colormap: "gray" }]);
  viewer.setSliceType(SLICE_TYPE.MULTIPLANAR);
  statusLine.textContent =
    "Seen case BraTS2021_00106, T1c scan (development only; this case is not shown publicly).";
}

// If anything fails (file missing, no WebGL), say so on the page instead of
// failing silently.
start().catch((error) => {
  statusLine.textContent = "Could not load the scan: " + error.message;
  console.error(error);
});
