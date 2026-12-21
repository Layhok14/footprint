"""Objective 2: movement across land-use categories in Kaev Seima."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from lib.data import require_datasets
from lib.land_dashboard import BOX_AXES, box_plot, legend, render_map, share_bar, warm_caches
from lib.land_use import (
    ALL_LAND_USES,
    MIN_PARTICIPANTS,
    land_use_shares,
    load_records,
    map_cells,
)
from lib.ui import caveat, page_header, sidebar_status

st.set_page_config(
    page_title="Objective 2: Land-use map",
    page_icon=":material/map:",
    layout="wide",
)
sidebar_status()

page_header(
    "2",
    "Land-use map",
    "How is recorded movement distributed across land-use categories in Kaev Seima, Mondulkiri?",
)
caveat()
require_datasets()

# --------------------------------------------------------------------------- #
# Filters: Study period and Day / night only (design.md rule)
# --------------------------------------------------------------------------- #
records = load_records()
all_periods = tuple(str(p) for p in records["period"].cat.categories)
all_days = tuple(sorted(str(d) for d in records["day_night"].unique()))
labels = [str(label) for label in records["land_use"].cat.categories]

with st.container(border=True):
    col_year, col_day = st.columns(2, vertical_alignment="bottom")
    with col_year:
        period = st.segmented_control(
            "Study period",
            ["All", "2018", "2019"],
            default="All",
            width="stretch",
            help="2018 and 2019 are separate study years; tracked IDs are not linked across years.",
        )
    with col_day:
        day = st.segmented_control(
            "Day / night",
            ["All", "Day", "Night"],
            default="All",
            width="stretch",
        )

period = period or "All"
day = day or "All"
periods = all_periods if period == "All" else (str(period),)
day_night = all_days if day == "All" else (str(day),)

summary = land_use_shares(periods, day_night)
summary = summary.loc[summary["land_use"].isin(labels)].copy()
if summary.empty:
    st.info("No movement segments match these filters.")
    st.stop()

present_labels = [label for label in labels if label in set(summary["land_use"])]
total_segments = int(summary["records"].sum())
total_hours = float(summary["hours"].sum())
_, map_stats = map_cells(periods, day_night, ALL_LAND_USES, MIN_PARTICIPANTS)
scope_period = "2018 and 2019 combined" if period == "All" else period
scope_day = "day and night" if day == "All" else day.lower()

st.caption(
    f"Showing {scope_period} ({scope_day}): {total_segments:,} movement segments, "
    f"{total_hours:,.0f} recorded hours. Map displays {map_stats['cells']:,} grid cells "
    f"with at least {MIN_PARTICIPANTS} tracked IDs ({map_stats['hidden_cells']:,} cells hidden for privacy; "
    "totals still include all segments)."
)

# --------------------------------------------------------------------------- #
# Shared colour key
# --------------------------------------------------------------------------- #
legend(present_labels)

# --------------------------------------------------------------------------- #
# Row 1: stacked share bar (full width)
# --------------------------------------------------------------------------- #
with st.container(border=True):
    st.altair_chart(
        share_bar(summary, present_labels, height=230),
        width="stretch",
        theme=None,
        alt="100% stacked bars of each land-use category's share of segments, duration, and distance.",
    )

# --------------------------------------------------------------------------- #
# Row 2: grid-and-bubble map (full width)
# --------------------------------------------------------------------------- #
with st.container(border=True):
    render_map(periods, day_night, present_labels, height=440)
st.caption(
    "WGS84 assumed. Finite coordinates within ±180° lon / ±90° lat; cells with fewer than 5 tracked IDs hidden. "
    "Shows processed segments, not unique destinations or complete routes."
)

# --------------------------------------------------------------------------- #
# Row 3: three box plots
# --------------------------------------------------------------------------- #
st.subheader("Segment distributions by land-use category")
st.caption("Boxes span the 25th to 75th percentile, dark lines mark medians, and whiskers span the 5th to 95th percentile.")

for panel, measure in zip(st.columns(3, gap="small"), BOX_AXES):
    with panel:
        with st.container(border=True):
            chart = box_plot(periods, day_night, measure, present_labels, height=260)
            if chart is None:
                st.info("No valid measurements.")
            else:
                st.altair_chart(
                    chart,
                    width="stretch",
                    theme=None,
                    alt=f"Box plot of {BOX_AXES[measure].lower()} by land-use category.",
                )

# Warm caches in the background for the current theme so subsequent clicks are instant.
warm_caches(
    all_periods,
    all_days,
    tuple(labels),
    bool(st.session_state.get("night_mode")),
)
