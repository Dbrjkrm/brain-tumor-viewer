// =============================================================================
// site/src/results-page.js: the code for results.html (Results & Methods).
// It reads results/summary.json (and results/web_cases/cases.json) directly from the repo's results folder (Vite
// copies its numbers into the built page), so no number on this page is typed
// by hand. If the summary file changes, the page changes with it.
// =============================================================================

import summary from "../../results/summary.json";
import demoCases from "../../results/web_cases/cases.json";
import diceChart from "../../results/figures/chart_dice_per_case.svg";
import hd95Chart from "../../results/figures/chart_hd95_per_case.svg";
import { summaryRows } from "./summary.js";

// The sentence above the table: how many cases and patients, from the file.
document.getElementById("test-set-size").textContent =
  `${summary.cases} cases from ${summary.patients} patients ` +
  `(${summary.patients_with_two_or_more_cases} patients contribute more than one scan; ` +
  `each scan counts as one case, as in BraTS).`;

// The table: one row per region; cells hold text only.
const body = document.getElementById("summary-rows");
for (const row of summaryRows(summary)) {
  const line = document.createElement("tr");
  const cells = [
    [row.region, false],
    [row.n, true],
    [row.diceMeanSd, true],
    [row.diceMedianIqr, true],
    [row.hd95MeanSd, true],
    [row.hd95MedianIqr, true],
    [row.misses, true],
    [row.falseAlarms, true],
    [row.bothEmpty, true],
  ];
  for (const [text, isNumber] of cells) {
    const cell = document.createElement("td");
    cell.textContent = text;
    if (isNumber) cell.className = "number";
    line.append(cell);
  }
  body.append(line);
}

// The demo-case sources table: one row per demo case, read from
// results/web_cases/cases.json (made by scripts/19_make_cases_json.py from
// TCIA's mapping table). Each case name links to that case in the viewer.
const sources = document.getElementById("demo-sources");
for (const demo of demoCases.cases) {
  const line = document.createElement("tr");
  const caseCell = document.createElement("td");
  const link = document.createElement("a");
  link.href = `/?case=${encodeURIComponent(demo.case_id)}`;
  link.textContent = demo.case_id;
  caseCell.append(link);
  const sourceCell = document.createElement("td");
  sourceCell.textContent = demo.source_collection;
  line.append(caseCell, sourceCell);
  sources.append(line);
}

// The two charts (Session 27): SVG files drawn by scripts/27_make_charts.py
// from results/locked_test/metrics_per_case.csv. Importing them gives their
// web address; Vite copies them into the built site.
document.getElementById("chart-dice").src = diceChart;
document.getElementById("chart-hd95").src = hd95Chart;
