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
