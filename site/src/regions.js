// =============================================================================
// site/src/regions.js: the rules that turn label values into display colours.
// Kept apart from main.js (which deals with NiiVue and the page) so they can be
// tested on their own, without a browser: site/test/regions.test.mjs checks
// every combination of label values and regions.
//
// Label values in a BraTS outline: 0 nothing, 1 necrotic core, 2 swelling
// (edema), 4 enhancing tumor. The three regions are nested sets of labels,
// the same rule as evaluation/metrics.py: WT = {1, 2, 4}, TC = {1, 4}, ET = {4}.
// =============================================================================

export const REGION_LABELS = { WT: [1, 2, 4], TC: [1, 4], ET: [4] };
export const REGION_NAMES = {
  WT: "Whole tumor (WT)",
  TC: "Tumor core (TC)",
  ET: "Enhancing tumor (ET)",
};

// Single outline: a voxel takes the colour of the innermost region that is
// switched on and contains it (ET inside TC inside WT). Codes: 1 WT, 2 TC,
// 3 ET, 0 not coloured.
export function singleCode(label, regions) {
  if (regions.includes("ET") && REGION_LABELS.ET.includes(label)) return 3;
  if (regions.includes("TC") && REGION_LABELS.TC.includes(label)) return 2;
  if (regions.includes("WT") && REGION_LABELS.WT.includes(label)) return 1;
  return 0;
}

// Both, compared, for exactly ONE region (changed Dec 18, 2026, audit finding
// F04). Comparing several regions at once showed only their union, which is
// always WT, so a voxel marked "core" by one outline and "enhancing" by the
// other was shown as agreement. Codes: 1 only in the reference, 2 only in the
// AI outline, 3 in both, 0 in neither.
export function compareCode(aiLabel, referenceLabel, region) {
  const labels = REGION_LABELS[region];
  if (!labels) throw new Error(`Choose exactly one region to compare, not "${region}".`);
  const inAI = labels.includes(aiLabel);
  const inReference = labels.includes(referenceLabel);
  if (inAI && inReference) return 3;
  if (inAI) return 2;
  if (inReference) return 1;
  return 0;
}

// ---- Lookup tables (Dec 22, 2026) ----------------------------------------------
// A scan has 8.9 million voxels, but a label can only be 0, 1, 2 or 4, so there
// are only a few different questions to ask. These functions ask singleCode or
// compareCode each question once and write the answers in a small table;
// main.js then only has to look the answer up for each voxel. The rules
// themselves stay in the two functions above.
export const LABEL_VALUES = [0, 1, 2, 4];

// Single outline: the colour code for a label is at table[label].
export function singleTable(regions) {
  const table = new Uint8Array(5);
  for (const label of LABEL_VALUES) table[label] = singleCode(label, regions);
  return table;
}

// Both, compared: the table is a 5 x 5 grid stored as one row of 25, so the
// colour code for a pair of labels is at table[aiLabel * 5 + referenceLabel].
export function compareTable(region) {
  const table = new Uint8Array(25);
  for (const ai of LABEL_VALUES) {
    for (const reference of LABEL_VALUES) {
      table[ai * 5 + reference] = compareCode(ai, reference, region);
    }
  }
  return table;
}

// The position of the first value that is not 0, 1, 2 or 4, or -1 if every
// value is allowed. Four plain comparisons per voxel: cheaper than searching a
// list 8.9 million times.
export function findBadLabel(labels) {
  for (let i = 0; i < labels.length; i++) {
    const label = labels[i];
    if (label !== 0 && label !== 1 && label !== 2 && label !== 4) return i;
  }
  return -1;
}
