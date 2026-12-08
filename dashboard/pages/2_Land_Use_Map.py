"""Objective 2 — spatial distribution of recorded movement by land use."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from lib.ui import caveat, page_header, planned, sidebar_status

st.set_page_config(page_title="Objective 2 — Land Use", page_icon="🗺️", layout="wide")
sidebar_status()

page_header(
    "2",
    "Land use and spatial distribution",
    "How are recorded movement segments distributed across land-use categories?",
)
caveat()

st.markdown(
    "**Columns used:** `x__geo_`, `y__geo_`, `LU`, `Duration_h`, `Length_km`."
)

planned(
    [
        "Interactive map of segment coordinates coloured by `LU`, with the "
        "unclassified `'0'` records kept visible.",
        "Documented CRS (WGS84 longitude/latitude), map extent and legend.",
        "Summary chart of record counts and median duration by land-use category.",
        "Coordinate validation and spatial-filtering rules shown alongside the map.",
    ]
)

st.caption(
    "Mapped coordinates are processed track records, not unique destinations "
    "or complete travel routes."
)
