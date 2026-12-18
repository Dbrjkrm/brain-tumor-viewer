# =============================================================================
# run_cases_template.py  (written Dec 18, 2026, for Sessions 10 and 12)
#
# What this file is for:
#   The batch version of kaggle/07_one_case/07_one_case.py. It runs the
#   pretrained model (MONAI brats_mri_segmentation v0.5.4; we did not train it)
#   on every case in ONE frozen case list, on Kaggle's GPU, and saves for each
#   case: the prediction (two formats), a copy of the expert-approved reference
#   outline, and a small JSON record (time, GPU memory, label check).
#   Scores are NOT computed here: they are computed on the laptop by
#   evaluation/metrics.py, so every number in results/ comes from repo code.
#
# How it fits the project:
#   This is a TEMPLATE. scripts/make_kaggle_run.py copies it into a run folder
#   (for example kaggle/10_seen_sanity/) and fills in the lines marked
#   "FILLED IN BY make_kaggle_run.py": the run's name, the frozen case list
#   pasted in word for word, and that list's SHA-256 fingerprint as recorded in
#   docs/METHODS_NOTES.md. The run stops at once if the pasted list does not
#   match the fingerprint, so it can only ever run on the frozen list.
#
# Safety features:
#   - Each case is saved the moment it finishes. If a run is cut off, the next
#     run can be given the old run's output (as a Kaggle "kernel source") and it
#     skips every case that already has its record file.
#   - Every reference outline's label values are checked (open item U14:
#     only 0, 1, 2 and 4 are allowed; 3 would mean the altered 2023 release).
#   - The weights' fingerprint is checked against the one recorded in Session 7.
# =============================================================================

import os
import subprocess
import sys

# ---- Settings FILLED IN BY make_kaggle_run.py --------------------------------
RUN_NAME = "12_locked_test"
CASE_LIST_SHA256 = "88e9cbceb24dcceaa7905dad34beaa5cce30dadcbb46a30d3196568e259bacb6"
SWAP_TEST_CASES = []
CASE_LIST_CSV = """case_id,patient_id,status,source
BraTS2021_00000,BraTS-GLI-00000,new_in_2021,UCSF-PDGM
BraTS2021_00002,BraTS-GLI-00002,new_in_2021,UCSF-PDGM
BraTS2021_00006,BraTS-GLI-00006,new_in_2021,UCSF-PDGM
BraTS2021_00011,BraTS-GLI-00011,new_in_2021,UCSF-PDGM
BraTS2021_00014,BraTS-GLI-00014,new_in_2021,UCSF-PDGM
BraTS2021_00016,BraTS-GLI-00016,new_in_2021,UCSF-PDGM
BraTS2021_00017,BraTS-GLI-00017,new_in_2021,UCSF-PDGM
BraTS2021_00018,BraTS-GLI-00018,new_in_2021,UCSF-PDGM
BraTS2021_00021,BraTS-GLI-00021,new_in_2021,UCSF-PDGM
BraTS2021_00022,BraTS-GLI-00022,new_in_2021,UCSF-PDGM
BraTS2021_00024,BraTS-GLI-00024,new_in_2021,UCSF-PDGM
BraTS2021_00033,BraTS-GLI-00033,new_in_2021,UCSF-PDGM
BraTS2021_00036,BraTS-GLI-00036,new_in_2021,UCSF-PDGM
BraTS2021_00043,BraTS-GLI-00043,new_in_2021,UCSF-PDGM
BraTS2021_00045,BraTS-GLI-00045,new_in_2021,UCSF-PDGM
BraTS2021_00046,BraTS-GLI-00046,new_in_2021,UCSF-PDGM
BraTS2021_00052,BraTS-GLI-00052,new_in_2021,UCSF-PDGM
BraTS2021_00053,BraTS-GLI-00053,new_in_2021,UCSF-PDGM
BraTS2021_00059,BraTS-GLI-00059,new_in_2021,UCSF-PDGM
BraTS2021_00063,BraTS-GLI-00063,new_in_2021,UCSF-PDGM
BraTS2021_00064,BraTS-GLI-00064,new_in_2021,UCSF-PDGM
BraTS2021_00066,BraTS-GLI-00066,new_in_2021,UCSF-PDGM
BraTS2021_00071,BraTS-GLI-00071,new_in_2021,UCSF-PDGM
BraTS2021_00077,BraTS-GLI-00077,new_in_2021,UCSF-PDGM
BraTS2021_00078,BraTS-GLI-00078,new_in_2021,UCSF-PDGM
BraTS2021_00081,BraTS-GLI-00081,new_in_2021,UCSF-PDGM
BraTS2021_00084,BraTS-GLI-00084,new_in_2021,UCSF-PDGM
BraTS2021_00087,BraTS-GLI-00087,new_in_2021,UCSF-PDGM
BraTS2021_00088,BraTS-GLI-00088,new_in_2021,UCSF-PDGM
BraTS2021_00095,BraTS-GLI-00095,new_in_2021,UCSF-PDGM
BraTS2021_00096,BraTS-GLI-00096,new_in_2021,UCSF-PDGM
BraTS2021_00097,BraTS-GLI-00097,new_in_2021,UCSF-PDGM
BraTS2021_00103,BraTS-GLI-00103,new_in_2021,UCSF-PDGM
BraTS2021_00118,BraTS-GLI-00118,new_in_2021,Collection3
BraTS2021_00126,BraTS-GLI-00126,new_in_2021,Collection3
BraTS2021_00157,BraTS-GLI-00157,new_in_2021,UPENN-GBM
BraTS2021_00167,BraTS-GLI-00167,new_in_2021,UPENN-GBM
BraTS2021_00170,BraTS-GLI-00170,new_in_2021,UPENN-GBM
BraTS2021_00171,BraTS-GLI-00171,new_in_2021,UPENN-GBM
BraTS2021_00186,BraTS-GLI-00186,new_in_2021,UPENN-GBM
BraTS2021_00192,BraTS-GLI-00192,new_in_2021,UPENN-GBM
BraTS2021_00199,BraTS-GLI-00199,new_in_2021,UPENN-GBM
BraTS2021_00201,BraTS-GLI-00201,new_in_2021,UPENN-GBM
BraTS2021_00203,BraTS-GLI-00203,new_in_2021,UPENN-GBM
BraTS2021_00206,BraTS-GLI-00206,new_in_2021,UPENN-GBM
BraTS2021_00210,BraTS-GLI-00210,new_in_2021,UPENN-GBM
BraTS2021_00212,BraTS-GLI-00212,new_in_2021,UPENN-GBM
BraTS2021_00217,BraTS-GLI-00217,new_in_2021,UPENN-GBM
BraTS2021_00221,BraTS-GLI-00221,new_in_2021,UPENN-GBM
BraTS2021_00222,BraTS-GLI-00222,new_in_2021,UPENN-GBM
BraTS2021_00233,BraTS-GLI-00233,new_in_2021,UPENN-GBM
BraTS2021_00235,BraTS-GLI-00235,new_in_2021,UPENN-GBM
BraTS2021_00238,BraTS-GLI-00238,new_in_2021,UPENN-GBM
BraTS2021_00242,BraTS-GLI-00242,new_in_2021,UPENN-GBM
BraTS2021_00251,BraTS-GLI-00251,new_in_2021,UPENN-GBM
BraTS2021_00261,BraTS-GLI-00261,new_in_2021,UPENN-GBM
BraTS2021_00262,BraTS-GLI-00262,new_in_2021,UPENN-GBM
BraTS2021_00263,BraTS-GLI-00263,new_in_2021,UPENN-GBM
BraTS2021_00267,BraTS-GLI-00267,new_in_2021,UPENN-GBM
BraTS2021_00270,BraTS-GLI-00270,new_in_2021,UPENN-GBM
BraTS2021_00286,BraTS-GLI-00286,new_in_2021,UPENN-GBM
BraTS2021_00288,BraTS-GLI-00288,new_in_2021,UPENN-GBM
BraTS2021_00289,BraTS-GLI-00289,new_in_2021,UPENN-GBM
BraTS2021_00291,BraTS-GLI-00291,new_in_2021,UPENN-GBM
BraTS2021_00297,BraTS-GLI-00297,new_in_2021,UPENN-GBM
BraTS2021_00303,BraTS-GLI-00303,new_in_2021,UPENN-GBM
BraTS2021_00305,BraTS-GLI-00305,new_in_2021,UPENN-GBM
BraTS2021_00312,BraTS-GLI-00312,new_in_2021,UPENN-GBM
BraTS2021_00316,BraTS-GLI-00316,new_in_2021,UPENN-GBM
BraTS2021_00317,BraTS-GLI-00317,new_in_2021,UPENN-GBM
BraTS2021_00332,BraTS-GLI-00332,new_in_2021,UPENN-GBM
BraTS2021_00344,BraTS-GLI-00344,new_in_2021,UPENN-GBM
BraTS2021_00346,BraTS-GLI-00346,new_in_2021,UPENN-GBM
BraTS2021_00349,BraTS-GLI-00349,new_in_2021,UPENN-GBM
BraTS2021_00350,BraTS-GLI-00350,new_in_2021,UPENN-GBM
BraTS2021_00351,BraTS-GLI-00351,new_in_2021,UPENN-GBM
BraTS2021_00353,BraTS-GLI-00353,new_in_2021,UPENN-GBM
BraTS2021_00366,BraTS-GLI-00366,new_in_2021,UPENN-GBM
BraTS2021_00370,BraTS-GLI-00370,new_in_2021,UPENN-GBM
BraTS2021_00376,BraTS-GLI-00376,new_in_2021,UPENN-GBM
BraTS2021_00380,BraTS-GLI-00380,new_in_2021,UPENN-GBM
BraTS2021_00386,BraTS-GLI-00386,new_in_2021,UPENN-GBM
BraTS2021_00390,BraTS-GLI-00390,new_in_2021,UPENN-GBM
BraTS2021_00395,BraTS-GLI-00395,new_in_2021,UPENN-GBM
BraTS2021_00401,BraTS-GLI-00401,new_in_2021,UPENN-GBM
BraTS2021_00405,BraTS-GLI-00405,new_in_2021,UPENN-GBM
BraTS2021_00409,BraTS-GLI-00409,new_in_2021,UPENN-GBM
BraTS2021_00413,BraTS-GLI-00413,new_in_2021,UPENN-GBM
BraTS2021_00414,BraTS-GLI-00414,new_in_2021,UPENN-GBM
BraTS2021_00418,BraTS-GLI-00418,new_in_2021,UPENN-GBM
BraTS2021_00421,BraTS-GLI-00421,new_in_2021,UPENN-GBM
BraTS2021_00426,BraTS-GLI-00426,new_in_2021,UPENN-GBM
BraTS2021_00429,BraTS-GLI-00429,new_in_2021,UPENN-GBM
BraTS2021_00433,BraTS-GLI-00433,new_in_2021,UPENN-GBM
BraTS2021_00436,BraTS-GLI-00436,new_in_2021,UPENN-GBM
BraTS2021_00440,BraTS-GLI-00440,new_in_2021,UPENN-GBM
BraTS2021_00442,BraTS-GLI-00442,new_in_2021,CPTAC-GBM
BraTS2021_00444,BraTS-GLI-00444,new_in_2021,CPTAC-GBM
BraTS2021_00445,BraTS-GLI-00445,new_in_2021,CPTAC-GBM
BraTS2021_00446,BraTS-GLI-00446,new_in_2021,CPTAC-GBM
BraTS2021_00448,BraTS-GLI-00448,new_in_2021,CPTAC-GBM
BraTS2021_00449,BraTS-GLI-00449,new_in_2021,CPTAC-GBM
BraTS2021_00456,BraTS-GLI-00456,new_in_2021,CPTAC-GBM
BraTS2021_00457,BraTS-GLI-00457,new_in_2021,CPTAC-GBM
BraTS2021_00466,BraTS-GLI-00466,new_in_2021,UCSF-PDGM
BraTS2021_00470,BraTS-GLI-00470,new_in_2021,UCSF-PDGM
BraTS2021_00477,BraTS-GLI-00477,new_in_2021,UCSF-PDGM
BraTS2021_00478,BraTS-GLI-00478,new_in_2021,UCSF-PDGM
BraTS2021_00483,BraTS-GLI-00483,new_in_2021,UCSF-PDGM
BraTS2021_00485,BraTS-GLI-00485,new_in_2021,UCSF-PDGM
BraTS2021_00491,BraTS-GLI-00491,new_in_2021,UCSF-PDGM
BraTS2021_00494,BraTS-GLI-00494,new_in_2021,UCSF-PDGM
BraTS2021_00495,BraTS-GLI-00495,new_in_2021,UCSF-PDGM
BraTS2021_00505,BraTS-GLI-00505,new_in_2021,UCSF-PDGM
BraTS2021_00511,BraTS-GLI-00511,new_in_2021,UCSF-PDGM
BraTS2021_00512,BraTS-GLI-00512,new_in_2021,UCSF-PDGM
BraTS2021_00513,BraTS-GLI-00513,new_in_2021,UCSF-PDGM
BraTS2021_00514,BraTS-GLI-00514,new_in_2021,UCSF-PDGM
BraTS2021_00516,BraTS-GLI-00516,new_in_2021,UCSF-PDGM
BraTS2021_00518,BraTS-GLI-00518,new_in_2021,UCSF-PDGM
BraTS2021_00519,BraTS-GLI-00519,new_in_2021,UCSF-PDGM
BraTS2021_00520,BraTS-GLI-00520,new_in_2021,UCSF-PDGM
BraTS2021_00523,BraTS-GLI-00523,new_in_2021,UCSF-PDGM
BraTS2021_00526,BraTS-GLI-00526,new_in_2021,UCSF-PDGM
BraTS2021_00528,BraTS-GLI-00528,new_in_2021,UCSF-PDGM
BraTS2021_00538,BraTS-GLI-00538,new_in_2021,UCSF-PDGM
BraTS2021_00542,BraTS-GLI-00542,new_in_2021,UCSF-PDGM
BraTS2021_00545,BraTS-GLI-00545,new_in_2021,UCSF-PDGM
BraTS2021_00554,BraTS-GLI-00554,new_in_2021,UCSF-PDGM
BraTS2021_00556,BraTS-GLI-00556,new_in_2021,UCSF-PDGM
BraTS2021_00559,BraTS-GLI-00559,new_in_2021,UCSF-PDGM
BraTS2021_00565,BraTS-GLI-00565,new_in_2021,Collection 5
BraTS2021_00601,BraTS-GLI-00601,new_in_2021,UCSF-PDGM
BraTS2021_00605,BraTS-GLI-00605,new_in_2021,UCSF-PDGM
BraTS2021_00607,BraTS-GLI-00607,new_in_2021,UCSF-PDGM
BraTS2021_00608,BraTS-GLI-00608,new_in_2021,UCSF-PDGM
BraTS2021_00615,BraTS-GLI-00615,new_in_2021,UCSF-PDGM
BraTS2021_00616,BraTS-GLI-00616,new_in_2021,UCSF-PDGM
BraTS2021_00618,BraTS-GLI-00618,new_in_2021,UCSF-PDGM
BraTS2021_00619,BraTS-GLI-00619,new_in_2021,UCSF-PDGM
BraTS2021_00621,BraTS-GLI-00621,new_in_2021,UCSF-PDGM
BraTS2021_00624,BraTS-GLI-00624,new_in_2021,UCSF-PDGM
BraTS2021_00628,BraTS-GLI-00628,new_in_2021,UCSF-PDGM
BraTS2021_00630,BraTS-GLI-00630,new_in_2021,UCSF-PDGM
BraTS2021_00638,BraTS-GLI-00638,new_in_2021,UCSF-PDGM
BraTS2021_00640,BraTS-GLI-00640,new_in_2021,UCSF-PDGM
BraTS2021_00645,BraTS-GLI-00645,new_in_2021,UCSF-PDGM
BraTS2021_00646,BraTS-GLI-00646,new_in_2021,UCSF-PDGM
BraTS2021_00650,BraTS-GLI-00650,new_in_2021,UCSF-PDGM
BraTS2021_00652,BraTS-GLI-00652,new_in_2021,UCSF-PDGM
BraTS2021_00657,BraTS-GLI-00657,new_in_2021,UCSF-PDGM
BraTS2021_00658,BraTS-GLI-00658,new_in_2021,UCSF-PDGM
BraTS2021_00659,BraTS-GLI-00659,new_in_2021,UCSF-PDGM
BraTS2021_00663,BraTS-GLI-00663,new_in_2021,UCSF-PDGM
BraTS2021_00667,BraTS-GLI-00667,new_in_2021,UCSF-PDGM
BraTS2021_00668,BraTS-GLI-00668,new_in_2021,UCSF-PDGM
BraTS2021_00674,BraTS-GLI-00674,new_in_2021,UCSF-PDGM
BraTS2021_00677,BraTS-GLI-00677,new_in_2021,UCSF-PDGM
BraTS2021_00679,BraTS-GLI-00679,new_in_2021,UCSF-PDGM
BraTS2021_00680,BraTS-GLI-00680,new_in_2021,UCSF-PDGM
BraTS2021_00682,BraTS-GLI-00682,new_in_2021,UCSF-PDGM
BraTS2021_00688,BraTS-GLI-00688,new_in_2021,UCSF-PDGM
BraTS2021_00689,BraTS-GLI-00689,new_in_2021,UCSF-PDGM
BraTS2021_00690,BraTS-GLI-00690,new_in_2021,UCSF-PDGM
BraTS2021_00692,BraTS-GLI-00692,new_in_2021,UCSF-PDGM
BraTS2021_00704,BraTS-GLI-00704,new_in_2021,UCSF-PDGM
BraTS2021_00706,BraTS-GLI-00706,new_in_2021,UCSF-PDGM
BraTS2021_00707,BraTS-GLI-00707,new_in_2021,UCSF-PDGM
BraTS2021_00716,BraTS-GLI-00716,new_in_2021,UCSF-PDGM
BraTS2021_00718,BraTS-GLI-00718,new_in_2021,UCSF-PDGM
BraTS2021_00723,BraTS-GLI-00723,new_in_2021,UCSF-PDGM
BraTS2021_00729,BraTS-GLI-00729,new_in_2021,UCSF-PDGM
BraTS2021_00732,BraTS-GLI-00732,new_in_2021,UCSF-PDGM
BraTS2021_00734,BraTS-GLI-00734,new_in_2021,UCSF-PDGM
BraTS2021_00736,BraTS-GLI-00736,new_in_2021,UCSF-PDGM
BraTS2021_00744,BraTS-GLI-00744,new_in_2021,UCSF-PDGM
BraTS2021_00750,BraTS-GLI-00750,new_in_2021,UCSF-PDGM
BraTS2021_00753,BraTS-GLI-00753,new_in_2021,UCSF-PDGM
BraTS2021_00756,BraTS-GLI-00756,new_in_2021,UCSF-PDGM
BraTS2021_00758,BraTS-GLI-00758,new_in_2021,UCSF-PDGM
BraTS2021_00768,BraTS-GLI-00768,new_in_2021,UCSF-PDGM
BraTS2021_00772,BraTS-GLI-00772,new_in_2021,UCSF-PDGM
BraTS2021_00773,BraTS-GLI-00773,new_in_2021,UCSF-PDGM
BraTS2021_00774,BraTS-GLI-00774,new_in_2021,UCSF-PDGM
BraTS2021_00775,BraTS-GLI-00775,new_in_2021,UCSF-PDGM
BraTS2021_00777,BraTS-GLI-00777,new_in_2021,UCSF-PDGM
BraTS2021_00778,BraTS-GLI-00778,new_in_2021,UCSF-PDGM
BraTS2021_00782,BraTS-GLI-00782,new_in_2021,Collection1
BraTS2021_00787,BraTS-GLI-00787,new_in_2021,Collection1
BraTS2021_00788,BraTS-GLI-00788,new_in_2021,Collection1
BraTS2021_00793,BraTS-GLI-00793,new_in_2021,Collection1
BraTS2021_00799,BraTS-GLI-00799,new_in_2021,Collection1
BraTS2021_00801,BraTS-GLI-00801,new_in_2021,Collection1
BraTS2021_00804,BraTS-GLI-00804,new_in_2021,Collection1
BraTS2021_00805,BraTS-GLI-00805,new_in_2021,Collection1
BraTS2021_00806,BraTS-GLI-00806,new_in_2021,Collection1
BraTS2021_00807,BraTS-GLI-00807,new_in_2021,Collection1
BraTS2021_00808,BraTS-GLI-00808,new_in_2021,Collection1
BraTS2021_00810,BraTS-GLI-00810,new_in_2021,Collection1
BraTS2021_00816,BraTS-GLI-00816,new_in_2021,Collection1
BraTS2021_00824,BraTS-GLI-00824,new_in_2021,Collection1
BraTS2021_00828,BraTS-GLI-00828,new_in_2021,Collection1
BraTS2021_00830,BraTS-GLI-00830,new_in_2021,Collection1
BraTS2021_00836,BraTS-GLI-00836,new_in_2021,UPENN-GBM
BraTS2021_00837,BraTS-GLI-00837,new_in_2021,UPENN-GBM
BraTS2021_00839,BraTS-GLI-00839,new_in_2021,UPENN-GBM
BraTS2021_01004,BraTS-GLI-01004,new_in_2021,UPENN-GBM
BraTS2021_01011,BraTS-GLI-01011,new_in_2021,CPTAC-GBM
BraTS2021_01018,BraTS-GLI-01018,new_in_2021,CPTAC-GBM
BraTS2021_01019,BraTS-GLI-01019,new_in_2021,CPTAC-GBM
BraTS2021_01020,BraTS-GLI-01020,new_in_2021,CPTAC-GBM
BraTS2021_01021,BraTS-GLI-01021,new_in_2021,CPTAC-GBM
BraTS2021_01023,BraTS-GLI-01023,new_in_2021,CPTAC-GBM
BraTS2021_01026,BraTS-GLI-01026,new_in_2021,CPTAC-GBM
BraTS2021_01029,BraTS-GLI-01029,new_in_2021,Collection3
BraTS2021_01037,BraTS-GLI-01037,new_in_2021,UPENN-GBM
BraTS2021_01038,BraTS-GLI-01038,new_in_2021,UPENN-GBM
BraTS2021_01041,BraTS-GLI-01041,new_in_2021,UPENN-GBM
BraTS2021_01044,BraTS-GLI-01044,new_in_2021,UPENN-GBM
BraTS2021_01047,BraTS-GLI-01047,new_in_2021,UPENN-GBM
BraTS2021_01053,BraTS-GLI-01053,new_in_2021,UPENN-GBM
BraTS2021_01054,BraTS-GLI-01054,new_in_2021,UPENN-GBM
BraTS2021_01055,BraTS-GLI-01055,new_in_2021,UPENN-GBM
BraTS2021_01056,BraTS-GLI-01056,new_in_2021,UPENN-GBM
BraTS2021_01060,BraTS-GLI-01060,new_in_2021,UPENN-GBM
BraTS2021_01065,BraTS-GLI-01065,new_in_2021,UPENN-GBM
BraTS2021_01067,BraTS-GLI-01067,new_in_2021,UPENN-GBM
BraTS2021_01068,BraTS-GLI-01068,new_in_2021,UPENN-GBM
BraTS2021_01069,BraTS-GLI-01069,new_in_2021,UPENN-GBM
BraTS2021_01074,BraTS-GLI-01074,new_in_2021,UPENN-GBM
BraTS2021_01075,BraTS-GLI-01075,new_in_2021,UPENN-GBM
BraTS2021_01078,BraTS-GLI-01078,new_in_2021,UPENN-GBM
BraTS2021_01079,BraTS-GLI-01079,new_in_2021,UPENN-GBM
BraTS2021_01082,BraTS-GLI-01082,new_in_2021,UPENN-GBM
BraTS2021_01083,BraTS-GLI-01083,new_in_2021,UPENN-GBM
BraTS2021_01085,BraTS-GLI-01085,new_in_2021,UPENN-GBM
BraTS2021_01086,BraTS-GLI-01086,new_in_2021,UPENN-GBM
BraTS2021_01091,BraTS-GLI-01091,new_in_2021,UPENN-GBM
BraTS2021_01094,BraTS-GLI-01094,new_in_2021,UPENN-GBM
BraTS2021_01098,BraTS-GLI-01098,new_in_2021,UPENN-GBM
BraTS2021_01099,BraTS-GLI-01099,new_in_2021,UPENN-GBM
BraTS2021_01101,BraTS-GLI-01101,new_in_2021,UPENN-GBM
BraTS2021_01103,BraTS-GLI-01103,new_in_2021,UPENN-GBM
BraTS2021_01104,BraTS-GLI-01104,new_in_2021,UPENN-GBM
BraTS2021_01105,BraTS-GLI-01105,new_in_2021,UPENN-GBM
BraTS2021_01109,BraTS-GLI-01109,new_in_2021,UPENN-GBM
BraTS2021_01110,BraTS-GLI-01110,new_in_2021,UPENN-GBM
BraTS2021_01111,BraTS-GLI-01111,new_in_2021,UPENN-GBM
BraTS2021_01114,BraTS-GLI-01114,new_in_2021,UPENN-GBM
BraTS2021_01116,BraTS-GLI-01116,new_in_2021,UPENN-GBM
BraTS2021_01117,BraTS-GLI-01117,new_in_2021,UPENN-GBM
BraTS2021_01118,BraTS-GLI-01118,new_in_2021,UPENN-GBM
BraTS2021_01119,BraTS-GLI-01119,new_in_2021,UPENN-GBM
BraTS2021_01120,BraTS-GLI-01120,new_in_2021,UPENN-GBM
BraTS2021_01121,BraTS-GLI-01121,new_in_2021,UPENN-GBM
BraTS2021_01124,BraTS-GLI-01124,new_in_2021,UPENN-GBM
BraTS2021_01125,BraTS-GLI-01125,new_in_2021,UPENN-GBM
BraTS2021_01128,BraTS-GLI-01128,new_in_2021,UPENN-GBM
BraTS2021_01129,BraTS-GLI-01129,new_in_2021,UPENN-GBM
BraTS2021_01133,BraTS-GLI-01133,new_in_2021,UPENN-GBM
BraTS2021_01134,BraTS-GLI-01134,new_in_2021,UPENN-GBM
BraTS2021_01135,BraTS-GLI-01135,new_in_2021,UPENN-GBM
BraTS2021_01149,BraTS-GLI-01149,new_in_2021,Collection 7
BraTS2021_01150,BraTS-GLI-01150,new_in_2021,Collection 7
BraTS2021_01152,BraTS-GLI-01152,new_in_2021,Collection 5
BraTS2021_01153,BraTS-GLI-01153,new_in_2021,UCSF-PDGM
BraTS2021_01155,BraTS-GLI-01155,new_in_2021,UCSF-PDGM
BraTS2021_01156,BraTS-GLI-01156,new_in_2021,UCSF-PDGM
BraTS2021_01158,BraTS-GLI-01158,new_in_2021,UCSF-PDGM
BraTS2021_01163,BraTS-GLI-01163,new_in_2021,ACRIN-FMISO-Brain (ACRIN 6684)
BraTS2021_01165,BraTS-GLI-01165,new_in_2021,ACRIN-FMISO-Brain (ACRIN 6684)
BraTS2021_01167,BraTS-GLI-01167,new_in_2021,Collection 5
BraTS2021_01169,BraTS-GLI-01169,new_in_2021,Collection 5
BraTS2021_01171,BraTS-GLI-01171,new_in_2021,Collection 5
BraTS2021_01174,BraTS-GLI-01174,new_in_2021,Collection 5
BraTS2021_01178,BraTS-GLI-01178,new_in_2021,Collection 5
BraTS2021_01179,BraTS-GLI-01179,new_in_2021,Collection 5
BraTS2021_01181,BraTS-GLI-01181,new_in_2021,Collection 5
BraTS2021_01185,BraTS-GLI-01185,new_in_2021,Collection 5
BraTS2021_01187,BraTS-GLI-01187,new_in_2021,Collection 5
BraTS2021_01189,BraTS-GLI-01189,new_in_2021,Collection 5
BraTS2021_01191,BraTS-GLI-01191,new_in_2021,Collection 5
BraTS2021_01193,BraTS-GLI-01193,new_in_2021,Collection 5
BraTS2021_01196,BraTS-GLI-01196,new_in_2021,Collection 5
BraTS2021_01199,BraTS-GLI-01199,new_in_2021,Collection 5
BraTS2021_01201,BraTS-GLI-01201,new_in_2021,Collection 5
BraTS2021_01294,BraTS-GLI-01294,new_in_2021,UPENN-GBM
BraTS2021_01295,BraTS-GLI-01295,new_in_2021,UPENN-GBM
BraTS2021_01301,BraTS-GLI-01301,new_in_2021,UPENN-GBM
BraTS2021_01306,BraTS-GLI-01306,new_in_2021,UPENN-GBM_Additional
BraTS2021_01307,BraTS-GLI-01307,new_in_2021,UPENN-GBM_Additional
BraTS2021_01308,BraTS-GLI-01308,new_in_2021,UPENN-GBM_Additional
BraTS2021_01309,BraTS-GLI-01309,new_in_2021,UPENN-GBM_Additional
BraTS2021_01310,BraTS-GLI-01310,new_in_2021,UPENN-GBM_Additional
BraTS2021_01314,BraTS-GLI-01314,new_in_2021,UPENN-GBM_Additional
BraTS2021_01315,BraTS-GLI-01315,new_in_2021,UPENN-GBM_Additional
BraTS2021_01316,BraTS-GLI-01316,new_in_2021,UPENN-GBM_Additional
BraTS2021_01317,BraTS-GLI-01317,new_in_2021,UPENN-GBM_Additional
BraTS2021_01318,BraTS-GLI-01318,new_in_2021,UPENN-GBM_Additional
BraTS2021_01319,BraTS-GLI-01319,new_in_2021,UPENN-GBM_Additional
BraTS2021_01322,BraTS-GLI-01322,new_in_2021,UPENN-GBM_Additional
BraTS2021_01323,BraTS-GLI-01323,new_in_2021,UPENN-GBM_Additional
BraTS2021_01325,BraTS-GLI-01325,new_in_2021,UPENN-GBM_Additional
BraTS2021_01328,BraTS-GLI-01328,new_in_2021,UPENN-GBM_Additional
BraTS2021_01332,BraTS-GLI-01332,new_in_2021,UPENN-GBM_Additional
BraTS2021_01335,BraTS-GLI-01335,new_in_2021,UPENN-GBM_Additional
BraTS2021_01336,BraTS-GLI-01336,new_in_2021,UPENN-GBM_Additional
BraTS2021_01337,BraTS-GLI-01337,new_in_2021,UPENN-GBM_Additional
BraTS2021_01340,BraTS-GLI-01340,new_in_2021,UPENN-GBM_Additional
BraTS2021_01343,BraTS-GLI-01343,new_in_2021,UPENN-GBM_Additional
BraTS2021_01344,BraTS-GLI-01344,new_in_2021,UPENN-GBM_Additional
BraTS2021_01347,BraTS-GLI-01347,new_in_2021,UPENN-GBM_Additional
BraTS2021_01352,BraTS-GLI-01352,new_in_2021,UPENN-GBM_Additional
BraTS2021_01354,BraTS-GLI-01354,new_in_2021,UPENN-GBM_Additional
BraTS2021_01355,BraTS-GLI-01355,new_in_2021,UPENN-GBM_Additional
BraTS2021_01357,BraTS-GLI-01357,new_in_2021,UPENN-GBM_Additional
BraTS2021_01358,BraTS-GLI-01358,new_in_2021,UPENN-GBM_Additional
BraTS2021_01359,BraTS-GLI-01359,new_in_2021,UPENN-GBM_Additional
BraTS2021_01361,BraTS-GLI-01361,new_in_2021,UPENN-GBM_Additional
BraTS2021_01364,BraTS-GLI-01364,new_in_2021,UPENN-GBM_Additional
BraTS2021_01365,BraTS-GLI-01365,new_in_2021,UPENN-GBM_Additional
BraTS2021_01366,BraTS-GLI-01366,new_in_2021,UPENN-GBM_Additional
BraTS2021_01368,BraTS-GLI-01368,new_in_2021,UPENN-GBM_Additional
BraTS2021_01369,BraTS-GLI-01369,new_in_2021,UPENN-GBM_Additional
BraTS2021_01373,BraTS-GLI-01373,new_in_2021,UPENN-GBM_Additional
BraTS2021_01374,BraTS-GLI-01374,new_in_2021,UPENN-GBM_Additional
BraTS2021_01375,BraTS-GLI-01375,new_in_2021,UPENN-GBM_Additional
BraTS2021_01376,BraTS-GLI-01376,new_in_2021,UPENN-GBM_Additional
BraTS2021_01377,BraTS-GLI-01377,new_in_2021,UPENN-GBM_Additional
BraTS2021_01378,BraTS-GLI-01378,new_in_2021,UPENN-GBM_Additional
BraTS2021_01380,BraTS-GLI-01380,new_in_2021,UPENN-GBM_Additional
BraTS2021_01382,BraTS-GLI-01382,new_in_2021,UPENN-GBM_Additional
BraTS2021_01384,BraTS-GLI-01384,new_in_2021,UPENN-GBM_Additional
BraTS2021_01385,BraTS-GLI-01385,new_in_2021,UPENN-GBM_Additional
BraTS2021_01386,BraTS-GLI-01386,new_in_2021,UPENN-GBM_Additional
BraTS2021_01388,BraTS-GLI-01388,new_in_2021,UPENN-GBM_Additional
BraTS2021_01389,BraTS-GLI-01389,new_in_2021,UPENN-GBM_Additional
BraTS2021_01391,BraTS-GLI-01391,new_in_2021,UPENN-GBM_Additional
BraTS2021_01395,BraTS-GLI-01395,new_in_2021,UPENN-GBM_Additional
BraTS2021_01401,BraTS-GLI-01401,new_in_2021,UPENN-GBM_Additional
BraTS2021_01403,BraTS-GLI-01403,new_in_2021,UPENN-GBM_Additional
BraTS2021_01405,BraTS-GLI-01405,new_in_2021,UPENN-GBM_Additional
BraTS2021_01406,BraTS-GLI-01406,new_in_2021,UPENN-GBM_Additional
BraTS2021_01407,BraTS-GLI-01407,new_in_2021,UPENN-GBM_Additional
BraTS2021_01409,BraTS-GLI-01409,new_in_2021,UPENN-GBM_Additional
BraTS2021_01410,BraTS-GLI-01410,new_in_2021,UPENN-GBM_Additional
BraTS2021_01538,BraTS-GLI-00097,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01539,BraTS-GLI-00087,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01541,BraTS-GLI-00021,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01544,BraTS-GLI-00016,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01547,BraTS-GLI-00088,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01548,BraTS-GLI-00024,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01550,BraTS-GLI-00059,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01552,BraTS-GLI-00036,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01554,BraTS-GLI-00095,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01555,BraTS-GLI-00084,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01557,BraTS-GLI-00045,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01558,BraTS-GLI-00017,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01562,BraTS-GLI-00022,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01564,BraTS-GLI-00096,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01565,BraTS-GLI-00053,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01566,BraTS-GLI-00014,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01570,BraTS-GLI-00511,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01576,BraTS-GLI-00491,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01578,BraTS-GLI-00559,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01581,BraTS-GLI-00483,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01583,BraTS-GLI-00518,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01584,BraTS-GLI-00556,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01585,BraTS-GLI-00545,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01586,BraTS-GLI-00520,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01589,BraTS-GLI-00478,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01591,BraTS-GLI-00485,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01595,BraTS-GLI-00495,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01596,BraTS-GLI-00514,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01597,BraTS-GLI-00494,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01598,BraTS-GLI-00477,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01603,BraTS-GLI-00734,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01605,BraTS-GLI-00768,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01607,BraTS-GLI-00692,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01609,BraTS-GLI-00682,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01611,BraTS-GLI-00772,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01613,BraTS-GLI-00680,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01615,BraTS-GLI-00732,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01618,BraTS-GLI-00756,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01619,BraTS-GLI-00689,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01621,BraTS-GLI-00777,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01622,BraTS-GLI-00729,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01623,BraTS-GLI-00736,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01625,BraTS-GLI-00774,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01626,BraTS-GLI-00775,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01628,BraTS-GLI-00753,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01631,BraTS-GLI-00750,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01639,BraTS-GLI-00608,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01641,BraTS-GLI-00674,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01645,BraTS-GLI-00607,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01647,BraTS-GLI-00619,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01648,BraTS-GLI-00646,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01651,BraTS-GLI-00645,new_in_2021,UCSF-PDGM_Additional
BraTS2021_01655,BraTS-GLI-00630,new_in_2021,UCSF-PDGM_Additional
"""
# ------------------------------------------------------------------------------

ENV_PYTHON = "/tmp/env311/bin/python"
BUNDLE = "/tmp/brats_mri_segmentation"
BUNDLE_COMMIT = "370f7f9d062745fbac445e7fe6d6616d35df04ec"   # v0.5.4
EXPECTED_WEIGHTS_SHA256 = "860ccb3f1c21c99d0410ad8a1ac4ef6b8fab60cec0a503b0ba42675741a750ae"

# ---- 0. Build the bundle's exact software, then re-run inside it -------------
# Same as Session 7 (docs/METHODS_NOTES.md 4.2): a Python 3.11 toolbox with
# MONAI 1.4.0, PyTorch 2.4.0, numpy 1.24.4, nibabel 5.2.1, pytorch-ignite 0.4.11.
if os.environ.get("BTV_INSIDE_ENV") != "1":
    def step(command):
        """Run one setup command, show its last lines, stop if it failed."""
        result = subprocess.run(command, capture_output=True, text=True)
        print("$", " ".join(command), "\n", (result.stdout + result.stderr)[-1500:])
        if result.returncode != 0:
            raise SystemExit("Setup step failed: " + " ".join(command))

    step([sys.executable, "-m", "pip", "install", "-q", "uv"])
    step(["uv", "venv", "/tmp/env311", "--python", "3.11"])
    step(["uv", "pip", "install", "--python", ENV_PYTHON, "torch==2.4.0",
          "--index-url", "https://download.pytorch.org/whl/cu121"])
    step(["uv", "pip", "install", "--python", ENV_PYTHON, "monai==1.4.0",
          "numpy==1.24.4", "nibabel==5.2.1", "pytorch-ignite==0.4.11"])
    from huggingface_hub import snapshot_download
    snapshot_download(repo_id="MONAI/brats_mri_segmentation", revision=BUNDLE_COMMIT,
                      local_dir=BUNDLE)
    this_file = globals().get("__file__") or sys.argv[0]
    result = subprocess.run([ENV_PYTHON, this_file], env=dict(os.environ, BTV_INSIDE_ENV="1"))
    raise SystemExit(result.returncode)

# ---- From here on, we are inside the Python 3.11 toolbox ---------------------
import csv
import glob
import hashlib
import io
import json
import shutil
import tarfile
import time

import nibabel
import numpy as np
import torch
import monai
from monai.inferers import SlidingWindowInferer
from monai.networks.nets import SegResNet
from monai.transforms import Compose, LoadImaged, NormalizeIntensityd

WORK = "/kaggle/working"
OUT = os.path.join(WORK, RUN_NAME)        # everything we keep goes in here
SCRATCH = "/tmp/btv_cases"                # unpacked scans; wiped after the run
os.makedirs(OUT, exist_ok=True)

# ---- 1. Check the pasted case list is the frozen one -------------------------
# The fingerprint is computed from the list's exact text. One changed character
# gives a completely different fingerprint.
actual = hashlib.sha256(CASE_LIST_CSV.encode("utf-8")).hexdigest()
if actual != CASE_LIST_SHA256:
    raise SystemExit(f"Case list fingerprint {actual} does not match the frozen one "
                     f"{CASE_LIST_SHA256}. Stopping: the list must not be edited.")
case_ids = [row["case_id"] for row in csv.DictReader(io.StringIO(CASE_LIST_CSV))]
print(f"{RUN_NAME}: {len(case_ids)} cases; case list fingerprint OK")

# ---- 2. Resume: which cases are already done? --------------------------------
# A case is done when its record file <case>_record.json exists, either in this
# run's folder or in an earlier run's output attached under /kaggle/input.
done = set()
for record_path in glob.glob(f"/kaggle/input/**/{RUN_NAME}/*_record.json", recursive=True):
    case_folder = os.path.dirname(record_path)
    case_id = os.path.basename(record_path)[:15]
    for path in glob.glob(os.path.join(case_folder, case_id + "_*")):
        shutil.copy(path, OUT)            # carry the earlier result forward
    done.add(case_id)
for record_path in glob.glob(os.path.join(OUT, "*_record.json")):
    done.add(os.path.basename(record_path)[:15])
to_run = [case_id for case_id in case_ids if case_id not in done]
print(f"Already done: {len(done)}; to run now: {len(to_run)}")

# ---- 3. Unpack the needed cases in ONE pass over the 13 GB archive -----------
archive_path = None
for folder, subfolders, files in os.walk("/kaggle/input"):
    if "BraTS2021_Training_Data.tar" in files:
        archive_path = os.path.join(folder, "BraTS2021_Training_Data.tar")
wanted = set(to_run)
start = time.time()
with tarfile.open(archive_path) as archive:
    for member in archive:
        name = os.path.basename(member.name)
        if member.isfile() and name[:15] in wanted:
            member.name = name
            archive.extract(member, os.path.join(SCRATCH, name[:15]), filter="data")
print(f"Unpacked {len(wanted)} cases in {time.time() - start:.0f} s")

# ---- 4. Load the model once ---------------------------------------------------
with open(BUNDLE + "/models/model.pt", "rb") as handle:
    weights_sha256 = hashlib.sha256(handle.read()).hexdigest()
if weights_sha256 != EXPECTED_WEIGHTS_SHA256:
    raise SystemExit("Model weights fingerprint changed: stopping.")
device = torch.device("cuda:0")
network = SegResNet(blocks_down=[1, 2, 2, 4], blocks_up=[1, 1, 1], init_filters=16,
                    in_channels=4, out_channels=3, dropout_prob=0.2).to(device)
checkpoint = torch.load(BUNDLE + "/models/model.pt", map_location=device)
if "model" in checkpoint:
    checkpoint = checkpoint["model"]
network.load_state_dict(checkpoint)
network.eval()
inferer = SlidingWindowInferer(roi_size=[240, 240, 160], sw_batch_size=1, overlap=0.5)
preprocess = Compose([LoadImaged(keys="image", image_only=False),
                      NormalizeIntensityd(keys="image", nonzero=True, channel_wise=True)])

CORRECT_ORDER = ["t1ce", "t1", "t2", "flair"]   # T1c, T1, T2, FLAIR (metadata.json)
WRONG_ORDER = ["flair", "t2", "t1", "t1ce"]     # reversed: the channel-swap test


def predict(case_id, order):
    """Run the model on one case with the scans stacked in the given order.

    Returns the 3 thresholded channels (TC, WT, ET) as a (3, x, y, z) uint8 grid,
    plus the time taken and the peak GPU memory. Same steps as inference.json.
    """
    files = [os.path.join(SCRATCH, case_id, f"{case_id}_{kind}.nii.gz") for kind in order]
    image = preprocess({"image": files})["image"]
    torch.cuda.reset_peak_memory_stats()
    torch.cuda.synchronize()
    began = time.time()
    with torch.no_grad(), torch.autocast("cuda"):
        raw_scores = inferer(image.unsqueeze(0).to(device), network)
    torch.cuda.synchronize()
    seconds = time.time() - began
    channels = (torch.sigmoid(raw_scores.float())[0].cpu().numpy() > 0.5).astype(np.uint8)
    return channels, seconds, torch.cuda.max_memory_allocated() / 1024**2


def save_prediction(channels, like_image, path_stem):
    """Save the 3 channels as a 4D file and as a 1/2/4 label map (bundle's rule:
    ET wins, then TC, then WT), with the input scan's position information."""
    header = like_image.header.copy()
    header.set_data_dtype(np.uint8)
    label_map = np.zeros(channels.shape[1:], dtype=np.uint8)
    label_map[channels[1] > 0] = 2
    label_map[channels[0] > 0] = 1
    label_map[channels[2] > 0] = 4
    nibabel.save(nibabel.Nifti1Image(label_map, like_image.affine, header),
                 path_stem + "_pred_labels.nii.gz")
    nibabel.save(nibabel.Nifti1Image(np.moveaxis(channels, 0, -1), like_image.affine, header),
                 path_stem + "_pred_channels_TC_WT_ET.nii.gz")


# ---- 5. Run every case that is not done yet ----------------------------------
for number, case_id in enumerate(to_run, start=1):
    record = {"case_id": case_id, "run_name": RUN_NAME}
    case_folder = os.path.join(SCRATCH, case_id)
    reference_path = os.path.join(case_folder, f"{case_id}_seg.nii.gz")

    # U14: label values of the reference outline.
    reference = np.asarray(nibabel.load(reference_path).dataobj)
    values, counts = np.unique(reference, return_counts=True)
    record["reference_label_counts"] = {int(v): int(c) for v, c in zip(values, counts)}
    record["reference_labels_ok"] = set(int(v) for v in values) <= {0, 1, 2, 4}

    t1ce_image = nibabel.load(os.path.join(case_folder, f"{case_id}_t1ce.nii.gz"))
    record["shape"] = list(t1ce_image.shape)
    record["orientation_codes"] = "".join(nibabel.aff2axcodes(t1ce_image.affine))

    channels, seconds, memory_mb = predict(case_id, CORRECT_ORDER)
    record["inference_seconds"] = round(seconds, 3)
    record["gpu_peak_memory_mb"] = round(memory_mb, 1)
    save_prediction(channels, t1ce_image, os.path.join(OUT, case_id))
    shutil.copy(reference_path, os.path.join(OUT, f"{case_id}_reference_seg.nii.gz"))

    if case_id in SWAP_TEST_CASES:
        swapped, _, _ = predict(case_id, WRONG_ORDER)
        save_prediction(swapped, t1ce_image, os.path.join(OUT, case_id + "_SWAPPED"))
        record["swap_test_order"] = WRONG_ORDER

    # The record file is written LAST: its presence means "this case is done".
    with open(os.path.join(OUT, f"{case_id}_record.json"), "w") as handle:
        json.dump(record, handle, indent=2)
    print(f"[{number}/{len(to_run)}] {case_id} done in {seconds:.2f} s, "
          f"labels ok: {record['reference_labels_ok']}")
    shutil.rmtree(case_folder)            # free scratch space

# ---- 6. Summary of the run ----------------------------------------------------
records = [json.load(open(path)) for path in sorted(glob.glob(os.path.join(OUT, "*_record.json")))]
summary = {
    "run_name": RUN_NAME, "case_list_sha256": CASE_LIST_SHA256,
    "cases_in_list": len(case_ids), "cases_with_records": len(records),
    "missing_cases": sorted(set(case_ids) - {r["case_id"] for r in records}),
    "cases_with_unexpected_labels": [r["case_id"] for r in records if not r["reference_labels_ok"]],
    "bundle_commit": BUNDLE_COMMIT, "weights_sha256": weights_sha256,
    "gpu_name": torch.cuda.get_device_name(0),
    "versions": {"python": sys.version.split()[0], "numpy": np.__version__,
                 "torch": torch.__version__, "monai": monai.__version__,
                 "nibabel": nibabel.__version__},
}
with open(os.path.join(OUT, "run_summary.json"), "w") as handle:
    json.dump(summary, handle, indent=2)
print(json.dumps(summary, indent=2))
