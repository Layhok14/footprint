# Footprints: Human Movement in Rural Mondulkiri, Cambodia

An exploratory data analysis project examining processed GPS movement tracks from Kaev Seima district, Mondulkiri, Cambodia (2018 rainy season and 2019 dry season). The project analyzes movement patterns across time of day, land-use categories, tracked IDs, and data quality.

Each row in the movement track files represents one processed movement segment, not a person, a full trip, or a raw GPS point. This dashboard describes recorded movement and data quality; it does not estimate disease risk.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) for Python environment and dependency management.

## Quick start

1. Clone the repository and sync dependencies:
   ```bash
   uv sync
   ```
2. Complete [Dataset setup](#dataset-setup) below (required once before running the notebooks or dashboard).
3. Run the [Streamlit dashboard](#running-the-streamlit-dashboard) or the [Jupyter notebooks](#running-the-jupyter-notebooks).

## Dataset setup

The full datasets are excluded from Git due to file size and must be downloaded once from cloud storage before running the notebooks or dashboard:

1. Create the `datasets/` directory if it does not exist:
   ```bash
   mkdir datasets
   ```
2. Download the dataset archive from [SharePoint](https://cadtedu-my.sharepoint.com/:f:/g/personal/layhok_leng_student_cadt_edu_kh/IgBHhhzjpMe-S55oqXV6-EG1Aefc9EBQSCIcFq4OhGsyh3M?e=SBrHaa).
3. Extract the archive into `datasets/`:
   ```bash
   unzip <downloaded-file>.zip -d datasets
   ```

After extraction, `datasets/` should contain the CSV track files (`GPStracks2018.csv`, `GPStracks2019-part1.csv`, `GPStracks2019-part2.csv`), `GPS_tests_AllEnvironments.csv`, the two follow-up questionnaire CSVs, and the `appendix/` folder.

## Running the Jupyter notebooks

All analysis notebooks live in [`notebooks/`](./notebooks) and resolve `datasets/` automatically whether launched from the repository root or from inside `notebooks/`:

- `notebooks/data_profiling.ipynb`: Initial profiling of the CSV files in `datasets/`.
- `notebooks/objective1.ipynb`: Objective 1 notebook stub.
- `notebooks/objective2.ipynb`: Land-use and spatial movement analysis.
- `notebooks/objective3.ipynb`: Participant profiles and exposure coverage analysis.
- `notebooks/objective4.ipynb`: Static GPS accuracy, tracking coverage, and questionnaire checks.

Run JupyterLab directly with `uv`:

```bash
uv run jupyter lab
```

Or activate the virtual environment first:

- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  jupyter lab
  ```
- **Windows (CMD):**
  ```bat
  .\.venv\Scripts\Activate.bat
  jupyter lab
  ```

## Running the Streamlit dashboard

The multipage dashboard lives in [`dashboard/`](./dashboard). From the repository root, run:

```bash
uv run streamlit run dashboard/app.py
```

Open the local URL printed by Streamlit (by default `http://localhost:8501`). If `datasets/` is missing or incomplete, the app displays setup instructions instead of failing.

### Dashboard pages

| Page | Focus |
|---|---|
| **Home** | Dataset background, 2018 vs. 2019 summary, overview totals, segment count charts, and key terms. |
| **Objective 1: Day and night mobility** | Segment counts, duration, distance, and speed compared between day and night across study years. |
| **Objective 2: Land-use map** | Spatial distribution of movement and comparisons of segment, hour, and distance shares across land-use categories (cells with fewer than five contributing tracked IDs are hidden on the map). |
| **Objective 3: Participant profiles** | Tracked ID distributions and how uneven recording time affects comparisons. |
| **Objective 4: Data quality** | Static GPS positional accuracy, recording coverage gaps, and follow-up questionnaire summaries. |

For Objective 2 details and verification steps, see [next_improvment_dashboard.md](./next_improvment_dashboard.md) and [notebooks/objective2.ipynb](./notebooks/objective2.ipynb).

## Repository conventions

- Use `uv` and the committed virtual environment. Do not modify dependency versions in [pyproject.toml](./pyproject.toml) to work around local environment issues.
- Keep one notebook per objective under `notebooks/` using lowercase naming (`objective1.ipynb` through `objective4.ipynb`).
- Clear notebook outputs before committing to keep Git diffs small and clean.
- Follow [design.md](./design.md) for dashboard palette, controls, axis labels, table formatting, and writing rules.
- Keep local, hidden, or sensitive files out of Git by listing them in `.gitignore`.
- Add all external citations to the [References](#references) section below.

## References

- **Dataset (Figshare):** [Metadata GPS follow-up, Mondulkiri, Cambodia (2018 to 2019)](https://figshare.com/articles/dataset/Metadata_GPS_follow-up_Mondulkiri_Cambodia_2018-2019/19538020/1)
- **Source paper (PLOS ONE):** [Pepey et al. (2022), PMC9106150](https://pmc.ncbi.nlm.nih.gov/articles/PMC9106150/)

## Further reading

- [Dataset description](./docs/datasets_description.md)
- [Dataset guides](./docs/datasets_guides.md)
- [Dashboard design guide](./design.md)
