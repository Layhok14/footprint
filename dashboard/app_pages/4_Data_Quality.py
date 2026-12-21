from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from lib.data import require_datasets
from lib.data_quality import (
    ENV_ORDER, YEARS, accuracy_data, questionnaire_data, track_quality,
)
from lib.ui import page_header, sidebar_status, sticky_filters

st.set_page_config(page_title="Objective 4: Data Quality", page_icon=":material/fact_check:", layout="wide")
sidebar_status()

page_header(
    "4",
    "Data quality and completeness",
    "How do positional accuracy across environments and dataset completeness limitations "
    "affect the interpretation of the recorded mobility patterns?",
)
require_datasets()

# --------------------------------------------------------------------------- #
# Palette: Objective 1 baseline (see docs/design.md), neutrals follow night_mode
# --------------------------------------------------------------------------- #
NIGHT = bool(st.session_state.get("night_mode", False))
INK, INK2, GRID = ("#fafafa", "#b0b8c4", "#30363d") if NIGHT else ("#191919", "#5c646c", "#e4e7ea")
CARD_BG = "#161b22" if NIGHT else "#ffffff"
PALE = "#4a525c" if NIGHT else "#c9cfd6"
BLUE, ORANGE, YELLOW = "#257de0", "#f47230", "#f2a600"
GREEN = "#0aac23" if NIGHT else "#008a17"
YEAR_COLOR = dict(zip(YEARS, [BLUE, ORANGE]))
ENV_COLOR = dict(zip(ENV_ORDER, [YELLOW, ORANGE, GREEN, BLUE]))
ENV_DASH = dict(zip(ENV_ORDER, [[1, 0], [6, 3], [2, 2], [8, 3, 2, 3]]))


def style(chart):
    return (chart.configure(background="transparent", padding={"left": 8, "right": 28, "top": 8, "bottom": 8})
            .configure_axis(gridColor=GRID, domainColor=GRID, tickColor=GRID, labelColor=INK2, titleColor=INK2,
                            labelFontSize=13, titleFontSize=13, titleFontWeight="normal", labelLimit=220)
            .configure_view(stroke=None)
            .configure_legend(labelColor=INK, titleColor=INK2, orient="top", labelFontSize=13, titleFontSize=13,
                              labelLimit=0))


def show(chart, alt_text: str) -> None:
    st.altair_chart(style(chart), width="stretch", alt=alt_text)


acc = accuracy_data()
tq = track_quality()
quest = questionnaire_data()

# --------------------------------------------------------------------------- #
# Control: Study period only (sticky bordered bar matching Obj 1 to 3)
# --------------------------------------------------------------------------- #
sticky_filters("dq_filters")
with st.container(border=True, key="dq_filters"):
    period = st.segmented_control(
        "Study period",
        ["All", *YEARS],
        default="All",
        required=True,
        width="stretch",
        help="2018 and 2019 are separate study years; tracked IDs are not linked across years.",
    )
period = period or "All"
years = YEARS if period == "All" else [period]
scope = " and ".join(YEARS) + " combined" if period == "All" else period

holes = tq["holes"][tq["holes"]["year"].isin(years)]
gap_totals = tq["gap_totals"][tq["gap_totals"]["year"].isin(years)]

# --------------------------------------------------------------------------- #
# Positional accuracy
# --------------------------------------------------------------------------- #
ENV_SCALE = alt.Scale(domain=ENV_ORDER, range=[ENV_COLOR[e] for e in ENV_ORDER])


def scatter_panel(env: str) -> alt.LayerChart:
    limit = 45
    fixes = acc["sample"][acc["sample"]["Environment"] == env]
    inside = fixes[(fixes["east_m"].abs() <= limit) & (fixes["north_m"].abs() <= limit)]
    theta = np.linspace(0, 2 * np.pi, 121)
    rings = pd.concat([pd.DataFrame({"radius": f"{r} m", "x": r * np.cos(theta), "y": r * np.sin(theta),
                                     "order": range(len(theta))}) for r in (5, 10, 20)])
    axis = alt.Axis(values=[-40, -20, 0, 20, 40], grid=False)
    scale = alt.Scale(domain=[-limit, limit], nice=False)
    points = alt.Chart(inside).mark_circle(size=18, opacity=0.5, color=ENV_COLOR[env]).encode(
        x=alt.X("east_m:Q", title="Distance east (m)", scale=scale, axis=axis),
        y=alt.Y("north_m:Q", title="Distance north (m)", scale=scale, axis=axis),
        tooltip=[alt.Tooltip("accuracy_m:Q", title="Positional error (m)", format=".1f")])
    ring_lines = alt.Chart(rings).mark_line(color=INK2, strokeWidth=1, opacity=0.8).encode(
        x="x:Q", y="y:Q", detail="radius:N", order="order:Q")
    ring_labels = alt.Chart(pd.DataFrame({"x": [0, 0, 0], "y": [7.5, 12.5, 22.5], "text": ["5", "10", "20 m"]})
                            ).mark_text(color=INK2, fontSize=11).encode(x="x:Q", y="y:Q", text="text:N")
    cross = alt.Chart(pd.DataFrame({"x": [0], "y": [0]})).mark_point(
        shape="cross", size=110, color=INK, filled=True, stroke=CARD_BG, strokeWidth=1, opacity=1).encode(
        x="x:Q", y="y:Q")
    return (points + ring_lines + ring_labels + cross).properties(height=300)


st.subheader("Positional accuracy")
st.caption("GPS test at one fixed point per environment. Positional error: distance from a fix to the true point. "
           "Not filtered by study period.")

st.markdown("**Where the fixes fall around the true point**")
panels = st.columns(len(ENV_ORDER))
for panel, env in zip(panels, ENV_ORDER):
    with panel:
        st.markdown(env)
        show(scatter_panel(env), f"Scatter of test fixes around the true point in {env}")
st.caption("Cross: true point. Rings: 5, 10 and 20 m from it. Sample of 1,500 fixes per panel, view cut at 45 m.")

st.markdown("**Share of fixes within a given distance**")
ecdf = acc["ecdf"][acc["ecdf"]["measure"] == "Accuracy"]
lines = alt.Chart(ecdf).mark_line(strokeWidth=2).encode(
    x=alt.X("distance_m:Q", title="Positional error (m)", scale=alt.Scale(domain=[0, 60], nice=False)),
    y=alt.Y("share_pct:Q", title="Share of fixes (%)", scale=alt.Scale(domain=[0, 100])),
    color=alt.Color("Environment:N", scale=ENV_SCALE,
                    legend=alt.Legend(title="Test environment", symbolStrokeWidth=3, symbolSize=260)),
    strokeDash=alt.StrokeDash("Environment:N", scale=alt.Scale(
        domain=ENV_ORDER, range=[ENV_DASH[e] for e in ENV_ORDER]), legend=None),
    tooltip=[alt.Tooltip("Environment:N", title="Test environment"),
             alt.Tooltip("distance_m:Q", title="Positional error (m)"),
             alt.Tooltip("share_pct:Q", title="Share of fixes (%)", format=".1f")])
thresholds = pd.DataFrame({"distance_m": [5, 10, 20], "label": ["5 m", "10 m", "20 m"]})
rules = alt.Chart(thresholds).mark_rule(color=INK2, strokeDash=[4, 3]).encode(x="distance_m:Q")
rule_labels = alt.Chart(thresholds).mark_text(align="left", dx=4, dy=-6, color=INK2, fontSize=12).encode(
    x="distance_m:Q", y=alt.datum(3), text="label:N")
show((rules + rule_labels + lines).properties(height=330),
     "Cumulative share of test fixes by positional error, one line per environment")
st.caption(f"Axis cut at 60 m. Largest error: {acc['facts']['max_error_m']:.0f} m.")

# --------------------------------------------------------------------------- #
# Tracking coverage
# --------------------------------------------------------------------------- #
GAP_BANDS = ["Under 1 day", "1 to 3 days", "3 to 7 days", "1 to 2 weeks", "Over 2 weeks"]
YEAR_SCALE = alt.Scale(domain=years, range=[YEAR_COLOR[y] for y in years])
YEAR_LEGEND = alt.Legend(title="Study year", symbolType="square")

st.subheader("Tracking coverage")
st.caption(f"{scope}. Untracked period: a gap of more than 5 minutes between two segments of the same track.")

left, right = st.columns(2, gap="large")
with left:
    st.markdown("**Recorded and untracked time inside tracks**")
    totals = (gap_totals.groupby("year")[["recorded_h", "unrecorded_h"]].sum()
              .reindex(years).fillna(0).rename_axis("year").reset_index())
    time_long = totals.melt("year", ["recorded_h", "unrecorded_h"], var_name="kind", value_name="hours")
    kinds = ["Recorded", "Untracked"]
    time_long["kind"] = time_long["kind"].map({"recorded_h": kinds[0], "unrecorded_h": kinds[1]})
    time_long["share"] = time_long["hours"] / time_long.groupby("year")["hours"].transform("sum") * 100
    time_long["label"] = [f"{h:,.0f} h ({s:.0f}%)" for h, s in zip(time_long["hours"], time_long["share"])]
    time_base = alt.Chart(time_long).encode(
        y=alt.Y("kind:N", sort=kinds, title="Type of time", axis=alt.Axis(ticks=False, domain=False)),
        yOffset=alt.YOffset("year:N", sort=years),
        x=alt.X("hours:Q", title="Duration (h)",
                scale=alt.Scale(domain=[0, float(time_long["hours"].max()) * 1.4 or 1])),
        tooltip=[alt.Tooltip("year:N", title="Study year"), alt.Tooltip("kind:N", title="Type of time"),
                 alt.Tooltip("hours:Q", title="Duration (h)", format=",.0f"),
                 alt.Tooltip("share:Q", title="Share of track time (%)", format=".0f")])
    time_bars = time_base.mark_bar(cornerRadiusEnd=4).encode(
        color=alt.Color("year:N", scale=YEAR_SCALE, legend=YEAR_LEGEND))
    time_labels = time_base.mark_text(align="left", dx=5, color=INK, fontSize=12).encode(text="label:N")
    show((time_bars + time_labels).properties(height=250),
         "Recorded and untracked hours inside tracks, by study year")
    st.caption("Percentages: share of that year's track time.")

with right:
    st.markdown("**Number of untracked periods by length**")
    if holes.empty:
        st.caption("No untracked period in this selection.")
    else:
        banded = holes.assign(band=pd.cut(holes["hole_h"] / 24, [0, 1, 3, 7, 14, np.inf], labels=GAP_BANDS))
        gaps = banded.groupby(["year", "band"], observed=False).size().rename("gaps").reset_index()
        gaps = gaps[gaps["year"].isin(years)]
        gaps["band"] = gaps["band"].astype(str)
        gaps["label"] = gaps["gaps"].map(lambda v: f"{v:,}")
        gap_base = alt.Chart(gaps).encode(
            x=alt.X("band:N", sort=GAP_BANDS, title="Length of untracked period", axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("year:N", sort=years),
            y=alt.Y("gaps:Q", title="Number of untracked periods (count)",
                    scale=alt.Scale(domain=[0, float(gaps["gaps"].max()) * 1.15])),
            tooltip=[alt.Tooltip("year:N", title="Study year"),
                     alt.Tooltip("band:N", title="Length of untracked period"),
                     alt.Tooltip("gaps:Q", title="Number of untracked periods (count)", format=",")])
        gap_bars = gap_base.mark_bar(cornerRadiusEnd=3).encode(
            color=alt.Color("year:N", scale=YEAR_SCALE, legend=YEAR_LEGEND))
        gap_labels = gap_base.mark_text(dy=-7, color=INK, fontSize=12).encode(text="label:N")
        show((gap_bars + gap_labels).properties(height=250), "Number of untracked periods by length, per study year")
    st.caption("Untracked means no GPS record. It does not mean no movement.")

# --------------------------------------------------------------------------- #
# Questionnaire
# --------------------------------------------------------------------------- #
st.subheader("Questionnaire")
st.caption("Always shows both study rounds: rainy (2018, IDs `G...`) and dry (2019, IDs `G_II_...`). No ID is in both.")

Y_LABEL_WIDTH = 190  # same label column on both charts, so their bars start at the same x

rainy = quest["missing"][quest["missing"]["Round"] == "Rainy"].sort_values("missing_pct", ascending=False).copy()
rainy["label"] = rainy["missing_pct"].map(lambda v: f"{v:.0f}%")
rainy["high"] = rainy["missing_pct"] >= 90
n_high = int(rainy["high"].sum())
st.markdown(f"**Rainy round: {n_high} of {len(rainy)} visit questions were almost never answered**")
miss_y = alt.Y("question:N", sort=rainy["question"].tolist(), title="Place asked about",
               axis=alt.Axis(ticks=False, domain=False, labelPadding=8, labelOverlap=False, minExtent=Y_LABEL_WIDTH))
miss_x = alt.X("missing_pct:Q", title="Share of participants with no answer (%)",
               scale=alt.Scale(domain=[0, 108], nice=False),
               axis=alt.Axis(values=[0, 25, 50, 75, 100], grid=True, domain=False, ticks=False))
miss_tips = [alt.Tooltip("question:N", title="Place asked about"),
             alt.Tooltip("missing_pct:Q", title="Share with no answer (%)", format=".1f")]
miss_bars = alt.Chart(rainy).mark_bar(cornerRadiusEnd=4, height={"band": 0.7}).encode(
    y=miss_y, x=miss_x, tooltip=miss_tips,
    color=alt.condition("datum.high", alt.value(BLUE), alt.value(PALE)))
miss_labels = alt.Chart(rainy).mark_text(align="left", dx=6, fontSize=13).encode(
    y=miss_y, x=miss_x, text="label:N",
    color=alt.condition("datum.high", alt.value(INK), alt.value(INK2)))
show((miss_bars + miss_labels).properties(height=alt.Step(28)),
     "Share of rainy-round participants with no answer, per visit question")
st.caption(f"Blue: 90% or more left blank. {quest['rounds'].get('Rainy', 0)} rainy-round participants. "
           f"Dry round ({quest['rounds'].get('Dry', 0)} participants): every question answered.")

compare = quest["removals"].groupby("group").agg(
    participants=("ID", "size"), declared=("declared_h", "median"), unrecorded=("unrecorded_h", "median")).reset_index()
compare["group"] = compare["group"].replace({"Declared a removal": "Said they took it off",
                                             "Declared none": "Said they never took it off"})
compare["row"] = [f"{g} ({n})" for g, n in zip(compare["group"], compare["participants"])]
compare["label"] = [f"{u:,.0f} h with no GPS record   ·   reported off: {d:,.0f} h"
                    for u, d in zip(compare["unrecorded"], compare["declared"])]
st.markdown("**Untracked time is far longer than the time participants said the device was off**")
rem_y = alt.Y("row:N", sort=compare.sort_values("unrecorded", ascending=False)["row"].tolist(),
              title="What participants said (count)",
              axis=alt.Axis(ticks=False, domain=False, labelPadding=8, minExtent=Y_LABEL_WIDTH))
rem_x = alt.X("unrecorded:Q", title="Median untracked time per participant (h)",
              scale=alt.Scale(domain=[0, float(compare["unrecorded"].max()) * 1.75], nice=False),
              axis=alt.Axis(tickCount=5, grid=True, domain=False, ticks=False))
rem_tips = [alt.Tooltip("group:N", title="What participants said"),
            alt.Tooltip("participants:Q", title="Number of participants (count)"),
            alt.Tooltip("unrecorded:Q", title="Median untracked time (h)", format=",.1f"),
            alt.Tooltip("declared:Q", title="Median reported time off (h)", format=",.1f")]
rem_bars = alt.Chart(compare).mark_bar(cornerRadiusEnd=4, height={"band": 0.7}, color=BLUE).encode(
    y=rem_y, x=rem_x, tooltip=rem_tips)
rem_off = alt.Chart(compare).mark_bar(cornerRadiusEnd=2, height={"band": 0.7}, color=INK).encode(
    y=rem_y, x=alt.X("declared:Q"), tooltip=rem_tips)
rem_labels = alt.Chart(compare).mark_text(align="left", dx=6, fontSize=13, color=INK).encode(
    y=rem_y, x=rem_x, text="label:N")
show((rem_bars + rem_off + rem_labels).properties(height=alt.Step(48)),
     "Median untracked time and median reported time off, by what participants said")
st.caption("Blue: time with no GPS record. Dark sliver at the start: time participants said the device was off. "
           "Only participants with both a questionnaire and GPS tracks.")

st.caption("Reference: Pepey A. et al. (2022). Mobility evaluation by GPS tracking in a rural, low-income "
           "population in Cambodia. PLoS ONE 17(5): e0266460. Supplementary tables S1 to S4.")
