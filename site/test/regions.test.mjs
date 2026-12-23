// =============================================================================
// site/test/regions.test.mjs: checks the colour rules in site/src/regions.js
// against a truth table written out by hand, for EVERY combination:
//   - comparison: 4 AI labels x 4 reference labels x 3 regions = 48 cases
//   - single outline: 4 labels x 8 on/off choices of the 3 regions = 32 cases
//   - lookup tables: the same 48 + 32 combinations, against the two functions
// The tables below do not call the code they check, so a mistake in the code
// cannot hide itself. Runs with plain Node, no extra library:
//   node site/test/regions.test.mjs
// =============================================================================

import { compareCode, compareTable, findBadLabel, singleCode, singleTable } from "../src/regions.js";

let failures = 0;
function check(what, got, expected) {
  if (got !== expected) {
    failures++;
    console.log(`FAIL ${what}: got ${got}, expected ${expected}`);
  }
}

// Which labels each region contains, written out by hand (1 = yes).
//            label: 0  1  2  4
const MEMBER = {
  WT: { 0: 0, 1: 1, 2: 1, 4: 1 },
  TC: { 0: 0, 1: 1, 2: 0, 4: 1 },
  ET: { 0: 0, 1: 0, 2: 0, 4: 1 },
};
const LABELS = [0, 1, 2, 4];

// ---- Comparison: 48 cases ------------------------------------------------------
// Expected code: 3 both, 2 AI only, 1 reference only, 0 neither.
let compared = 0;
for (const region of ["WT", "TC", "ET"]) {
  for (const ai of LABELS) {
    for (const reference of LABELS) {
      const a = MEMBER[region][ai];
      const r = MEMBER[region][reference];
      const expected = a && r ? 3 : a ? 2 : r ? 1 : 0;
      check(`compare ${region} ai=${ai} ref=${reference}`, compareCode(ai, reference, region), expected);
      compared++;
    }
  }
}

// The cases the audit named (Table 4), checked one by one in words.
check("ai 2, ref 4, ET: reference only", compareCode(2, 4, "ET"), 1);
check("ai 2, ref 4, TC: reference only", compareCode(2, 4, "TC"), 1);
check("ai 2, ref 4, WT: both", compareCode(2, 4, "WT"), 3);
check("ai 1, ref 4, TC: both", compareCode(1, 4, "TC"), 3);
check("ai 1, ref 4, ET: reference only", compareCode(1, 4, "ET"), 1);
check("ai 4, ref 1, ET: AI only", compareCode(4, 1, "ET"), 2);
check("ai 0, ref 2, TC: neither", compareCode(0, 2, "TC"), 0);

// More than one region, or none, must be refused.
for (const bad of ["", "WT,TC", undefined, "XX"]) {
  let refused = false;
  try { compareCode(1, 1, bad); } catch { refused = true; }
  check(`compare refuses region ${JSON.stringify(bad)}`, refused, true);
}

// ---- Single outline: 32 cases -----------------------------------------------------
// Expected: the innermost switched-on region that contains the label
// (3 ET, then 2 TC, then 1 WT), else 0.
let singles = 0;
for (let mask = 0; mask < 8; mask++) {
  const regions = ["WT", "TC", "ET"].filter((_, i) => mask & (1 << i));
  for (const label of LABELS) {
    let expected = 0;
    if (regions.includes("WT") && MEMBER.WT[label]) expected = 1;
    if (regions.includes("TC") && MEMBER.TC[label]) expected = 2;
    if (regions.includes("ET") && MEMBER.ET[label]) expected = 3;
    check(`single [${regions}] label=${label}`, singleCode(label, regions), expected);
    singles++;
  }
}

// ---- Lookup tables -------------------------------------------------------------------
// The tables main.js uses must give the same answer as singleCode and
// compareCode (checked against the hand-written truth tables above) for every
// label and region combination.
let looked = 0;
for (let mask = 0; mask < 8; mask++) {
  const regions = ["WT", "TC", "ET"].filter((_, i) => mask & (1 << i));
  const table = singleTable(regions);
  for (const label of LABELS) {
    check(`single table [${regions}] label=${label}`, table[label], singleCode(label, regions));
    looked++;
  }
}
for (const region of ["WT", "TC", "ET"]) {
  const table = compareTable(region);
  for (const ai of LABELS) {
    for (const reference of LABELS) {
      check(`compare table ${region} ai=${ai} ref=${reference}`, table[ai * 5 + reference], compareCode(ai, reference, region));
      looked++;
    }
  }
}

// ---- Label check: only 0, 1, 2 and 4 are allowed ----------------------------------------
check("allowed labels pass", findBadLabel(new Uint8Array([0, 1, 2, 4, 0])), -1);
for (const bad of [3, 5, 255, -1, 0.5, 1.5, NaN]) {
  check(`label ${bad} is refused`, findBadLabel([0, 1, bad, 4]), 2);
}
check("a bad first label is found", findBadLabel([3, 0]), 0);
check("a bad last label is found", findBadLabel([0, 4, 3]), 2);

console.log(`${compared} comparison cases and ${singles} single-outline cases checked, and ${looked} lookup-table answers.`);
if (failures) {
  console.log(`${failures} FAILED`);
  process.exit(1);
}
console.log("All region tests passed.");
