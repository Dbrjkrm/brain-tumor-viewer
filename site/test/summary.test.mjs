// =============================================================================
// site/test/summary.test.mjs: checks site/src/summary.js, the code that builds
// the summary table on the Results & Methods page, on a small made-up summary
// whose correct display is written out by hand:
//   - Dice to 3 decimals, HD95 to 1 decimal (docs/METRIC_RULES.md 5);
//   - "mean ± SD" and "median (25th to 75th percentile)" in that form;
//   - case-type counts copied as they are; rows in the order WT, TC, ET;
//   - a summary whose Dice and HD95 counts differ is refused.
// Runs with plain Node: node site/test/summary.test.mjs
// =============================================================================

import { summaryRows } from "../src/summary.js";

let failures = 0;
function check(what, got, expected) {
  if (got !== expected) {
    failures++;
    console.log(`FAIL ${what}: got "${got}", expected "${expected}"`);
  }
}

// A made-up summary in the shape of results/summary.json.
function region(n, miss, falseAlarm, bothEmpty) {
  return {
    all_cases: {
      dice: { n, mean: 0.90835, sd: 0.10955, median: 0.94117, q25: 0.90851, q75: 0.96325 },
      hd95_mm: { n, mean: 7.9979, sd: 13.147, median: 3.0, q25: 1.7320508, q75: 7.7775 },
    },
    case_type_counts: { both_present: n - miss - falseAlarm - bothEmpty, miss, false_alarm: falseAlarm, both_empty: bothEmpty },
  };
}
const fake = { regions: { WT: region(10, 0, 0, 0), TC: region(10, 1, 0, 0), ET: region(10, 0, 2, 3) } };
const rows = summaryRows(fake);

check("three rows", rows.length, 3);
check("row 1 is WT", rows[0].region, "Whole tumor (WT)");
check("row 3 is ET", rows[2].region, "Enhancing tumor (ET)");
check("n", rows[0].n, "10");
check("Dice mean ± SD", rows[0].diceMeanSd, "0.908 ± 0.110");
check("Dice median (IQR)", rows[0].diceMedianIqr, "0.941 (0.909 to 0.963)");
check("HD95 mean ± SD", rows[0].hd95MeanSd, "8.0 ± 13.1");
check("HD95 median (IQR)", rows[0].hd95MedianIqr, "3.0 (1.7 to 7.8)");
check("TC misses", rows[1].misses, "1");
check("ET false alarms", rows[2].falseAlarms, "2");
check("ET correctly absent", rows[2].bothEmpty, "3");

const broken = structuredClone(fake);
broken.regions.TC.all_cases.hd95_mm.n = 9;
let threw = false;
try {
  summaryRows(broken);
} catch {
  threw = true;
}
check("differing counts refused", threw, true);

if (failures > 0) {
  console.log(`${failures} summary test(s) failed.`);
  process.exit(1);
}
console.log("All summary tests passed.");
