# Slit snapping research materials

Videos, experimental data, FEM input models and code, parameter-study data, and postprocessing scripts associated with the slit-snapping study by Dijia Zhong, Jian Xiong, and Jaehyung Ju.

This private repository contains research materials only. Main, Supporting Information, standalone derivation documents, publication figure files and native ODB databases are retained locally and are not uploaded here.

## Downloads and navigation

- [Movies S1-S3: short titles and captions](Movies/README.md)
- [Release downloads](https://github.com/DJDeborah/slit-snapping-submission/releases/tag/research-materials-2026-11-30)
- [Figure-to-data-and-code crosswalk](Indexes/FIGURE_TO_DATA_AND_CODE.csv)
- [Complete file manifest and SHA-256](Indexes/FILES.csv)
- [Experiment mapping](Indexes/EXPERIMENT_TO_FIGURE.csv)
- [FEM completion/status record](Indexes/FEM_JOB_STATUS.csv)
- [Known data gaps and limitations](Indexes/KNOWN_GAPS_AND_RELEASE_NOTES.md)

## Deduplication and scope

Only one copy of each selected file content is stored, using SHA-256 for identity. Original duplicate names map to their canonical files in [DUPLICATE_FILE_MAP.csv](Indexes/DUPLICATE_FILE_MAP.csv). Older annotated/transformed video displays are omitted; the current S1-S3 movies and the underlying 17 original experimental recordings are retained. Additional archival experimental cohorts that do not support the final figures are omitted.

Download the required ZIPs and extract them in the repository root. Each archive is independently extractable. Source code is directly browsable in the category folders. If a legacy script needs an omitted duplicate filename, run `python restore_duplicate_paths.py` after extraction. This restores local copies without downloading the same content again. Historical external absolute paths may still need adjustment; the archive is not claimed to make every legacy script portable.

FEM inputs, model scripts and extracted result tables are included. ODB databases and bulky solver auxiliary files are omitted by the author's choice; the retained status table records the original solve coverage. The upload does not imply a new run of the full FEM or parameter campaign.

Movies have updated three-author covers. Their 2,340 decoded research frames after the covers match the original videos exactly.

## Release assets

- [02_Experimental_Data_Unique.zip](https://github.com/DJDeborah/slit-snapping-submission/releases/download/research-materials-2026-11-30/02_Experimental_Data_Unique.zip) - 12.5 MiB
- [03_Raw_and_Annotated_Videos_Unique.zip](https://github.com/DJDeborah/slit-snapping-submission/releases/download/research-materials-2026-11-30/03_Raw_and_Annotated_Videos_Unique.zip) - 184.6 MiB
- [04_FEM_Unique.zip](https://github.com/DJDeborah/slit-snapping-submission/releases/download/research-materials-2026-11-30/04_FEM_Unique.zip) - 1695.8 MiB
- [05_Models_and_Parametric_Code_Unique.zip](https://github.com/DJDeborah/slit-snapping-submission/releases/download/research-materials-2026-11-30/05_Models_and_Parametric_Code_Unique.zip) - 139.4 MiB
- [Movie_S1.mp4](https://github.com/DJDeborah/slit-snapping-submission/releases/download/research-materials-2026-11-30/Movie_S1.mp4) - 40.6 MiB
- [Movie_S2.mp4](https://github.com/DJDeborah/slit-snapping-submission/releases/download/research-materials-2026-11-30/Movie_S2.mp4) - 29.5 MiB
- [Movie_S3.mp4](https://github.com/DJDeborah/slit-snapping-submission/releases/download/research-materials-2026-11-30/Movie_S3.mp4) - 63.9 MiB
