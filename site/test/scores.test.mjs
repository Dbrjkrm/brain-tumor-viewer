// =============================================================================
// site/test/scores.test.mjs: checks site/src/scores.js, the code that writes
// the scores panel, against answers written out by hand:
//   - display rounding follows docs/METRIC_RULES.md 5 (Dice 3 decimals, HD95 1);
//   - each of the four case types gets its own sentence, and a penalty HD95 is
//     never described as a measured distance;
//   - an unknown case type stops with an error instead of showing something.
// Runs with plain Node: node site/test/scores.test.mjs
// =============================================================================

import { formatDice, formatHd95, plainSentence, scoreRows } from "../src/scores.js";

let failures = 0;
function check(what, ok) {
  if (!ok) {
    failures++;
    console.log(`FAIL ${what}`);
  }
}

// ---- Rounding (values chosen to test the edges) ----------------------------------
check("Dice 0.91894 -> 0.919", formatDice(0.91894) === "0.919");
check("Dice 0.9 -> 0.900", formatDice(0.9) === "0.900");
check("Dice 0 -> 0.000", formatDice(0) === "0.000");
check("Dice 1 -> 1.000", formatDice(1) === "1.000");
check("HD95 2.23606797749979 -> 2.2 mm", formatHd95(2.23606797749979) === "2.2 mm");
check("HD95 373.1286641361127 -> 373.1 mm", formatHd95(373.1286641361127) === "373.1 mm");
check("HD95 1 -> 1.0 mm", formatHd95(1) === "1.0 mm");

// ---- One sentence per case type -----------------------------------------------------
const present = { dice: 0.90149, hd95_mm: 2.0, case_type: "both_present", reference_voxels: 46160, ai_voxels: 45001 };
const s1 = plainSentence("ET", present);
check("both present: Dice shown", s1.includes("Dice 0.901"));
check("both present: HD95 shown", s1.includes("HD95 2.0 mm"));
check("both present: voxel counts with separators", s1.includes("46,160") && s1.includes("45,001"));
check("both present: no penalty wording", !s1.includes("penalty"));

const falseAlarm = { dice: 0, hd95_mm: 373.1286641361127, case_type: "false_alarm", reference_voxels: 0, ai_voxels: 120 };
const s2 = plainSentence("ET", falseAlarm);
check("false alarm: says the reference has none", s2.includes("reference has no enhancing tumor"));
check("false alarm: says penalty, not measured", s2.includes("penalty") && s2.includes("not a measured distance"));

const miss = { dice: 0, hd95_mm: 373.1286641361127, case_type: "miss", reference_voxels: 300, ai_voxels: 0 };
const s3 = plainSentence("TC", miss);
check("miss: says the AI marked none", s3.includes("AI marked none") && s3.includes("tumor core"));
check("miss: says penalty", s3.includes("penalty"));

const empty = { dice: 1, hd95_mm: 0, case_type: "both_empty", reference_voxels: 0, ai_voxels: 0 };
check("both empty: correctly absent", plainSentence("ET", empty).includes("correctly absent"));

let threw = false;
try {
  plainSentence("WT", { ...present, case_type: "something_else" });
} catch {
  threw = true;
}
check("unknown case type stops with an error", threw);

// ---- The rows come out in the order WT, TC, ET ---------------------------------------
const rows = scoreRows({ WT: present, TC: miss, ET: empty });
check("three rows", rows.length === 3);
check("row order WT, TC, ET", rows[0].region.includes("WT") && rows[1].region.includes("TC") && rows[2].region.includes("ET"));
check("row values rounded", rows[1].dice === "0.000" && rows[1].hd95 === "373.1 mm");

if (failures > 0) {
  console.log(`${failures} score test(s) failed.`);
  process.exit(1);
}
console.log("All score tests passed.");
