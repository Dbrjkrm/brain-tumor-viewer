// =============================================================================
// site/src/scores.js: turns one case's scores (from its case.json, which
// scripts/prepare_web_case.py copies from results/locked_test/metrics_per_case.csv)
// into the rows of the scores panel: the region's name, Dice, HD95, and one
// plain-language sentence.
//
// Rules followed (docs/METRIC_RULES.md):
//   - Rounding only for display: Dice to 3 decimal places, HD95 to 1 decimal
//     place in mm. Nothing here changes a stored number.
//   - A region that is empty in one outline (a "miss" or a "false alarm") gets
//     Dice 0 and the penalty HD95 of 373.13 mm; both empty gets Dice 1, 0 mm.
//     The sentence says which happened, so a penalty is never mistaken for a
//     measured distance.
// Kept separate from main.js so it can be tested without a browser
// (site/test/scores.test.mjs).
// =============================================================================

import { REGION_NAMES } from "./regions.js";

// Display rounding (METRIC_RULES 5).
export function formatDice(value) {
  return value.toFixed(3);
}
export function formatHd95(value) {
  return `${value.toFixed(1)} mm`;
}

// Whole numbers with thousands separators, e.g. 46,160.
function count(value) {
  return value.toLocaleString("en-US");
}

// One plain-language sentence for one region of one case.
export function plainSentence(region, score) {
  const name = { WT: "whole tumor", TC: "tumor core", ET: "enhancing tumor" }[region];
  const sizes =
    `The reference marks ${count(score.reference_voxels)} voxels and the AI ` +
    `${count(score.ai_voxels)} (each voxel is 1 mm × 1 mm × 1 mm).`;
  if (score.case_type === "both_present") {
    return (
      `Dice ${formatDice(score.dice)}: how much the two outlines overlap, from 0 (not at all) to 1 (exactly). ` +
      `HD95 ${formatHd95(score.hd95_mm)}: how far apart the edges are; 95% of each outline's edge lies ` +
      `within this distance of the other outline's edge. ${sizes}`
    );
  }
  if (score.case_type === "miss") {
    return `The reference has ${name} here, but the AI marked none: scored as Dice 0 and the penalty HD95 (the scan's diagonal), not a measured distance. ${sizes}`;
  }
  if (score.case_type === "false_alarm") {
    return `The reference has no ${name} here, but the AI marked some: scored as Dice 0 and the penalty HD95 (the scan's diagonal), not a measured distance. ${sizes}`;
  }
  if (score.case_type === "both_empty") {
    return `Neither outline marks any ${name}: scored as Dice 1 and HD95 0 mm (correctly absent).`;
  }
  throw new Error(`Unknown case type ${score.case_type} for ${region}`);
}

// The rows of the panel, in the order WT, TC, ET.
export function scoreRows(scores) {
  return ["WT", "TC", "ET"].map((region) => ({
    region: REGION_NAMES[region],
    dice: formatDice(scores[region].dice),
    hd95: formatHd95(scores[region].hd95_mm),
    sentence: plainSentence(region, scores[region]),
  }));
}
