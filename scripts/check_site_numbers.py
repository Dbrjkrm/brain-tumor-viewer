# =============================================================================
# scripts/check_site_numbers.py  (Sessions 26-28, Dec 19, 2026)
#
# What this file is for:
#   The project rule is that every number on the site and in the README comes
#   from the project's records by script, or is checked against them by script.
#   The Results & Methods text has numbers in its sentences, so this script
#   checks them:
#     1. In the pages, each number in a sentence sits in a tag like
#          <span data-fact="locked_cases">399</span>
#        and the script recomputes "locked_cases" from the files (results/,
#        data_lists/) and fails if the page says anything else.
#     2. Any other number in the visible text must be on a short allowlist
#        (ALLOWED, below), each with its reason (a setting, a software version,
#        a year in a name). Citations (<ol class="citations">) and code
#        (<code>) are not scanned: they hold reference details, not results.
#     3. The README's results block, between the markers
#          <!-- results:start --> and <!-- results:end -->,
#        must equal what scripts/make_readme_results.py writes; numbers
#        elsewhere in the README follow rule 2.
#   It fails (exit code 1) on any mismatch, untagged number or unknown fact.
#
# Run: .\.venv\Scripts\python.exe scripts\check_site_numbers.py
# =============================================================================

import json
import os
import re
import sys
from html.parser import HTMLParser

import pandas as pd

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT, "scripts"))


def path(*parts):
    return os.path.join(PROJECT, *parts)


def comma(n):
    return f"{int(n):,}"


def d3(x):
    """Dice and other 0-1 values: 3 decimals (docs/METRIC_RULES.md 5)."""
    return f"{x:.3f}"


def mm1(x):
    """Distances in mm: 1 decimal (docs/METRIC_RULES.md 5)."""
    return f"{x:.1f}"


# ---- The records ------------------------------------------------------------------
status = pd.read_csv(path("data_lists", "case_status.csv"))
locked = pd.read_csv(path("data_lists", "locked_test.csv"))
dev = pd.read_csv(path("data_lists", "dev_pool.csv"))
seen = pd.read_csv(path("data_lists", "seen_sanity.csv"))
metrics = pd.read_csv(path("results", "locked_test", "metrics_per_case.csv")).set_index("case_id")
summary = json.load(open(path("results", "summary.json")))
seen_summary = json.load(open(path("results", "seen_sanity", "seen_sanity_summary.json")))
seen_metrics = pd.read_csv(path("results", "seen_sanity", "metrics_per_case.csv"))
swap = pd.read_csv(path("results", "seen_sanity", "swap_test_per_case.csv"))
b1 = json.load(open(path("results", "pipeline_checks", "b1_md5_comparison.json")))
monai_locked = json.load(open(path("results", "pipeline_checks", "session13_monai_check_locked.json")))
held = pd.read_csv(path("results", "held_out_vs_seen.csv"))
worst5 = pd.read_csv(path("results", "worst_5_measurements.csv")).set_index(["case_id", "region"])
demo = pd.read_csv(path("results", "demo_cases.csv"))
final8 = demo[demo["status"] == "final"]
eligible = pd.read_csv(path("results", "demo_selection", "step1_eligible.csv"))
tcia_cmp = json.load(open(path("results", "demo_selection", "tcia_vs_kaggle.json")))

status_counts = status["status"].value_counts()
locked_with_source = locked.merge(status[["case_id", "source"]], on="case_id", suffixes=("_list", ""))
seen_status = status[status["status"] == "seen_2018"]
upenn = ("UPENN-GBM", "UPENN-GBM_Additional")
held_out = held[held["set"].str.startswith("locked")].set_index("region")
held_seen = held[~held["set"].str.startswith("locked")].set_index("region")
seen_ref = seen_metrics.copy()
locked_ref = metrics.copy()


def mean_dice(table, region, only_present=False):
    """Mean Dice of a region; with only_present, only cases whose reference has it."""
    rows = table[table[f"reference_voxels_{region}"] > 0] if only_present else table
    return rows[f"dice_{region}"].mean()


# ---- The facts: name -> the exact text the page must show ------------------------
FACTS = {
    # dataset and leakage (data_lists/)
    "all_cases": comma(len(status)),
    "seen_2018_cases": comma(status_counts["seen_2018"]),
    "earlier_year_cases": comma(status_counts["in_earlier_year_not_2018"]),
    "new_2021_cases": comma(status_counts["new_in_2021"]),
    "new_2021_patients": comma(status[status["status"] == "new_in_2021"]["patient_id"].nunique()),
    "not_previously_in_tcia": comma((status["source_in_tcia"] == "no").sum()),
    "locked_cases": comma(len(locked)),
    "locked_patients": comma(locked["patient_id"].nunique()),
    "dev_cases": comma(len(dev)),
    "dev_patients": comma(dev["patient_id"].nunique()),
    "seen_cases": comma(len(seen)),
    "upenn_locked_cases": comma(locked_with_source["source"].isin(upenn).sum()),
    "upenn_seen_2018_cases": comma(seen_status["source"].isin(upenn).sum()),
    # Kaggle copy versus TCIA's checksum list (Buffer B1)
    "kaggle_files_md5_checked": comma(b1["kaggle_nifti_file_names"]),
    "kaggle_files_md5_matching": comma(b1["matching"]),
    "kaggle_files_md5_differing": comma(b1["differing"]),
    # the model card (as recorded from the bundle README)
    "bundle_dice_WT": f"{seen_summary['reported_by_bundle']['WT']:.4f}",
    "bundle_dice_TC": f"{seen_summary['reported_by_bundle']['TC']:.4f}",
    "bundle_dice_ET": f"{seen_summary['reported_by_bundle']['ET']:.4f}",
    # pipeline checks
    "swap_cases": comma(len(swap)),
    "swap_WT_before": d3(swap["dice_WT_correct_order"].mean()),
    "swap_WT_after": d3(swap["dice_WT_swapped_order"].mean()),
    "monai_check_cases": comma(len(monai_locked["cases"])),
    # demo cases (results/demo_cases.csv, results/demo_selection/)
    "demo_cases": comma(len(final8)),
    "demo_from_ucsf": comma((final8["source_collection"] == "UCSF-PDGM").sum()),
    "demo_eligible": comma(len(eligible)),
    "tcia_files_compared": comma(tcia_cmp["files_compared"]) if tcia_cmp["all_identical"] else None,
}

# Results (results/summary.json, results/held_out_vs_seen.csv)
for region in ("WT", "TC", "ET"):
    stats = summary["regions"][region]["all_cases"]
    FACTS[f"median_dice_{region}"] = d3(stats["dice"]["median"])
    FACTS[f"mean_dice_{region}"] = d3(stats["dice"]["mean"])
    FACTS[f"median_hd95_{region}"] = mm1(stats["hd95_mm"]["median"])
    FACTS[f"mean_hd95_{region}"] = mm1(stats["hd95_mm"]["mean"])
    present = summary["regions"][region]["reference_region_present_only"]
    FACTS[f"present_cases_{region}"] = comma(present["dice"]["n"])
    FACTS[f"present_mean_hd95_{region}"] = mm1(present["hd95_mm"]["mean"])
    FACTS[f"false_alarms_{region}"] = comma(summary["regions"][region]["case_type_counts"]["false_alarm"])
    FACTS[f"no_shared_{region}"] = comma(summary["regions"][region]["both_present_but_no_shared_voxels"])
    FACTS[f"under_half_{region}"] = comma((metrics[f"dice_{region}"] < 0.5).sum())
    FACTS[f"seen_mean_dice_{region}"] = d3(held_seen.loc[region, "dice_mean"])
FACTS["seen_present_mean_dice_ET"] = d3(mean_dice(seen_metrics, "ET", only_present=True))
FACTS["locked_present_mean_dice_ET"] = d3(mean_dice(metrics, "ET", only_present=True))
FACTS["seen_no_et"] = comma((seen_metrics["reference_voxels_ET"] == 0).sum())
FACTS["locked_no_et"] = comma((metrics["reference_voxels_ET"] == 0).sum())
FACTS["seen_median_wt_voxels"] = comma(seen_metrics["reference_voxels_WT"].median())
FACTS["locked_median_wt_voxels"] = comma(metrics["reference_voxels_WT"].median())

# The two failure cases shown in detail
for case in ("BraTS2021_00021", "BraTS2021_00753"):
    short = case[-5:]
    for region in ("WT", "TC", "ET"):
        FACTS[f"{short}_dice_{region}"] = d3(metrics.loc[case, f"dice_{region}"])
        FACTS[f"{short}_hd95_{region}"] = mm1(metrics.loc[case, f"hd95_{region}_mm"])
        FACTS[f"{short}_ref_{region}"] = comma(metrics.loc[case, f"reference_voxels_{region}"])
        FACTS[f"{short}_ai_{region}"] = comma(metrics.loc[case, f"predicted_voxels_{region}"])
w = worst5.loc[("BraTS2021_00753", "WT")]
FACTS["00753_shared_WT"] = comma(w["voxels_in_both"])
FACTS["00753_ref_pieces_WT"] = comma(w["reference_pieces"])
FACTS["00753_ai_pieces_WT"] = comma(w["predicted_pieces"])
FACTS["00753_centres_mm_WT"] = f"{w['centre_distance_mm']:.0f}"
FACTS["00753_ratio_WT"] = f"{metrics.loc['BraTS2021_00753', 'predicted_voxels_WT'] / metrics.loc['BraTS2021_00753', 'reference_voxels_WT']:.0f}"
# The lowest-scoring case of the whole test set (case score = mean of the three
# Dice values, as in the demo rule). Only named if exactly one case is lowest.
case_scores = metrics[["dice_WT", "dice_TC", "dice_ET"]].mean(axis=1)
only_one_lowest = (case_scores == case_scores.min()).sum() == 1
FACTS["lowest_case_in_test"] = case_scores.idxmin() if only_one_lowest else None
FACTS["lowest_case_score"] = d3(case_scores.min())
FACTS["00753_patient_cases"] = comma((metrics["patient_id"] == metrics.loc["BraTS2021_00753", "patient_id"]).sum())

# ---- Numbers allowed without a tag, each with its reason ---------------------------
ALLOWED = {
    "0.5": "the model's fixed threshold, and 0.5% of brain voxels clipped for display (approved display choice)",
    "256": "8-bit storage has 256 brightness steps (a property of 8-bit numbers)",
    "95": "the 95 in HD95's definition (95th percentile, 95% of the edge)",
    "1": "1 mm voxels; Dice runs from 0 to 1; 'exactly 1' in the label test",
    "0": "Dice 0 (no overlap) and HD95 0 in definitions",
    "2021": "year in the dataset's name (BraTS 2021)",
    "2018": "year in the dataset's name (BraTS 2018)",
    "1.4.0": "MONAI version declared by the model (docs/METHODS_NOTES.md 4.2)",
    "2.4.0": "PyTorch version declared by the model (docs/METHODS_NOTES.md 4.2)",
    "0.5.4": "model bundle version (docs/METHODS_NOTES.md 4.1)",
    "0.69.0": "NiiVue version (site/package.json)",
    "4.0": "licence name, CC BY 4.0",
    "2.0": "licence name, Apache 2.0",
}

# A written date ("Dec 19, 2026", "November 16, 2026") is not a result: such
# dates are removed before numbers are looked for.
DATE = re.compile(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2}, \d{4}")
# Also not results: pointers to a section of a document ("section 3",
# "sections 1–2") and the numbers of a numbered list ("1. " at a line start).
SECTION_REF = re.compile(r"\bsections? \d+(?:[–-]\d+)?")
LIST_NUMBER = re.compile(r"^\d+\. ", re.M)


def not_results_removed(text):
    """The text with dates, section pointers and list numbers taken out."""
    for pattern in (DATE, SECTION_REF, LIST_NUMBER):
        text = pattern.sub("", text)
    return text

# A number: digits, optional thousands commas and decimals. Not part of a word
# (T1c, HD95), a path, or "8-bit" (a storage format, not a result).
NUMBER = re.compile(r"(?<![\w.\-/#])\d+(?:,\d{3})*(?:\.\d+)*(?![\w/]|-bit)")


class PageReader(HTMLParser):
    """Collects (text, fact name or None, skipped?) for every piece of text."""

    SKIP_TAGS = {"code", "script", "style", "title"}

    def __init__(self):
        super().__init__()
        self.stack = []
        self.pieces = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        void = tag in {"meta", "link", "br", "img", "input", "hr"}
        if not void:
            self.stack.append((tag, attrs))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if not data.strip():
            return
        skipped = any(t in self.SKIP_TAGS or "citations" in (a.get("class") or "") for t, a in self.stack)
        fact = next((a["data-fact"] for t, a in reversed(self.stack) if "data-fact" in a), None)
        self.pieces.append((data, fact, skipped))


problems = []
missing_facts = [name for name, value in FACTS.items() if value is None]
problems += [f"fact {name}: its source file does not hold the expected field" for name in missing_facts]
checked = 0
for page in ("index.html", "results.html", "about.html"):
    reader = PageReader()
    reader.feed(open(path("site", page), encoding="utf-8").read())
    for text, fact, skipped in reader.pieces:
        if skipped:
            continue
        if fact is not None:
            checked += 1
            if fact not in FACTS:
                problems.append(f"{page}: unknown fact '{fact}' ({text.strip()})")
            elif text.strip() != FACTS[fact]:
                problems.append(f"{page}: {fact} shows '{text.strip()}', records give '{FACTS[fact]}'")
            continue
        for token in NUMBER.findall(not_results_removed(text)):
            if token not in ALLOWED:
                problems.append(f"{page}: untagged number '{token}' in: {text.strip()[:90]}")

# ---- The README ----------------------------------------------------------------------
readme_path = path("README.md")
if os.path.exists(readme_path):
    readme = open(readme_path, encoding="utf-8").read()
    match = re.search(r"<!-- results:start -->\n(.*?)<!-- results:end -->", readme, re.S)
    if match:
        from make_readme_results import results_block
        if match.group(1) != results_block():
            problems.append("README: the results block differs from scripts/make_readme_results.py; re-run it")
        rest = readme.replace(match.group(0), "")
    else:
        rest = readme
    rest = re.sub(r"<!-- citations:start -->.*?<!-- citations:end -->", "", rest, flags=re.S)
    rest = re.sub(r"```.*?```", "", rest, flags=re.S)
    rest = re.sub(r"<!--.*?-->", "", rest, flags=re.S)  # comments are not shown
    rest = re.sub(r"`[^`]*`", "", rest)
    rest = re.sub(r"\]\([^)]*\)", "]", rest)
    rest = re.sub(r"https?://\S+", "", rest)
    for token in NUMBER.findall(not_results_removed(rest)):
        if token not in ALLOWED:
            problems.append(f"README: untagged number '{token}'")

if problems:
    print("STOP: numbers that are not supported by the records:", *problems, sep="\n  ")
    sys.exit(1)
print(f"All numbers checked: {checked} tagged numbers equal the records; every other number is on the allowlist.")
