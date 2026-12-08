"""Objective 1 — day/night and study-period patterns in recorded mobility."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from lib.ui import caveat, page_header, planned, sidebar_status

st.set_page_config(page_title="Objective 1 — Day/Night", page_icon="🌙", layout="wide")
sidebar_status()

page_header(
    "1",
    "Day and night mobility",
    "How do recorded mobility patterns differ between day and night?",
)
caveat()

st.markdown(
    "**Columns used:** `DayNight`, `Duration_h`, `Length_km`, `Speed_km_h`, "
    "`ID`, plus the `file` / `year` tags added by the loader."
)

planned(
    [
        "Record counts by `DayNight`, split by year and by source file.",
        "Distribution of segment duration, length and speed by `DayNight`.",
        "Side-by-side comparison of 2018 and 2019 records with an explicit "
        "study-period caveat (no unsupported calendar-time claims).",
        "Filters for year, day/night and land-use category.",
    ]
)
