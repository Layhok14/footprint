"""Footprints dashboard entry point.

Run from the repository root with ``uv run streamlit run dashboard/app.py``.
"""

import streamlit as st

page = st.navigation(
    [
        st.Page(
            "app_pages/0_Home.py",
            title="Home",
            icon=":material/home:",
            url_path="Home",
            default=True,
            help="Project overview, dataset setup, and inventory of the released files.",
        ),
        st.Page(
            "app_pages/1_Day_Night_Mobility.py",
            title="Day and night mobility",
            icon=":material/schedule:",
            url_path="Day_Night_Mobility",
            help="Objective 1: planned comparisons of movement records and measures by day and night.",
        ),
        st.Page(
            "app_pages/2_Land_Use_Map.py",
            title="Land-use map",
            icon=":material/map:",
            url_path="Land_Use_Map",
            help="Objective 2: explore privacy-protected movement cells and land-use shares.",
        ),
        st.Page(
            "app_pages/3_Participants.py",
            title="Participant profiles",
            icon=":material/group:",
            url_path="Participants",
            help="Objective 3: planned participant-level profiles and recording-coverage checks.",
        ),
        st.Page(
            "app_pages/4_Data_Quality.py",
            title="Data quality",
            icon=":material/fact_check:",
            url_path="Data_Quality",
            help="Objective 4: planned GPS accuracy and dataset-completeness analysis.",
        ),
    ],
    position="sidebar",
)
page.run()
