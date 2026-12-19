# =============================================================================
# scripts/14_choose_demo_cases.py  (Session 14)
#
# What this file is for:
#   Apply the demo-case selection rule exactly as approved by Debraj on
#   Dec 18, 2026 (docs/METHODS_NOTES.md section 7), before anyone looked at a
#   picture of a locked-test case. It produces the shortlist of 12 (four groups
#   of 3) and saves the output of every step, so anyone can check that the
#   cases were chosen by the rule and not by hand.
#
# How it fits the project:
#   The 12 are then checked by eye in 3D Slicer (Step 5). Only a file problem
#   may drop a case. The final 8 are the first two remaining cases of each
#   group; they become the website's demo cases.
#
# Inputs (arguments, in order):
#   1. results\locked_test\metrics_per_case.csv   (the scored locked test)
#   2. data_lists\case_status.csv                 (source_in_tcia column)
#   3. folder to write into (normally results\demo_selection)
# Run:
#   .\.venv\Scripts\python.exe scripts\14_choose_demo_cases.py results\locked_test\metrics_per_case.csv data_lists\case_status.csv results\demo_selection
#
# Outputs (in the output folder):
#   step1_eligible.csv     every eligible case with its score (Steps 1 and 2)
#   step1_excluded.csv     every locked-test case left out, with the reason
#   step4_failure_pool.csv the bottom-tenth cases, their weakest region and kind
#   shortlist_12.csv       the 12, in group order, with the reason for each pick
#   selection_log.json     the cut-off numbers (median, percentiles) and notes
# =============================================================================

import json
import os
import sys

import numpy as np
import pandas as pd

REGIONS = ["WT", "TC", "ET"]          # the order also breaks ties (WT, then TC, then ET)
LOOKED_AT_EARLY = "BraTS2021_00495"   # opened in Session 3, before the lists existed

metrics_csv, status_csv, out_folder = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out_folder, exist_ok=True)
metrics = pd.read_csv(metrics_csv)
status = pd.read_csv(status_csv)
log = {"rule": "docs/METHODS_NOTES.md section 7, approved Dec 18, 2026",
       "inputs": [metrics_csv.replace("\\", "/"), status_csv.replace("\\", "/")],
       "notes": []}

# ---- Step 1. Which cases may be chosen --------------------------------------
# Join the source_in_tcia column onto the scores by case ID.
cases = metrics.merge(status[["case_id", "source_in_tcia"]], on="case_id", how="left")
assert cases["source_in_tcia"].notna().all(), "a scored case is missing from case_status.csv"

dice_columns = [f"dice_{r}" for r in REGIONS]
complete = cases[dice_columns].notna().all(axis=1)


def why_excluded(row, is_complete):
    """Return the reason a case cannot be chosen, or "" if it can."""
    if not is_complete:
        return "no complete result for all three regions"
    if row["source_in_tcia"] != "yes":
        return "no named TCIA source collection to cite (U15)"
    if row["case_id"] == LOOKED_AT_EARLY:
        return "looked at in Session 3, before the lists existed"
    return ""


cases["excluded_because"] = [why_excluded(row, ok) for (_, row), ok in zip(cases.iterrows(), complete)]
excluded = cases[cases["excluded_because"] != ""]
eligible = cases[cases["excluded_because"] == ""].copy()
excluded[["case_id", "patient_id", "source", "excluded_because"]].to_csv(
    os.path.join(out_folder, "step1_excluded.csv"), index=False)
log["locked_test_cases"] = int(len(cases))
log["eligible_cases"] = int(len(eligible))
log["excluded_by_reason"] = excluded["excluded_because"].value_counts().to_dict()
log["eligible_by_source"] = eligible["source"].value_counts().sort_index().to_dict()

# ---- Step 2. One score per case: the mean of its three Dice values ---------
eligible["case_score"] = eligible[dice_columns].mean(axis=1)
# Sorting by case number first makes every later tie go to the lower number.
eligible = eligible.sort_values("case_id").reset_index(drop=True)
eligible[["case_id", "patient_id", "source", "case_score"] + dice_columns +
         ["reference_voxels_WT", "reference_voxels_ET"]].to_csv(
    os.path.join(out_folder, "step1_eligible.csv"), index=False)

# ---- Step 3. Ties and "one person once" -------------------------------------
# taken_cases: the shortlist so far; taken_patients: whose scans are already in.
taken_cases, taken_patients, shortlist = set(), set(), []


def can_take(row):
    return row["case_id"] not in taken_cases and row["patient_id"] not in taken_patients


def take(row, group, slot, reason):
    taken_cases.add(row["case_id"])
    taken_patients.add(row["patient_id"])
    shortlist.append({"group": group, "slot": slot, "case_id": row["case_id"],
                      "patient_id": row["patient_id"], "source": row["source"],
                      "case_score": row["case_score"], "dice_WT": row["dice_WT"],
                      "dice_TC": row["dice_TC"], "dice_ET": row["dice_ET"],
                      "reference_voxels_WT": int(row["reference_voxels_WT"]),
                      "reference_voxels_ET": int(row["reference_voxels_ET"]),
                      "why_picked": reason})


TIE_DECIMALS = 12   # distances equal to 12 decimal places count as a tie


def distance_to(scores_column, target):
    """How far each score is from `target`, rounded to 12 decimal places.
    Why round: a computer stores numbers with about 16 significant digits, so
    two distances that are equal on paper can differ in the last digit. Example
    (Dec 19, 2026, found by Debraj): the median of 250 scores is the average of
    the two middle scores, so both are exactly equally far from it, but the
    computer gave 2.200835384746913e-05 and 2.200835384735811e-05. Rounding to
    12 decimals removes such noise (real score differences here are far larger),
    so step 3 of the rule (ties go to the lower case number) is applied."""
    return (scores_column - target).abs().round(TIE_DECIMALS)


def take_closest(target, how_many, group, label):
    """Take the cases whose score is closest to `target`; ties go to the lower case number."""
    ranked = eligible.assign(distance=distance_to(eligible["case_score"], target))
    ranked = ranked.sort_values(["distance", "case_id"], kind="stable")
    picked = 0
    for _, row in ranked.iterrows():
        if picked == how_many:
            break
        if can_take(row):
            picked += 1
            take(row, group, picked, f"{label}: score {row['case_score']:.4f}, "
                                     f"{row['distance']:.4f} from {target:.4f}")


scores = eligible["case_score"].to_numpy()

# ---- Step 4, group 1. Typical: closest to the median case score ------------
median_score = float(np.median(scores))
log["median_case_score"] = median_score
take_closest(median_score, 3, "1 typical", "closest to the median case score")

# ---- Step 4, group 2. Good: closest to the 87.5th percentile ---------------
p875 = float(np.percentile(scores, 87.5))      # linear interpolation, numpy's default
log["p87_5_case_score"] = p875
take_closest(p875, 3, "2 good", "closest to the 87.5th percentile")

# ---- Step 4, group 3. Clear failures of different kinds (bottom tenth) -----
p10 = float(np.percentile(scores, 10))
log["p10_case_score"] = p10
pool = eligible[eligible["case_score"] <= p10].copy()


def weakest_region(row):
    """The region with the lowest Dice; ties go to WT, then TC, then ET."""
    values = [row[f"dice_{r}"] for r in REGIONS]
    return REGIONS[values.index(min(values))]


def call_kind(row):
    """Under-call: the model marked fewer voxels than the reference in its weakest
    region (a complete miss included). Over-call: it marked more."""
    region = row["weakest_region"]
    predicted, reference = row[f"predicted_voxels_{region}"], row[f"reference_voxels_{region}"]
    if predicted < reference:
        return "under-call"
    if predicted > reference:
        return "over-call"
    return "equal"            # not expected; the rule names no third kind


pool["weakest_region"] = pool.apply(weakest_region, axis=1)
pool["kind"] = pool.apply(call_kind, axis=1)
pool = pool.sort_values(["case_score", "case_id"], kind="stable")
pool[["case_id", "patient_id", "source", "case_score", "weakest_region", "kind"] + dice_columns +
     [f"{w}_voxels_{r}" for r in REGIONS for w in ("reference", "predicted")]].to_csv(
    os.path.join(out_folder, "step4_failure_pool.csv"), index=False)
log["failure_pool_size"] = int(len(pool))
log["failure_pool_kinds"] = pool["kind"].value_counts().to_dict()
if (pool["kind"] == "equal").any():
    log["notes"].append("A bottom-tenth case had equal voxel counts in its weakest region; "
                        "the rule names no kind for it, so it is only used as 'either kind'.")


def describe_failure(row):
    region = row["weakest_region"]
    return (f"{row['kind']} in {region} (reference {int(row[f'reference_voxels_{region}'])} voxels, "
            f"AI {int(row[f'predicted_voxels_{region}'])}); score {row['case_score']:.4f}")


kinds_present = set(pool["kind"]) & {"under-call", "over-call"}
if len(kinds_present) == 2:
    slot = 0
    for kind in ("under-call", "over-call"):              # the lowest-scoring of each kind
        for _, row in pool[pool["kind"] == kind].iterrows():
            if can_take(row):
                slot += 1
                take(row, "3 failure", slot, f"lowest-scoring {kind}: " + describe_failure(row))
                break
    for _, row in pool.iterrows():                         # then the next-lowest of either kind
        if can_take(row):
            slot += 1
            take(row, "3 failure", slot, "next-lowest case of either kind: " + describe_failure(row))
            break
else:
    log["notes"].append("The bottom tenth holds only one kind of failure, so the 3 lowest were taken.")
    slot = 0
    for _, row in pool.iterrows():
        if slot == 3:
            break
        if can_take(row):
            slot += 1
            take(row, "3 failure", slot, "one of the 3 lowest: " + describe_failure(row))

# ---- Step 4, group 4. Variety ----------------------------------------------
by_size = eligible.sort_values(["reference_voxels_WT", "case_id"], kind="stable")


def first_takeable(table):
    for _, row in table.iterrows():
        if can_take(row):
            return row
    return None


# (a) the smallest reference whole tumor
row = first_takeable(by_size)
take(row, "4 variety", 1, f"(a) smallest reference whole tumor: {int(row['reference_voxels_WT'])} voxels")

# (b) no enhancing tumor in the reference, closest to the median of such cases;
#     the stated fallback if there is none: the second-smallest whole tumor.
no_et = eligible[eligible["reference_voxels_ET"] == 0]
log["eligible_cases_without_enhancing_tumor"] = int(len(no_et))
if len(no_et) > 0:
    target = float(np.median(no_et["case_score"]))
    ranked = no_et.assign(distance=distance_to(no_et["case_score"], target))
    row = first_takeable(ranked.sort_values(["distance", "case_id"], kind="stable"))
    take(row, "4 variety", 2, f"(b) no enhancing tumor, closest to that group's median {target:.4f}")
else:
    log["notes"].append("No eligible case lacks an enhancing tumor, so slot 4(b) uses the rule's "
                        "stated fallback: the second-smallest whole tumor (one person once).")
    row = first_takeable(by_size)
    take(row, "4 variety", 2, f"(b) FALLBACK, no eligible case lacks enhancing tumor: "
                              f"second-smallest whole tumor, {int(row['reference_voxels_WT'])} voxels")

# (c) the largest reference whole tumor
row = first_takeable(eligible.sort_values(["reference_voxels_WT", "case_id"],
                                          ascending=[False, True], kind="stable"))
take(row, "4 variety", 3, f"(c) largest reference whole tumor: {int(row['reference_voxels_WT'])} voxels")

# ---- Save the shortlist and the log ------------------------------------------
shortlist = pd.DataFrame(shortlist)
assert len(shortlist) == 12 and shortlist["patient_id"].is_unique and shortlist["case_id"].is_unique
shortlist.to_csv(os.path.join(out_folder, "shortlist_12.csv"), index=False)
with open(os.path.join(out_folder, "selection_log.json"), "w") as handle:
    json.dump(log, handle, indent=2)

print(json.dumps(log, indent=2))
print(shortlist[["group", "slot", "case_id", "source", "case_score", "why_picked"]].to_string(index=False))
