"""Objective 2 — movement across land use categories in Kaev Seima (one fixed BI screen)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from lib.data import DATA_DIR, TRACK_FILES
from lib.land_dashboard import BOX_AXES, CATEGORY, box_plot, legend, name, render_map, share_bar, tokens, warm_caches
from lib.land_use import MEASURES, land_use_shares, load_records
from lib.ui import sidebar_status

st.set_page_config(page_title="Objective 2 · Land use", page_icon=":material/map:", layout="wide")
sidebar_status()  # shared Night mode switch, same as the other pages
# One fixed screen: the two chart rows share the height left after the header,
# filters and colour key (100vh - 292px), half each.
ROW = "calc((100vh - 292px) * 0.5)"
st.markdown(f"""<style>
.block-container {{padding: 3.2rem 1.5rem 0.4rem; max-width: 100%;}}
[data-testid="stVerticalBlock"] {{gap: 0.5rem;}}
.st-key-lu_filters {{padding: 0.35rem 0.8rem !important;}}
.st-key-lu_share, .st-key-lu_box_0, .st-key-lu_box_1, .st-key-lu_box_2
    {{flex: 0 0 {ROW} !important; min-height: 0 !important;}}
.st-key-lu_share > div, .st-key-lu_box_0 > div, .st-key-lu_box_1 > div, .st-key-lu_box_2 > div
    {{flex: 1 1 0 !important; min-height: 0 !important;}}
.st-key-lu_map iframe {{height: calc({ROW} - 26px) !important;}}
/* The map frame's wrapper is sized by flex-basis, so set that rather than height. */
.st-key-lu_map [data-testid="stElementContainer"]:has(> iframe)
    {{flex: 0 0 calc({ROW} - 26px) !important; height: calc({ROW} - 26px) !important;}}
</style>""", unsafe_allow_html=True)

missing = [file for file in TRACK_FILES if not (DATA_DIR / file).exists()]
if missing:
    st.error("Place the missing track files in datasets/ to use this page.")
    st.code("\n".join(missing))
    st.stop()

# --- Title and objective statement ---------------------------------------- #
ink = tokens()["ink"]
st.markdown(
    f"<div style='font-size:1.9rem;font-weight:700;line-height:1.15;color:{ink}'>Objective 2</div>"
    f"<div style='font-size:1.05rem;color:{ink};margin-bottom:8px'>Visualize the spatial distribution of recorded movement "
    "across land use categories in Kaev Seima, Mondulkiri.</div>", unsafe_allow_html=True)

# --- Filters: one row at the top of the chart section --------------------- #
records = load_records()
present = [str(label) for label in records["land_use"].cat.categories]
with st.container(border=True, key="lu_filters"):
    year, time, category = st.columns([2, 2, 5], vertical_alignment="center", gap="small")
    period = year.segmented_control("Study period", ["All", "2018", "2019"], default="All",
                                    required=True, key="lu_period", label_visibility="collapsed")
    day = time.segmented_control("Day / night", ["All", "Day", "Night"], default="All",
                                 required=True, key="lu_day", label_visibility="collapsed")
    labels = category.pills(CATEGORY, present, selection_mode="multi", default=present,
                            format_func=name, key="lu_categories", label_visibility="collapsed")
labels = [label for label in present if label in (labels or [])]
if not labels:
    st.info("Select at least one land use category.")
    st.stop()

periods = tuple(sorted(records.period.unique())) if period == "All" else (str(period),)
day_night = tuple(sorted(records.day_night.unique())) if day == "All" else (str(day),)
summary = land_use_shares(periods, day_night)
summary = summary.loc[summary.land_use.isin(labels)].copy()
if summary.empty:
    st.info("No segments match these filters.")
    st.stop()
# Shares are recomputed within the selected categories, so each bar still totals 100%.
for measure in MEASURES:
    summary[f"{measure}_pct"] = summary[measure] / summary[measure].sum() * 100
labels = [label for label in labels if label in set(summary.land_use)]

# --- Colour key ----------------------------------------------------------- #
legend(labels)

# --- Row 1: stacked bar (left) + grid-and-bubble map (right) --------------- #
left, right = st.columns([5, 6], gap="small")
with left, st.container(border=True), st.container(key="lu_share"):
    st.altair_chart(share_bar(summary, labels), width="stretch", height="stretch", theme=None,
                    alt="100% stacked bars of each land use category's share of segments, time and distance.")
with right, st.container(border=True), st.container(key="lu_map"):
    render_map(periods, day_night, labels)

# --- Row 2: three box plots ------------------------------------------------ #
for i, (panel, measure) in enumerate(zip(st.columns(3, gap="small"), BOX_AXES)):
    with panel, st.container(border=True), st.container(key=f"lu_box_{i}"):
        chart = box_plot(periods, day_night, measure, labels)
        if chart is None:
            st.info("No valid measurements.")
        else:
            st.altair_chart(chart, width="stretch", height="stretch", theme=None,
                            alt=f"Box plot of {BOX_AXES[measure].lower()} by land use category.")

# After the first view is drawn, pre-compute every other filter choice in the background,
# so later clicks are served from the cache.
warm_caches(tuple(str(p) for p in records.period.cat.categories),
            tuple(sorted(str(d) for d in records.day_night.unique())), tuple(present))
