// =============================================================================
// site/src/summary.js: turns results/summary.json (written by
// scripts/13_summarize.py from the locked-test scores) into the rows of the
// summary table on the Results & Methods page.
//
// Rules followed (docs/METRIC_RULES.md 5):
//   - For each region: n, mean ± standard deviation, median with the
//     interquartile range (25th to 75th percentile), for Dice and for HD95.
//   - The case-type counts (misses, false alarms, correctly absent) shown
//     next to the numbers.
//   - Rounding only for display: Dice 3 decimals, HD95 1 decimal in mm.
// Kept separate from the page code so it can be tested without a browser
// (site/test/summary.test.mjs).
// =============================================================================

import { REGION_NAMES } from "./regions.js";
import { formatDice } from "./scores.js";

// Display one statistic with the rounding for its metric. HD95 here leaves
// out the " mm" (the column heading says mm).
function formatValue(metric, value) {
  return metric === "dice" ? formatDice(value) : value.toFixed(1);
}

// "0.908 ± 0.110" and "0.941 (0.909 to 0.963)".
export function meanAndSd(metric, stats) {
  return `${formatValue(metric, stats.mean)} ± ${formatValue(metric, stats.sd)}`;
}
export function medianAndIqr(metric, stats) {
  return `${formatValue(metric, stats.median)} (${formatValue(metric, stats.q25)} to ${formatValue(metric, stats.q75)})`;
}

// One row per region, all cases counted (METRIC_RULES 4: every case counts in
// every region; a miss or false alarm is scored Dice 0 and HD95 373.13 mm).
export function summaryRows(summary) {
  return ["WT", "TC", "ET"].map((region) => {
    const all = summary.regions[region].all_cases;
    const counts = summary.regions[region].case_type_counts;
    if (all.dice.n !== all.hd95_mm.n) throw new Error(`${region}: Dice and HD95 counts differ.`);
    return {
      region: REGION_NAMES[region],
      n: String(all.dice.n),
      diceMeanSd: meanAndSd("dice", all.dice),
      diceMedianIqr: medianAndIqr("dice", all.dice),
      hd95MeanSd: meanAndSd("hd95", all.hd95_mm),
      hd95MedianIqr: medianAndIqr("hd95", all.hd95_mm),
      misses: String(counts.miss),
      falseAlarms: String(counts.false_alarm),
      bothEmpty: String(counts.both_empty),
    };
  });
}
