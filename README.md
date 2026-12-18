# Project: Analyze the movement and association to exposure of diseases for ppl at the rural areas.

## Prerequsites:
- `uv`

## Quick Start:
After cloning this repo:
### 1. Create a virtual environment and sync dependancies:
    ```bash
    uv sync
    ```
### 2. Activate the environment (optional if you do 2nd way in step 3)[go-to-step3](#3-run-jupyterlab):
- Windows(CMD):
    ```bash
    .\.venv\Scripts\Activate.bat
    ```
- Mac/Linux:
    ```bash
    source .venv/bin/activate
    ```
### 3. Run jupyterlab
- **1st way**: if you already activate virtual environment:
    ```bash
      jupyter lab
    ```
- **2nd way**: if you don't want to activate virtual environment:
    ```bash
    uv run jupyter lab
    ```
## Dashboard (Streamlit)
The project dashboard is a multipage Streamlit app in [`dashboard/`](./dashboard).
It needs the datasets (see [Datasets setup](#datasets-setup-one-time) below).

1. Sync dependencies (adds Streamlit to the environment):
    ```bash
    uv sync
    ```
2. Run the app from the repository root:
    ```bash
    uv run streamlit run dashboard/app.py
    ```
3. Open the URL Streamlit prints (usually http://localhost:8501).

Pages:
- **Home** — project context and dataset inventory.
- **Objective 1** — day/night mobility.
- **Objective 2** — land use and spatial distribution.
- **Objective 3** — participant profiles.
- **Objective 4** — data quality and completeness.

On the Objective 2 page, study period and day/night filter all seven tabs.
Compare segment, hour and distance shares, then select a bar to focus the map.
Switch between bubbles and grid cells to explore recorded activity. The map
hides cells with fewer than five contributing year × ID pairs. Findings explains
coverage, participant differences and uncertainty in consecutive land-use labels.

See the [Objective 2 analysis and checks](next_improvment_dashboard.md) and
[reproducible notebook](src/objective2.ipynb).

If `datasets/` is missing or incomplete, the app shows the setup instructions instead of failing.

## Important Guides
- If possible, use `uv` as package manager. It makes life much easier.
 Use one notebook == one objective.
 **The full datasets are shared via cloud storage (see Datasets setup below), not committed to GitHub.**
- If your use your global environment, and have problem, solve it yourself. **Don't change dependencies version in [pyproject.toml](./pyproject.toml). It is your problem, don't solve it make others suffer from that problem that should never exist in the first place.** You know that's why I document and write this for you in the first place.
- Use the [TASKS.md](TASKS.md) to look at task that is open for help and urgent, not limited to any member.
- Hidden files or confidential please put in `.gitignore`.
- Pass all references to the references section.

## Datasets setup (one-time)
The full datasets are too large for GitHub and are shared via cloud storage.
1. Create the `datasets/` folder (if it does not exist):
   ```bash
   mkdir datasets
   ```
2. Download the dataset zip from:
   https://cadtedu-my.sharepoint.com/:f:/g/personal/layhok_leng_student_cadt_edu_kh/IgBHhhzjpMe-S55oqXV6-EG1Aefc9EBQSCIcFq4OhGsyh3M?e=SBrHaa
3. Unzip the contents into `datasets/`:
   ```bash
   unzip <downloaded-file>.zip -d datasets
   ```
   After extraction, `datasets/` should contain the CSV files and the `appendix/` folder.

## References
- Dataset for the project:[link](https://figshare.com/articles/dataset/Metadata_GPS_follow-up_Mondulkiri_Cambodia_2018-2019/19538020/1)
- Research papers using the dataset: [link](https://pmc.ncbi.nlm.nih.gov/articles/PMC9106150/)

## Further Read:
- Some guidance on the dataset:
    - [datasets_description.md](./docs/datasets_description.md)
    - [datasets_guides.md](./docs/datasets_guides.md).
