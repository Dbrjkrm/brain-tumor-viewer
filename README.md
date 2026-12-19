# Brain Tumor Viewer

> **Research and education only. Not for diagnosis.** Nothing in this project is medical advice, and it must not be used to make decisions about any person's care.

<!--
  DRAFT (Session 28, Dec 19, 2026): this README was drafted by the AI assistant
  for Debraj Karmaker to rewrite in his own words. The results block is written
  by scripts/make_readme_results.py; every other number here is checked by
  scripts/check_site_numbers.py. Do not type a result by hand.
-->

A viewer for a small set of public, de-identified brain MRI cases. It shows a pretrained model's tumor outline next to the expert-approved reference outline, in slices and in 3D, with an honest report of how the model scored on held-out cases, including where it fails.

## Status

**The website is not online yet.** It runs only on the author's laptop. The demo scans will be published only after the licence questions in [docs/DATA_ACCESS.md](docs/DATA_ACCESS.md) are settled, so there is no public link yet.

Done so far: the frozen case lists, the evaluation on the locked test set, the viewer with its demo cases, and draft Results & Methods and About pages. Still to come: the main review, publishing the demo scans, and putting the site online (see [PLAN.md](PLAN.md)).

## What this is not

- It is not a diagnostic tool and has no clinical use. The model segments (outlines) tumor regions; it does not detect or diagnose anything.
- I did not train the model. It is a publicly available pretrained model, the MONAI `brats_mri_segmentation` bundle. This project checks which cases the model had not seen, evaluates it on them, and shows examples in a viewer.

## Results

<!-- results:start -->
A pretrained model (not trained by this project) scored on 399 held-out cases from 346 patients of a public dataset, against expert-approved reference outlines. Every case counts in every region. Generated from `results/summary.json` by `scripts/make_readme_results.py`.

| Region | Dice, median (IQR) | Dice, mean | HD95, median |
|---|---|---|---|
| Whole tumor | 0.941 (0.909–0.963) | 0.908 | 3.0 mm |
| Tumor core | 0.954 (0.907–0.970) | 0.892 | 2.2 mm |
| Enhancing tumor | 0.903 (0.835–0.933) | 0.854 | 1.4 mm |
<!-- results:end -->

Dice measures overlap (1 means the outlines match exactly); HD95 measures how far apart the outlines' edges are, in millimetres. Most cases score high and a few fail badly, which is why the median is shown beside the mean. The full table, two charts, two failure cases and the limitations are on the site's Results & Methods page (`site/results.html`).

## How the evaluation was done

1. **Cases the model had not seen.** The model was developed on the BraTS 2018 cases. Two independent records (the organisers' mapping table and TCIA's source table) were used to leave out every BraTS 2021 case that was in BraTS 2018 or another earlier BraTS year. Details: [docs/METHODS_NOTES.md](docs/METHODS_NOTES.md) sections 1–2.
2. **A frozen split by patient.** The remaining cases were split, by patient and with a fixed seed, into a locked test set and a development pool. The lists in `data_lists/` were committed before the model was run on any case and have not changed since.
3. **The scoring rules first.** [docs/METRIC_RULES.md](docs/METRIC_RULES.md) (Dice, HD95, empty regions, rounding) was written and approved before any locked-test result existed.
4. **Pipeline checks on cases the model had seen.** A small set of BraTS 2018 cases was used only to prove the wiring (file order, channel order, label rules); those scores may be optimistic and are never the result.
5. **One run on the locked test set.** The model ran on Kaggle's free GPUs (`kaggle/12_locked_test/`) with exactly the software versions it declares; its predictions were scored once on the laptop by this repository's tested code (`evaluation/metrics.py`, `scripts/score_run.py`); on a few cases the scores were cross-checked against MONAI's own functions.

To repeat the evaluation you need your own access to the data: a Kaggle account for the compute copy, and the data's terms in [docs/DATA_ACCESS.md](docs/DATA_ACCESS.md). No scans or predictions are in this repository.

## How to run the site on your own computer

You need Node.js and npm. From the project folder:

```powershell
npm --prefix site install
npm --prefix site run dev
```

Then open http://localhost:5173. The Results & Methods and About pages work as they are. The viewer page also needs the prepared demo-case files, which are read from `C:\BrainTumorData\web_dev` on the author's laptop and are not published yet, so on another computer the viewer cannot show any case.

## How to run the tests

```powershell
# The scoring code (Dice, HD95, empty-region rules), against answers worked out by hand.
.\.venv\Scripts\python.exe evaluation\test_metrics.py

# The website's colour, score and summary rules.
npm --prefix site test

# Every number written on the site and in this README, against results/ and data_lists/.
.\.venv\Scripts\python.exe scripts\check_site_numbers.py
```

The Python steps use the project's own virtual environment (`.venv`, `Python 3.12`) with pandas, numpy, scipy, nibabel, openpyxl and matplotlib.

## Where things are

- [PLAN.md](PLAN.md): the session-by-session plan and the session log.
- [PROJECT_BRIEF.md](PROJECT_BRIEF.md): the original brief.
- [docs/PROJECT_RULES.md](docs/PROJECT_RULES.md): the standing rules for the AI-assisted build sessions.
- [docs/METHODS_NOTES.md](docs/METHODS_NOTES.md): how the evaluation was done, step by step.
- [docs/METRIC_RULES.md](docs/METRIC_RULES.md): the scoring rules, fixed before the results.
- [docs/DATA_ACCESS.md](docs/DATA_ACCESS.md): licences, required citations and open questions about the data.
- `data_lists/`: the frozen case lists. `results/`: every result and check, as files. `site/`: the website. `scripts/`, `evaluation/`, `kaggle/`: the code.

## Data

This repository contains **no scan files**, no predictions and no pictures of brains. The scans and reference outlines come from the RSNA-ASNR-MICCAI BraTS 2021 dataset at The Cancer Imaging Archive (TCIA), under the CC BY 4.0 licence.

## Licences

- **Code:** the code in this repository is under the [MIT License](LICENSE). That licence covers the code only.
- **Scans and reference outlines:** CC BY 4.0, from TCIA. The website shows display copies: converted to 8-bit, with the brightest brain voxels clipped, and recompressed; the outlines are unchanged.
- **The model:** MONAI `brats_mri_segmentation`, Apache 2.0 licence.
- **The viewer library:** NiiVue, BSD-2-Clause licence.

## Attribution

<!-- citations:start -->
Data citation: Baid, U., Ghodasara, S., Mohan, S., Bilello, M., Calabrese, E., Colak, E., Farahani, K., Kalpathy-Cramer, J., Kitamura, F. C., Pati, S., Prevedello, L., Rudie, J., Sako, C., Shinohara, R., Bergquist, T., Chai, R., Eddy, J., Elliott, J., Reade, W., Schaffter, T., Yu, T., Zheng, J., Davatzikos, C., Mongan, J., Hess, C., Cha, S., Villanueva-Meyer, J., Freymann, J. B., Kirby, J. S., Wiestler, B., Crivellaro, P., Colen, R. R., Kotrotsou, A., Marcus, D., Milchenko, M., Nazeri, A., Fathallah-Shaykh, H., Wiest, R., Jakab, A., Weber, M-A., Mahajan, A., Menze, B., Flanders, A E., Bakas, S., (2023) RSNA-ASNR-MICCAI-BraTS-2021 Dataset. The Cancer Imaging Archive DOI: [10.7937/jc8x-9874](https://doi.org/10.7937/jc8x-9874)

The results shown here are in whole or part based upon data generated by the TCGA Research Network: http://cancergenome.nih.gov/.

Data used in this publication were obtained as part of the RSNA-ASNR-MICCAI Brain Tumor Segmentation (BraTS) Challenge project through Synapse ID (syn25829067).

The model was run on a copy of the training data uploaded to Kaggle: Schettler, D. (2021). BRaTS 2021 Task 1 Dataset (Version 1) [Data set]. Kaggle. https://www.kaggle.com/datasets/dschettler8845/brats-2021-task1. That copy was used only to run the model and compute the scores; the scans shown in the viewer are TCIA's own files.
<!-- citations:end -->

The three BraTS papers, the six dataset citations and each demo case's own source collection are listed in [docs/DATA_ACCESS.md](docs/DATA_ACCESS.md) section 3 and on the site's Results & Methods page.

## AI Assistance Disclosure

This project was built with AI coding assistants. They wrote the code, ran the commands and drafted the documentation, under written rules that Debraj approved ([docs/PROJECT_RULES.md](docs/PROJECT_RULES.md)). Debraj chose the project and its goals, made the key decisions (for example, approving the rule that picks the demo cases and the way scans are prepared for display), and checked every demo case by eye in 3D Slicer. The AI coding assistants are separate from the AI model whose outlines the viewer shows.

## Author

Debraj Karmaker, a first-year Life Sciences student. This is an independent personal project. It is not affiliated with or endorsed by any institution.
