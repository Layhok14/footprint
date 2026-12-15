"""Objective 3 — participant-level movement profiles."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from lib.ui import caveat, page_header, planned, sidebar_status

st.set_page_config(page_title="Objective 3 — Participants", page_icon="👤", layout="wide")
sidebar_status()

page_header(
    "3",
    "Participant profiles",
    "How do movement characteristics compare across participants?",
)
caveat()

st.markdown(
    "**Columns used:** `ID`, `Speed_km_h`, `Length_km`, `Duration_h`, `N`, plus "
    "the `file` / `year` tags added by the loader."
)

planned(
    [
        "Per-participant profiles: segment count, total recorded length, "
        "recorded duration and median speed.",
        "Distribution of participant-level metrics alongside record-level "
        "summaries, so high-record participants do not dominate.",
        "Unequal tracking-coverage and observation-period warnings; no ranking "
        "without an explicit exposure-time denominator.",
        "Separate handling of 2018 and 2019 IDs (they are not assumed to be the "
        "same individuals).",
    ]
)
