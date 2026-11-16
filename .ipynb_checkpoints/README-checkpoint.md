# Project: Analyze the movement and association to exposure of diseases for ppl at the rural areas.

## Prerequsites:
- `uv`

## Quick Start:
After cloning this repo: 
1. Create a virtual environment and sync dependancies:
    ```bash
    uv sync
    ```
2. Activate the environment (optional if you do 2nd way in step 3[#3]()):
    - Windows:
    ```bash 
    .\.venv\Scripts\Activate.ps1
    ```
    - Mac:
    ```bash 
    .\.venv\Scripts\activate.bat
    ```
3. Then you can run the jupyter lab using that environment:
    - 1st way: if you already activate virtual environment:
     ```bash
      jupyter lab
      ```    
    - 2nd way: if you don't want to activate virtual environment:
      ```bash
      uv run jupyter lab
      ```    
## Some guides
- If possible, use `uv` as package manager. It makes life much easier.
- If your use your global environment, and have problem, solve it yourself. **Don't change dependencies version in [pyproject.toml](./pyproject.toml). It is your problem, don't solve it make others suffer from that problem that should never exist in the first place.** You know that's why I document and write this for you in the first place.
- Use one notebook == one objective.
- Some guidance from AI for usage of dataset to corresponding objectives: [datasets_guide.md](./docs/datasets_guide.md).
- **For gps_2018.csv, I have pushed only a smaple of it. You need to compress the data to the local machine yourself since it is too big to send to github.**
- Hidden files or confidential please put in .gitignore.