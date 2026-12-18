"""Objective 2 — movement across land uses in Kaev Seima."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from lib.data import DATA_DIR, TRACK_FILES
from lib.land_use import land_use_shares, load_records
from lib.land_overview import render_overview, render_methods

st.set_page_config(page_title="Movement by land use · Footprints", page_icon=":material/map:", layout="wide")
st.caption("Objective 2 · Kaev Seima, Mondulkiri")
st.title("Movement by land use")
st.write("Where do GPS records cluster, and which environments account for the most time and distance?")
missing = [name for name in TRACK_FILES if not (DATA_DIR / name).exists()]
if missing:
    st.error("Place the missing track files in datasets/ to use this page.")
    st.code("\n".join(missing))
    st.stop()


def reset_filters():
    st.session_state.update(lu_period="All", lu_day="All")


with st.container(border=True):
    year, time, reset = st.columns([2, 2, 1], vertical_alignment="bottom")
    period = year.segmented_control("Study period", ["All", "2018", "2019"], default="All",
                                    required=True, key="lu_period", help="Year of the released track files.")
    day = time.segmented_control("Day / night", ["All", "Day", "Night"], default="All",
                                 required=True, key="lu_day", help="Uses the supplied DayNight label.")
    reset.button("Reset filters", on_click=reset_filters, icon=":material/restart_alt:",
                 help="Reset study period and day/night across all tabs.")

records = load_records()
periods = tuple(sorted(records.period.unique())) if period == "All" else (str(period),)
day_night = tuple(sorted(records.day_night.unique())) if day == "All" else (str(day),)
summary = land_use_shares(periods, day_night)
if summary.empty:
    st.info("No segments match these filters.")
    st.stop()


@st.cache_data(show_spinner=False)
def count_ids(years, times):
    data = load_records()
    return data.loc[data.period.isin(years) & data.day_night.isin(times), "participant"].nunique()


cards = st.columns(4)
for card, label, value, help_text in [
    (cards[0], "Segment records", f"{summary.records.sum():,}", "One row per processed tracking interval."),
    (cards[1], "Participant IDs", f"{count_ids(periods, day_night):,}", "Counted separately in each study period."),
    (cards[2], "Recorded hours", f"{summary.hours.sum():,.1f}", "Sum of Duration_h across all selected IDs."),
    (cards[3], "Distance (km)", f"{summary.km.sum():,.1f}", "Sum of Length_km across all selected segments."),
]:
    card.metric(label, value, border=True, help=help_text)

st.caption("One segment is a processed GPS interval. A single journey can contribute many rows. "
           "IDs are counted separately by year. The filters above apply to every tab.")
with st.expander("Data sources, fields and calculations"):
    render_methods()

overview, spatial, distributions, people, transitions, temporal, findings = st.tabs(
    ["Overview", "Map", "Distributions", "Participants", "Transitions", "Day and night", "Findings"],
    key="lu_tabs", on_change="rerun",
)
if overview.open:
    with overview:
        render_overview(summary)
if spatial.open:
    from lib.spatial_map import render_map
    with spatial:
        render_map(periods, day_night)
if distributions.open:
    from lib.movement_distributions import render_distributions
    with distributions:
        render_distributions(periods, day_night)
if people.open:
    from lib.land_comparisons import render_people
    with people:
        render_people(periods, day_night)
if transitions.open:
    from lib.transitions import render_transitions
    with transitions:
        render_transitions(periods, day_night)
if temporal.open:
    from lib.land_comparisons import render_periods
    with temporal:
        render_periods(periods, day_night)
if findings.open:
    from lib.land_findings import render_findings
    with findings:
        render_findings(periods, day_night, summary)
