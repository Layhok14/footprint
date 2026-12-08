"""Objective 4 — data quality, positional accuracy and completeness."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from lib.ui import caveat, page_header, planned, sidebar_status

st.set_page_config(page_title="Objective 4 — Data Quality", page_icon="🧪", layout="wide")
sidebar_status()

page_header(
    "4",
    "Data quality and completeness",
    "How do positional accuracy and dataset completeness affect the "
    "interpretation of recorded mobility patterns?",
)
caveat()

st.markdown(
    "**Files used:** `GPS_tests_AllEnvironments.csv`, the three track files, "
    "`Questionnaire_GPS_FollowUp_DeclaredRemovals.csv` and "
    "`Questionnaire_GPS_FollowUp_Visits.csv`."
)

planned(
    [
        "Positional accuracy and precision by environment, recalculated from "
        "the observed, reference and centroid coordinates.",
        "Validation against the published supplementary tables, with published "
        "and recalculated values clearly separated.",
        "Completeness: missing values, unclassified land use (`LU = '0'`), "
        "tracking coverage and per-file record counts.",
        "Questionnaire coverage and declared device removals, limited to "
        "comparisons that can be defended.",
    ]
)
