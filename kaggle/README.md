# kaggle/: runs that happen on Kaggle's computers

**What this folder is for.** Each subfolder is one Kaggle run ("kernel"). The laptop has no GPU and only 8 GB of memory, so the model runs in the cloud on Kaggle. The AI assistant uploads and starts a run from the laptop with the official Kaggle command-line tool, then downloads what the run wrote.

**What is in each subfolder.**
- A Python script (`.py`): the code Kaggle runs, with plain-English comments.
- `kernel-metadata.json`: the settings for the run. JSON files cannot hold comments, so the fields are explained here:
  - `id`: the run's name on Kaggle, `debrajkarmaker/<slug>`. The slug must match the title, lower-cased with dashes.
  - `code_file`: which script to run. `kernel_type` `script` means a plain `.py` file, not a notebook.
  - `is_private` `true`: only Debraj's account can see it. Always true in this project.
  - `enable_gpu` and `machine_shape` `NvidiaTeslaT4`: switch on a GPU (Kaggle's "T4 ×2").
  - `enable_internet`: only `true` when the run must download something (the model bundle, or a Python package).
  - `dataset_sources`: the data attached to the run, here the Kaggle copy of BraTS 2021 (`docs/DATA_ACCESS.md` 8.4).

**Commands (run from the project folder).**

```powershell
.\.venv\Scripts\kaggle.exe kernels push -p kaggle\<folder>                 # upload and start the run
.\.venv\Scripts\kaggle.exe kernels status debrajkarmaker/<slug>             # is it running, finished or failed?
.\.venv\Scripts\kaggle.exe kernels output debrajkarmaker/<slug> -p <folder> # download what it wrote
```

**Where outputs go.** Anything that contains scan data, predictions or model weights is downloaded only to `C:\BrainTumorData`, never into this repo. Only code, number tables and text reports come into the repo.

Source for the commands and fields: the official Kaggle CLI docs (`docs/kernels.md`, `docs/kernels_metadata.md` at https://github.com/Kaggle/kaggle-cli), read Dec 18, 2026, for kaggle 2.2.5 (the latest release, Oct 22, 2026).
