// =============================================================================
// site/src/results-page.js: the code for results.html (Results & Methods).
// It reads results/summary.json directly from the repo's results folder (Vite
// copies its numbers into the built page), so no number on this page is typed
// by hand. If the summary file changes, the page changes with it.
// =============================================================================

import summary from "../../results/summary.json";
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
