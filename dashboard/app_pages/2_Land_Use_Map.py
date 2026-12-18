"""Objective 2 — movement across land uses in Kaev Seima (one-screen BI view)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from lib.data import DATA_DIR, TRACK_FILES
from lib.land_dashboard import BOX_MEASURES, box_plot, kpis, legend, render_map, share_bar
from lib.land_use import land_use_shares, load_records

st.set_page_config(page_title="Movement by land use · Footprints", page_icon=":material/map:", layout="wide")
# Tighter spacing so the whole page fits one screen without scrolling.
st.markdown("""<style>
.block-container {padding: 3.4rem 1.5rem 0.4rem; max-width: 100%;}
/* Charts grow with the window: ~58% of the free height for row 1, ~42% for the box plots. */
.st-key-lu_share {flex: 0 0 calc((100vh - 255px) * 0.58) !important; min-height: 0 !important;}
.st-key-lu_map iframe {height: calc((100vh - 255px) * 0.58 - 30px) !important;}
.st-key-lu_box_0, .st-key-lu_box_1, .st-key-lu_box_2
    {flex: 0 0 calc((100vh - 255px) * 0.42) !important; min-height: 0 !important;}
.st-key-lu_share > div, .st-key-lu_box_0 > div, .st-key-lu_box_1 > div, .st-key-lu_box_2 > div
    {flex: 1 1 0 !important; min-height: 0 !important;}
[data-testid="stVerticalBlock"] {gap: 0.5rem;}
</style>""", unsafe_allow_html=True)

missing = [name for name in TRACK_FILES if not (DATA_DIR / name).exists()]
if missing:
    st.error("Place the missing track files in datasets/ to use this page.")
    st.code("\n".join(missing))
    st.stop()

# --- Title + the only two controls ----------------------------------------- #
head, year, time = st.columns([4, 2, 2], vertical_alignment="bottom")
head.markdown("<div style='font-size:0.8rem;color:#666666'>Objective 2 · Kaev Seima, Mondulkiri</div>"
              "<div style='font-size:1.6rem;font-weight:700;line-height:1.2;margin-bottom:6px'>Movement by land use</div>",
              unsafe_allow_html=True)
period = year.segmented_control("Study period", ["All", "2018", "2019"], default="All",
                                required=True, key="lu_period", label_visibility="collapsed")
day = time.segmented_control("Day / night", ["All", "Day", "Night"], default="All",
                             required=True, key="lu_day", label_visibility="collapsed")

records = load_records()
periods = tuple(sorted(records.period.unique())) if period == "All" else (str(period),)
day_night = tuple(sorted(records.day_night.unique())) if day == "All" else (str(day),)
summary = land_use_shares(periods, day_night)
if summary.empty:
    st.info("No segments match these filters.")
    st.stop()
labels = [str(label) for label in records["land_use"].cat.categories if label in set(summary.land_use)]


@st.cache_data(show_spinner=False)
def count_ids(years, times):
    data = load_records()
    return data.loc[data.period.isin(years) & data.day_night.isin(times), "participant"].nunique()


# --- KPI strip ------------------------------------------------------------- #
kpis([
    ("Segments", f"{summary.records.sum():,}", "One row per processed tracking interval."),
    ("Year × ID pairs", f"{count_ids(periods, day_night):,}", "IDs are counted separately in each study period."),
    ("Recorded hours", f"{summary.hours.sum():,.0f} h", "Sum of Duration_h."),
    ("Recorded distance", f"{summary.km.sum():,.0f} km", "Sum of Length_km."),
])
legend(labels, note="Box plots: box P25–P75 · line and number = median · whiskers P5–P95")

# --- Row 1: stacked bar (left) + map (right) ------------------------------- #
left, right = st.columns([5, 6], gap="small")
with left, st.container(border=True), st.container(key="lu_share"):
    st.altair_chart(share_bar(summary, labels), width="stretch", height="stretch", theme=None,
                    alt="Stacked bars of each land use's share of segments, recorded time and distance.")
with right, st.container(border=True), st.container(key="lu_map"):
    render_map(periods, day_night, height=300)

# --- Row 2: three box plots under both ------------------------------------- #
for i, (panel, measure) in enumerate(zip(st.columns([1.25, 1, 1], gap="small"), BOX_MEASURES)):
    with panel, st.container(border=True), st.container(key=f"lu_box_{i}"):
        chart, _ = box_plot(periods, day_night, measure, labels, show_labels=i == 0)
        if chart is None:
            st.info("No valid measurements.")
        else:
            st.altair_chart(chart, width="stretch", height="stretch", theme=None, alt=f"Box plot of {BOX_MEASURES[measure]} by land use.")
