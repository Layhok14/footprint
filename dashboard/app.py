"""Footprints dashboard — landing page.

Run from the repository root:

    uv run streamlit run dashboard/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st

from lib.data import datasets_available, inventory, missing_files
from lib.ui import caveat, sidebar_status

st.set_page_config(
    page_title="Footprints — Human Movement, Mondulkiri",
    page_icon="👣",
    layout="wide",
)

sidebar_status()

st.title("👣 Footprints")
st.markdown(
    "**A spatiotemporal visualization of human movement patterns in "
    "Mondulkiri, Cambodia.**"
)
st.markdown(
    "This dashboard explores processed GPS movement segments from the "
    "Pepey et al. (2022) follow-up dataset. Use the pages in the sidebar to "
    "move between the project objectives."
)
caveat()

st.divider()

if not datasets_available():
    st.subheader("Dataset setup")
    st.warning(
        f"`datasets/` is missing {len(missing_files())} required file(s). "
        "The dashboard cannot load data until the setup below is complete.",
        icon="⚠️",
    )
    st.markdown(
        f"""
1. Create the folder: `mkdir datasets`
2. Download the dataset zip:
   [SharePoint link](https://cadtedu-my.sharepoint.com/:f:/g/personal/layhok_leng_student_cadt_edu_kh/IgBHhhzjpMe-S55oqXV6-EG1Aefc9EBQSCIcFq4OhGsyh3M?e=SBrHaa)
3. Unzip it into `datasets/`:
   ```bash
   unzip <downloaded-file>.zip -d datasets
   ```
4. Refresh this page.
"""
    )
    st.caption(
        "This app deliberately shows no placeholder data: every chart must be "
        "traceable to the real released files."
    )
else:
    st.subheader("Dataset inventory")
    st.dataframe(
        inventory(),
        hide_index=True,
        use_container_width=True,
        column_config={
            "size (MB)": st.column_config.NumberColumn(format="%.2f"),
        },
    )

st.divider()

st.subheader("Objectives")
st.markdown(
    """
- **Objective 1 — Day/night mobility.** Compare record counts and movement
  measures (duration, distance, speed) across day and night.
- **Objective 2 — Land use.** Map the spatial distribution of recorded segments
  by land-use category, with a documented CRS and extent.
- **Objective 3 — Participants.** Build participant-level profiles and show how
  unequal tracking coverage affects cross-participant comparisons.
- **Objective 4 — Data quality.** Contextualise the patterns with positional
  accuracy, completeness and reconciliation results.
"""
)
