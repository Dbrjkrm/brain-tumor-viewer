# =============================================================================
# scripts/19_make_cases_json.py  (Session 19, Half A)
#
# What this file is for:
#   Write cases.json: the list of the 8 demo cases the website's case picker
#   offers, in the order of results/demo_cases.csv (typical, good, failure,
#   variety). Before writing, it checks for every case that:
#     - its web files were made and passed every check (the report written by
#       scripts/prepare_web_case.py says all_checks_pass);
#     - the web files on disk are the ones that report describes (SHA-256);
#     - the scores in its case.json equal results/locked_test/metrics_per_case.csv
#       exactly (so the site can only show numbers that come from results/).
#
# How it fits the project:
#   cases.json holds names, labels and each case's two-sentence description
#   (added Dec 19, 2026), no scan data. It is
#   written next to the web files (C:\BrainTumorData\web_dev, which the
#   development server serves at /local-data/) and a copy is kept in the repo
#   at results/web_cases/cases.json as a record.
#
# Run: .\.venv\Scripts\python.exe scripts\19_make_cases_json.py
# =============================================================================

import hashlib
import json
import os
import sys

import pandas as pd

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_ROOT = r"C:\BrainTumorData\web_dev"
DEMO_CASES = os.path.join(PROJECT, "results", "demo_cases.csv")
METRICS = os.path.join(PROJECT, "results", "locked_test", "metrics_per_case.csv")
REPORTS = os.path.join(PROJECT, "results", "web_cases")
REGIONS = ["WT", "TC", "ET"]

# Plain names for the four groups of the demo rule (docs/METHODS_NOTES.md 7).
GROUP_LABELS = {
    "1 typical": "Typical case: overall score close to the middle (median) of the test cases it was chosen from",
    "2 good": "Good case: overall score in the top quarter, but not the very best",
    "3 failure": "Failure: one of the lowest overall scores",
    "4 variety": "Variety: chosen for its small tumor",
}


def sha256_of(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


demo = pd.read_csv(DEMO_CASES)
final = demo[demo["status"] == "final"]
metrics = pd.read_csv(METRICS).set_index("case_id")
problems = []
cases = []
for _, row in final.iterrows():
    case_id = row["case_id"]
    # ---- 1. The web files passed their checks and are unchanged since ----------------
    with open(os.path.join(REPORTS, f"{case_id}_prepare_report.json")) as handle:
        report = json.load(handle)
    if not report["all_checks_pass"]:
        problems.append(f"{case_id}: its web-file checks did not pass")
    for name, info in report["files"].items():
        if name == "case.json":
            continue
        if sha256_of(os.path.join(WEB_ROOT, case_id, name)) != info["sha256"]:
            problems.append(f"{case_id}/{name}: differs from the checked file")
    # ---- 2. Its case.json scores equal the results file exactly -----------------------
    with open(os.path.join(WEB_ROOT, case_id, "case.json")) as handle:
        case_info = json.load(handle)
    for region in REGIONS:
        shown = case_info["scores"][region]
        if (shown["dice"] != float(metrics.loc[case_id, f"dice_{region}"])
                or shown["hd95_mm"] != float(metrics.loc[case_id, f"hd95_{region}_mm"])
                or shown["case_type"] != metrics.loc[case_id, f"case_type_{region}"]):
            problems.append(f"{case_id} {region}: case.json scores differ from metrics_per_case.csv")
    # ---- 3. Its description equals results/demo_cases.csv (Dice to 3 decimals) -------
    if case_info["description"] != row["description"]:
        problems.append(f"{case_id}: case.json description differs from demo_cases.csv")
    # ---- 4. The picker entry: names, labels and the description -----------------------
    cases.append({
        "case_id": case_id,
        "group": row["group"],
        "group_label": GROUP_LABELS[row["group"]],
        "source_collection": row["source_collection"],
        "description": row["description"],
    })

if problems:
    print("STOP:", *problems, sep="\n  ")
    sys.exit(1)

listing = {
    "what_this_is": "The 8 demo cases, chosen by the rule in docs/METHODS_NOTES.md 7 and confirmed by Debraj Karmaker on Dec 19, 2026.",
    "made_by": "scripts/19_make_cases_json.py from results/demo_cases.csv",
    "cases": cases,
}
for path in (os.path.join(WEB_ROOT, "cases.json"), os.path.join(REPORTS, "cases.json")):
    with open(path, "w") as handle:
        json.dump(listing, handle, indent=2)
for entry in cases:
    print(f"  {entry['case_id']}  {entry['group']:10s}  {entry['source_collection']}")
print(f"cases.json written: {len(cases)} cases; every case's web files and scores checked.")
