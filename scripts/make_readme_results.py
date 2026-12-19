# =============================================================================
# scripts/make_readme_results.py  (Session 28, Dec 19, 2026)
#
# What this file is for:
#   Writes the short results summary in README.md from results/summary.json,
#   so no result in the README is typed by hand. It replaces everything
#   between the two markers
#       <!-- results:start -->   and   <!-- results:end -->
#   and leaves the rest of the README alone. scripts/check_site_numbers.py
#   imports results_block() from here and fails if the README's block is out
#   of date.
#   Rounding follows docs/METRIC_RULES.md 5: Dice 3 decimals, HD95 1 decimal.
#
# Run: .\.venv\Scripts\python.exe scripts\make_readme_results.py
# =============================================================================

import json
import os
import re

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(PROJECT, "README.md")
NAMES = {"WT": "Whole tumor", "TC": "Tumor core", "ET": "Enhancing tumor"}


def results_block():
    """The README's results text, built from results/summary.json."""
    with open(os.path.join(PROJECT, "results", "summary.json")) as file:
        summary = json.load(file)

    # One table row per region: median Dice with its IQR, mean Dice, median HD95.
    rows = []
    for region, name in NAMES.items():
        stats = summary["regions"][region]["all_cases"]
        dice, hd95 = stats["dice"], stats["hd95_mm"]
        rows.append(
            f"| {name} | {dice['median']:.3f} ({dice['q25']:.3f}–{dice['q75']:.3f}) "
            f"| {dice['mean']:.3f} | {hd95['median']:.1f} mm |"
        )

    return (
        f"A pretrained model (not trained by this project) scored on {summary['cases']} held-out "
        f"cases from {summary['patients']} patients of a public dataset, against expert-approved "
        "reference outlines. Every case counts in every region. Generated from "
        "`results/summary.json` by `scripts/make_readme_results.py`.\n"
        "\n"
        "| Region | Dice, median (IQR) | Dice, mean | HD95, median |\n"
        "|---|---|---|---|\n"
        + "\n".join(rows)
        + "\n"
    )


def main():
    """Put the block between the markers in README.md."""
    with open(README, encoding="utf-8") as file:
        text = file.read()
    pattern = re.compile(r"(<!-- results:start -->\n).*?(<!-- results:end -->)", re.S)
    if not pattern.search(text):
        raise SystemExit("README.md has no results markers; nothing written.")
    text = pattern.sub(lambda match: match.group(1) + results_block() + match.group(2), text)
    with open(README, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)
    print("README results block written from results/summary.json")


if __name__ == "__main__":
    main()
