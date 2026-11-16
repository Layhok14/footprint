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
## Important Guides
- If possible, use `uv` as package manager. It makes life much easier.
 Use one notebook == one objective.
 **For gps_2018.csv, I have pushed only a smaple of it. You need to compress the data to the local machine yourself since it is too big to send to github.**
- If your use your global environment, and have problem, solve it yourself. **Don't change dependencies version in [pyproject.toml](./pyproject.toml). It is your problem, don't solve it make others suffer from that problem that should never exist in the first place.** You know that's why I document and write this for you in the first place.
- Use the [TASKS.md](TASKS.md) to look at task that is open for help and urgent, not limited to any member.
- Hidden files or confidential please put in `.gitignore`.
- Pass all references to the references section.

## References
- Dataset for the project:[link](https://figshare.com/articles/dataset/Metadata_GPS_follow-up_Mondulkiri_Cambodia_2018-2019/19538020/1)
- Research papers using the dataset: (link)[https://pmc.ncbi.nlm.nih.gov/articles/PMC9106150/]

## Further Read:
- Some guidance on the dataset:
    - [datasets_description.md](./docs/datasets_description.md)
    - [datasets_guides.md](./docs/datasets_guides.md).
