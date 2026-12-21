from __future__ import annotations

import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from lib.data import require_datasets
from lib.data_quality import (
    ENV_ORDER, ERROR_COLUMNS, PUBLISHED_ACCURACY, PUBLISHED_POINTS, PUBLISHED_PRECISION, PUBLISHED_TRACKS,
    YEARS, accuracy_data, questionnaire_data, track_quality,
)
from lib.ui import caveat, page_header, sidebar_status

st.set_page_config(page_title="Objective 4: Data Quality", page_icon=":material/fact_check:", layout="wide")
sidebar_status()

page_header(
    "4",
    "Data quality and completeness",
    "How do positional accuracy across environments and dataset completeness limitations "
    "affect the interpretation of the recorded mobility patterns?",
)
caveat()
require_datasets()

# --------------------------------------------------------------------------- #
# Palette: Objective 1 baseline (see docs/design.md), neutrals follow night_mode
# --------------------------------------------------------------------------- #
NIGHT = bool(st.session_state.get("night_mode", False))
INK, INK2, GRID = ("#fafafa", "#b0b8c4", "#30363d") if NIGHT else ("#191919", "#5c646c", "#e4e7ea")
CARD_BG, CARD_BORDER = ("#161b22", "#30363d") if NIGHT else ("#ffffff", "#d8dde3")
PALE = "#4a525c" if NIGHT else "#c9cfd6"
BLUE, ORANGE, YELLOW = "#257de0", "#f47230", "#f2a600"
GREEN = "#0aac23" if NIGHT else "#008a17"
YEAR_COLOR = dict(zip(YEARS, [BLUE, ORANGE]))
ENV_COLOR = dict(zip(ENV_ORDER, [YELLOW, ORANGE, GREEN, BLUE]))
ENV_DASH = dict(zip(ENV_ORDER, [[1, 0], [6, 3], [2, 2], [8, 3, 2, 3]]))

st.markdown(f"""
<style>
.fp-kpis {{ display: grid; gap: 12px; margin: 4px 0 18px; }}
.fp-kpi {{ height: 116px; box-sizing: border-box; padding: 14px 16px; overflow: hidden;
           background: {CARD_BG}; border: 1px solid {CARD_BORDER}; border-radius: 8px; }}
.fp-kpi-label, .fp-kpi-note {{ color: {INK2}; font-size: 0.85rem; white-space: nowrap;
                               overflow: hidden; text-overflow: ellipsis; }}
.fp-kpi-value {{ color: {INK}; font-size: 1.7rem; font-weight: 600; line-height: 1.45;
                 white-space: nowrap; font-variant-numeric: tabular-nums; }}
.fp-section {{ color: {INK}; font-size: 1.5rem; font-weight: 600; line-height: 1.25;
               margin: 2.25rem 0 0.25rem; padding: 0; }}
.fp-subsection {{ color: {INK}; font-size: 1.05rem; font-weight: 600; line-height: 1.35;
                  margin: 1.4rem 0 0.3rem; padding: 0; }}
.fp-panel-title {{ display: flex; align-items: center; gap: 7px; color: {INK}; font-size: 0.95rem;
                   font-weight: 600; line-height: 1.3; margin: 0 0 2px; }}
.fp-panel-dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; flex: 0 0 auto; }}
.fp-legend-block {{ display: flex; flex-direction: column; gap: 4px; margin: 8px 0 14px; }}
.fp-legend {{ display: flex; flex-wrap: wrap; align-items: center; gap: 6px 18px;
              margin: 8px 0 14px; color: {INK2}; font-size: 0.85rem; line-height: 1.2; }}
.fp-legend-block .fp-legend {{ margin: 0; }}
.fp-legend-title {{ color: {INK2}; font-weight: 600; }}
.fp-legend-item {{ display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }}
.fp-legend-swatch {{ display: inline-block; width: 11px; height: 11px; border-radius: 50%; flex: 0 0 auto; }}
.fp-legend-dot {{ display: inline-block; width: 11px; height: 11px; border-radius: 50%; flex: 0 0 auto;
                  border: 1.5px solid {INK2}; box-sizing: border-box; }}
.fp-legend-tick {{ display: inline-block; width: 3px; height: 14px; border-radius: 1px; flex: 0 0 auto;
                   background: {INK}; }}
table.fp-table {{ width: 100%; border-collapse: collapse; margin: 4px 0 18px; }}
table.fp-table th, table.fp-table td {{ border: none !important; border-bottom: 1px solid {GRID} !important;
    padding: 8px 12px 8px 0; text-align: left; vertical-align: top; color: {INK};
    white-space: normal; overflow-wrap: anywhere; font-variant-numeric: tabular-nums; }}
table.fp-table th {{ color: {INK2}; font-weight: 600; }}
</style>
""", unsafe_allow_html=True)


def kpi_row(items: list[tuple[str, str, str]]) -> None:
    """Equal-height KPI boxes: (label, value, note)."""
    boxes = "".join(
        f"<div class='fp-kpi'><div class='fp-kpi-label'>{escape(label)}</div>"
        f"<div class='fp-kpi-value'>{escape(value)}</div><div class='fp-kpi-note'>{escape(note)}</div></div>"
        for label, value, note in items)
    st.markdown(f"<div class='fp-kpis' style='grid-template-columns: repeat({len(items)}, minmax(0, 1fr))'>"
                f"{boxes}</div>", unsafe_allow_html=True)


def html_table(df: pd.DataFrame) -> None:
    """Plain wrapped table, horizontal rules only."""
    head = "".join(f"<th>{escape(str(c))}</th>" for c in df.columns)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in row) + "</tr>"
                   for row in df.itertuples(index=False))
    st.markdown(f"<table class='fp-table'><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>",
                unsafe_allow_html=True)


def section(title: str) -> None:
    st.markdown(f"<h2 class='fp-section'>{escape(title)}</h2>", unsafe_allow_html=True)


def subsection(title: str) -> None:
    st.markdown(f"<h3 class='fp-subsection'>{escape(title)}</h3>", unsafe_allow_html=True)


def panel_title(env: str) -> None:
    st.markdown(
        f"<div class='fp-panel-title'><span class='fp-panel-dot' "
        f"style='background:{escape(ENV_COLOR[env])}'></span><span>{escape(env)}</span></div>",
        unsafe_allow_html=True)


def device_key() -> None:
    env_items = "".join(
        f"<span class='fp-legend-item'><span class='fp-legend-swatch' "
        f"style='background:{escape(ENV_COLOR[env])}'></span><span>{escape(env)}</span></span>"
        for env in ENV_ORDER)
    st.markdown(
        "<div class='fp-legend-block'>"
        "<div class='fp-legend' role='list' aria-label='GPS device chart symbols'>"
        "<span class='fp-legend-item'><span class='fp-legend-dot'></span><span>One GPS device</span></span>"
        "<span class='fp-legend-item'><span class='fp-legend-tick'></span><span>Mean of all devices</span></span>"
        "</div>"
        "<div class='fp-legend' role='list' aria-label='Test environment colors'>"
        "<span class='fp-legend-title'>Test environment</span>"
        f"{env_items}</div></div>", unsafe_allow_html=True)


def style(chart):
    return (chart.configure(background="transparent", padding={"left": 8, "right": 28, "top": 8, "bottom": 8})
            .configure_axis(gridColor=GRID, domainColor=GRID, tickColor=GRID, labelColor=INK2, titleColor=INK2,
                            labelFontSize=13, titleFontSize=13, titleFontWeight="normal", labelLimit=220)
            .configure_view(stroke=None)
            .configure_legend(labelColor=INK, titleColor=INK2, orient="top", labelFontSize=13, titleFontSize=13,
                              labelLimit=0))


def show(chart, alt_text: str) -> None:
    st.altair_chart(style(chart), width="stretch", alt=alt_text)


def pct(part: float, whole: float) -> float:
    return 100.0 * part / whole if whole else float("nan")


acc = accuracy_data()
tq = track_quality()

# --------------------------------------------------------------------------- #
# Control: study period only
# --------------------------------------------------------------------------- #
period = st.segmented_control("Study period", ["All", *YEARS], default="All") or "All"
years = YEARS if period == "All" else [period]
scope = " and ".join(YEARS) + " combined" if period == "All" else period
quest = questionnaire_data(tuple(years))

error = acc["summary"]["Accuracy"]
precision = acc["summary"]["Precision"]
track = tq["track"][tq["track"]["year"].isin(years)]
person = tq["person"][tq["person"]["year"].isin(years)]
holes = tq["holes"][tq["holes"]["year"].isin(years)]
gap_totals = tq["gap_totals"][tq["gap_totals"]["year"].isin(years)]
files = tq["files"][tq["files"]["year"].isin(years)]
n_records = int(files["records"].sum())
recorded_h, unrecorded_h = float(gap_totals["recorded_h"].sum()), float(gap_totals["unrecorded_h"].sum())
tracks_with_hole = int((track["holes"] > 0).sum())
under_half = int((track["coverage_pct"] < 50).sum())
lu_share = tq["shares"]["Land use"]
lu_share = lu_share[lu_share["year"].isin(years)].groupby("category", observed=False)[["records", "hours"]].sum()
unclassified_records, unclassified_hours = int(lu_share.loc["0", "records"]), float(lu_share.loc["0", "hours"])

# --------------------------------------------------------------------------- #
# Overview information
# --------------------------------------------------------------------------- #
section("Overview information")
st.caption(f"{scope}. One row is one processed movement segment, not a person, a full trip, or a raw GPS point.")
kpi_row([
    ("Total movement segments", f"{n_records:,}", "0 removed by this project"),
    ("Total tracked IDs", f"{len(person):,}", "no overlap" if len(years) > 1 else ""),
    ("Total recorded hours", f"{recorded_h:,.0f} h", "Sum of segment durations"),
    ("Total untracked hours", f"{unrecorded_h:,.0f} h", "Gaps over 5 minutes inside tracks"),
])


def summary_table() -> pd.DataFrame:
    worst_gap = max(
        float((acc["summary"][m].loc[[*ENV_ORDER, "All"], ERROR_COLUMNS].round(1) - p).abs().to_numpy().max())
        for m, p in (("Accuracy", PUBLISHED_ACCURACY), ("Precision", PUBLISHED_PRECISION)))
    logged = int(PUBLISHED_POINTS.loc[years, "logged"].sum())
    analysed = int(PUBLISHED_POINTS.loc[years, "analysed"].sum())
    if "2018" in years:
        rainy_missing = quest["missing"][quest["missing"]["Round"] == "Rainy"]["missing_pct"]
        missing_label = "Unanswered places asked about, rainy round"
        missing_value = f"{rainy_missing.min():.0f}% to {rainy_missing.max():.0f}% per place asked about"
        missing_value += " (dry round: 0%)" if "2019" in years else ""
    else:
        dry_missing = quest["missing"][quest["missing"]["Round"] == "Dry"]["missing_pct"]
        missing_label = "Unanswered places asked about, dry round"
        missing_value = f"{dry_missing.min():.0f}% to {dry_missing.max():.0f}% per place asked about"
    rows = [
        ("Positional accuracy", "Mean positional error by environment",
         ", ".join(f"{e} {error.loc[e, 'mean (m)']:.1f} m" for e in ENV_ORDER), "Recalculated"),
        ("Positional accuracy", "Coordinate units and distance method",
         "Decimal degrees (WGS84 assumed), haversine distance", "Recalculated"),
        ("Positional accuracy", "Largest difference from the published tables (S2, S3)",
         f"{worst_gap:.1f} (m or percentage points)", "Recalculated vs published"),
        ("Missing values", "Empty cells in the track files",
         f"{int(tq['columns']['missing'].sum())} of {tq['checks']['records'] * len(tq['columns']):,} (all files)",
         "Recalculated"),
        ("Missing values", missing_label, missing_value, "Recalculated"),
        ("Unclassified", "Movement segments with land use '0'",
         f"{unclassified_records:,} ({pct(unclassified_records, n_records):.2f}% of segments, "
         f"{pct(unclassified_hours, recorded_h):.2f}% of recorded hours). Kept as their own category.", "Recalculated"),
        ("Coverage", "GPS points removed by the authors before release",
         f"{logged - analysed:,} of {logged:,} logged points ({pct(logged - analysed, logged):.0f}%)", "Published (S1)"),
        ("Coverage", "Tracks with an untracked period (gap over 5 minutes)",
         f"{tracks_with_hole} of {len(track)} ({pct(tracks_with_hole, len(track)):.0f}%)", "Recalculated"),
        ("Coverage", "Untracked vs recorded hours inside tracks",
         f"{unrecorded_h:,.0f} h vs {recorded_h:,.0f} h", "Recalculated"),
        ("Record counts", "Segments in released files vs points analysed in the paper",
         f"{n_records:,} vs {analysed:,} (difference {n_records - analysed:,})", "Recalculated vs published"),
        ("Record counts", "Segments removed by this project",
         f"0 of {n_records:,}. Filtered and unfiltered counts are the same.", "Recalculated"),
    ]
    return pd.DataFrame(rows, columns=["Topic", "Measure", "Value", "Source"])


section("Data quality summary")
html_table(summary_table())
st.caption("Recalculated: from the released files. Published: Pepey et al. (2022).")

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


section("Positional accuracy")
st.caption("GPS test at one fixed point per environment. Positional error: distance from a fix to the true point. "
           "Not filtered by study period.")
kpi_row([(env, f"{error.loc[env, 'mean (m)']:.1f} m",
          f"{error.loc[env, '% within 10 m']:.0f}% of fixes within 10 m") for env in ENV_ORDER])

subsection("Where the fixes fall around the true point")
panels = st.columns(len(ENV_ORDER))
for panel, env in zip(panels, ENV_ORDER):
    with panel:
        panel_title(env)
        show(scatter_panel(env), f"Scatter of test fixes around the true point in {env}")
st.caption("Cross: true point. Rings: 5, 10 and 20 m from it. Sample of 1,500 fixes per panel, view cut at 45 m.")

left, right = st.columns(2, gap="large")
with left:
    subsection("Share of fixes within a given distance")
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

with right:
    subsection("Mean positional error, recalculated vs published")
    order = [*ENV_ORDER, "All"]
    val = pd.DataFrame({"Environment": order, "recalculated": error.loc[order, "mean (m)"].to_numpy(),
                        "published": PUBLISHED_ACCURACY.loc[order, "mean (m)"].to_numpy()})
    val["label"] = val["recalculated"].map(lambda v: f"{v:.1f} m")
    y_val = alt.Y("Environment:N", sort=order, title="Test environment", axis=alt.Axis(ticks=False, domain=False))
    val_tips = [alt.Tooltip("Environment:N", title="Test environment"),
                alt.Tooltip("recalculated:Q", title="Recalculated error (m)", format=".2f"),
                alt.Tooltip("published:Q", title="Published error (m)", format=".2f")]
    val_bars = alt.Chart(val).mark_bar(cornerRadiusEnd=4, height=28).encode(
        y=y_val,
        x=alt.X("recalculated:Q", title="Positional error (m)", scale=alt.Scale(
            domain=[0, float(val[["recalculated", "published"]].to_numpy().max()) * 1.2], nice=False)),
        color=alt.condition(
            alt.datum.Environment != "All",
            alt.Color("Environment:N", scale=alt.Scale(
                domain=ENV_ORDER, range=[ENV_COLOR[e] for e in ENV_ORDER]),
                legend=alt.Legend(title="Test environment", symbolType="square")),
            alt.value(INK2)),
        tooltip=val_tips)
    val_ticks = alt.Chart(val).mark_tick(color=INK, thickness=3, size=40).encode(
        y=y_val, x="published:Q", tooltip=val_tips)
    val_labels = alt.Chart(val).mark_text(align="left", dx=9, color=INK, fontSize=13).encode(
        y=y_val, x="recalculated:Q", text="label:N")
    show((val_bars + val_ticks + val_labels).properties(height=330),
         "Recalculated and published mean positional error by environment")
    st.caption("Bar: recalculated. Dark tick: published (S2 Table, Pepey et al. 2022).")

subsection("Mean positional error of each GPS device")
device_key()
y_env = alt.Y("Environment:N", sort=ENV_ORDER, title="Test environment", axis=alt.Axis(ticks=False, domain=False))
dots = alt.Chart(acc["device"]).mark_circle(size=150, opacity=0.9, stroke=CARD_BG, strokeWidth=2).encode(
    y=y_env,
    x=alt.X("accuracy_mean_m:Q", title="Positional error (m)",
            scale=alt.Scale(domain=[0, float(acc["device"]["accuracy_mean_m"].max()) * 1.1], nice=False)),
    color=alt.Color("Environment:N", scale=ENV_SCALE, legend=None),
    tooltip=[alt.Tooltip("Environment:N", title="Test environment"), alt.Tooltip("Device:N", title="GPS device"),
             alt.Tooltip("accuracy_mean_m:Q", title="Positional error (m)", format=".1f"),
             alt.Tooltip("fixes:Q", title="Number of fixes (count)", format=",")])
pooled = pd.DataFrame({"Environment": ENV_ORDER, "mean_m": error.loc[ENV_ORDER, "mean (m)"].to_numpy()})
ticks = alt.Chart(pooled).mark_tick(color=INK, thickness=3, size=34).encode(
    y=y_env, x="mean_m:Q", tooltip=[alt.Tooltip("mean_m:Q", title="Positional error (m)", format=".1f")])
show((dots + ticks).properties(height=60 + 46 * len(ENV_ORDER)),
     "Mean positional error of each tested device, grouped by environment")

subsection("Accuracy and precision by environment")
html_table(pd.DataFrame({
    "Test environment": order,
    "Accuracy, recalculated (m)": [f"{error.loc[e, 'mean (m)']:.1f}" for e in order],
    "Accuracy, published (m)": [f"{PUBLISHED_ACCURACY.loc[e, 'mean (m)']:.1f}" for e in order],
    "Precision, recalculated (m)": [f"{precision.loc[e, 'mean (m)']:.1f}" for e in order],
    "Precision, published (m)": [f"{PUBLISHED_PRECISION.loc[e, 'mean (m)']:.1f}" for e in order],
}))
st.caption("Accuracy: mean distance to the true point. Precision: mean distance to the average of all fixes.")

# --------------------------------------------------------------------------- #
# Tracking coverage
# --------------------------------------------------------------------------- #
GAP_BANDS = ["Under 1 day", "1 to 3 days", "3 to 7 days", "1 to 2 weeks", "Over 2 weeks"]
YEAR_SCALE = alt.Scale(domain=years, range=[YEAR_COLOR[y] for y in years])
YEAR_LEGEND = alt.Legend(title="Study year", symbolType="square")

section("Tracking coverage")
st.caption(f"{scope}. Untracked period: a gap of more than 5 minutes between two segments of the same track.")
median_gap = f"median {holes['hole_h'].median() / 24:.1f} days" if len(holes) else "none in this selection"
kpi_row([
    ("Total tracks", f"{len(track):,}", f"{sum(PUBLISHED_TRACKS[y] for y in years)} in published S4 Table"),
    ("Tracks with an untracked period", f"{pct(tracks_with_hole, len(track)):.0f}%",
     f"{tracks_with_hole} of {len(track)} tracks"),
    ("Tracks less than half recorded", f"{pct(under_half, len(track)):.0f}%", f"{under_half} of {len(track)} tracks"),
    ("Untracked periods over 1 day", f"{int((holes['hole_h'] > 24).sum()):,}", f"of {len(holes):,}, {median_gap}"),
])

left, right = st.columns(2, gap="large")
with left:
    subsection("Recorded and untracked time inside tracks")
    totals = (gap_totals.groupby("year")[["recorded_h", "unrecorded_h"]].sum()
              .reindex(years).fillna(0).rename_axis("year").reset_index())
    time_long = totals.melt("year", ["recorded_h", "unrecorded_h"], var_name="kind", value_name="hours")
    kinds = ["Recorded", "Untracked"]
    time_long["kind"] = time_long["kind"].map({"recorded_h": kinds[0], "unrecorded_h": kinds[1]})
    time_long["share"] = time_long["hours"] / time_long.groupby("year")["hours"].transform("sum") * 100
    time_long["kind_order"] = time_long["kind"].map({k: i for i, k in enumerate(kinds)})
    time_long = time_long.sort_values(["year", "kind_order"]).reset_index(drop=True)
    time_long["mid_pct"] = time_long.groupby("year")["share"].cumsum() - time_long["share"] / 2
    time_long["label"] = time_long["share"].map(lambda v: f"{v:.0f}%" if v >= 8 else "")
    share_scale = alt.Scale(domain=kinds, range=[BLUE, PALE])
    time_base = alt.Chart(time_long).encode(
        y=alt.Y("year:N", sort=years, title="Study year", axis=alt.Axis(ticks=False, domain=False)),
        x=alt.X("share:Q", title="Share of track time (%)", stack="zero",
                scale=alt.Scale(domain=[0, 100], nice=False),
                axis=alt.Axis(values=[0, 25, 50, 75, 100], grid=True, domain=False, ticks=False)),
        color=alt.Color("kind:N", scale=share_scale, legend=alt.Legend(title="Type of time")),
        order=alt.Order("kind_order:Q"),
        tooltip=[alt.Tooltip("year:N", title="Study year"), alt.Tooltip("kind:N", title="Type of time"),
                 alt.Tooltip("hours:Q", title="Duration (h)", format=",.0f"),
                 alt.Tooltip("share:Q", title="Share of track time (%)", format=".0f")])
    share_bars = time_base.mark_bar(cornerRadius=2)
    share_labels = alt.Chart(time_long).mark_text(align="center", baseline="middle", fontSize=12).encode(
        y=alt.Y("year:N", sort=years),
        x=alt.X("mid_pct:Q", scale=alt.Scale(domain=[0, 100], nice=False)),
        text="label:N",
        color=alt.condition(alt.datum.kind == kinds[0], alt.value("#ffffff"), alt.value(INK)))
    show((share_bars + share_labels).properties(height=250),
         "Recorded and untracked share of track time inside tracks, by study year")
    st.caption("Each bar sums to 100% of track time for that study year. Tooltip shows hours and share.")

with right:
    subsection("Number of untracked periods by length")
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
section("Questionnaire")

subsection("Tracked IDs with a questionnaire and with GPS tracks")
html_table(quest["link"].set_index("Study period").T.reset_index(names="Group of IDs"))

Y_LABEL_WIDTH = 190  # same label column on both charts, so their bars start at the same x

shown_round = "Rainy" if "2018" in years else "Dry"
missing = (quest["missing"][quest["missing"]["Round"] == shown_round]
           .sort_values("missing_pct", ascending=False).copy())
missing["label"] = missing["missing_pct"].map(lambda v: f"{v:.0f}%")
missing["high"] = missing["missing_pct"] >= 90
n_high = int(missing["high"].sum())
subsection(f"{shown_round} round: {n_high} of {len(missing)} places asked about had almost all answers missing")
miss_y = alt.Y("question:N", sort=missing["question"].tolist(), title="Place asked about",
               axis=alt.Axis(ticks=False, domain=False, labelPadding=8, labelOverlap=False, minExtent=Y_LABEL_WIDTH))
miss_x = alt.X("missing_pct:Q", title="Share of participants with no answer (%)",
               scale=alt.Scale(domain=[0, 108], nice=False),
               axis=alt.Axis(values=[0, 25, 50, 75, 100], grid=True, domain=False, ticks=False))
miss_tips = [alt.Tooltip("question:N", title="Place asked about"),
             alt.Tooltip("missing_pct:Q", title="Share with no answer (%)", format=".1f")]
miss_bars = alt.Chart(missing).mark_bar(cornerRadiusEnd=4, height={"band": 0.7}).encode(
    y=miss_y, x=miss_x, tooltip=miss_tips,
    color=alt.condition("datum.high", alt.value(BLUE), alt.value(PALE)))
miss_labels = alt.Chart(missing).mark_text(align="left", dx=6, fontSize=13).encode(
    y=miss_y, x=miss_x, text="label:N",
    color=alt.condition("datum.high", alt.value(INK), alt.value(INK2)))
show((miss_bars + miss_labels).properties(height=alt.Step(28)),
     f"Share of {shown_round.lower()}-round participants with no answer, per place asked about")

rf = quest["removal_facts"]
subsection("Did participants say they took the GPS device off?")
kpi_row([
    ("Took it off at least once", f"{pct(rf['with_removal'], rf['participants']):.0f}%",
     f"{rf['with_removal']} of {rf['participants']} participants"),
    ("Median reported time off", f"{rf['median_declared_h']:.0f} h", f"Longest: {rf['max_declared_h']:.0f} h"),
    ("Never took it off, over 1 day untracked", f"{rf['none_over_24h']}",
     f"of {rf['none_total']} who reported no removal"),
])

removals_matched = quest["removals"].copy()
removals_matched["covered_h"] = np.minimum(removals_matched["declared_h"], removals_matched["unrecorded_h"])
removals_matched["unexplained_h"] = removals_matched["unrecorded_h"] - removals_matched["covered_h"]
compare = removals_matched.groupby("group").agg(
    participants=("ID", "size"),
    covered=("covered_h", "sum"),
    unexplained=("unexplained_h", "sum"),
    unrecorded=("unrecorded_h", "sum"),
    declared=("declared_h", "sum"),
).reset_index()
compare["group"] = compare["group"].replace({"Declared a removal": "Said they took it off",
                                             "Declared none": "Said they never took it off"})
compare["explained_pct"] = np.where(
    compare["unrecorded"] > 0, compare["covered"] / compare["unrecorded"] * 100, 0.0)
compare = compare.sort_values("explained_pct", ascending=False).reset_index(drop=True)
compare["row"] = [f"{g} ({n})" for g, n in zip(compare["group"], compare["participants"])]
compare["label"] = [f"{e:.1f}% explained   ·   {c:,.0f} of {u:,.0f} h untracked"
                    for e, c, u in zip(compare["explained_pct"], compare["covered"], compare["unrecorded"])]
min_tip_pct = 1.0
compare["covered_visual_pct"] = np.where(
    compare["covered"] > 0, np.minimum(np.maximum(compare["explained_pct"], min_tip_pct), 100.0), 0.0)
compare["unexplained_visual_pct"] = 100.0 - compare["covered_visual_pct"]
segments = pd.concat([
    compare.assign(kind="Untracked", share=compare["unexplained_visual_pct"],
                   segment_h=compare["unexplained"], kind_order=0),
    compare.assign(kind="Reported device off", share=compare["covered_visual_pct"],
                   segment_h=compare["covered"], kind_order=1),
], ignore_index=True)
covered_total = float(removals_matched["covered_h"].sum())
unrecorded_total = float(removals_matched["unrecorded_h"].sum())
overall_explained_pct = covered_total / unrecorded_total * 100 if unrecorded_total else 0.0
subsection("Untracked time vs time participants said the device was off")
rem_y = alt.Y("row:N", sort=compare["row"].tolist(), title="What participants said (count)",
              axis=alt.Axis(ticks=False, domain=False, labelPadding=8, minExtent=Y_LABEL_WIDTH))
rem_x = alt.X("share:Q", title="Share of untracked time (%)", stack="zero",
              scale=alt.Scale(domain=[0, 100], nice=False),
              axis=alt.Axis(values=[0, 25, 50, 75, 100], grid=True, domain=False, ticks=False))
rem_scale = alt.Scale(domain=["Reported device off", "Untracked"], range=[INK2, BLUE])
rem_tips = [alt.Tooltip("group:N", title="What participants said"),
            alt.Tooltip("participants:Q", title="Number of participants (count)"),
            alt.Tooltip("kind:N", title="Type of time"),
            alt.Tooltip("segment_h:Q", title="Hours in this segment (h)", format=",.0f"),
            alt.Tooltip("unrecorded:Q", title="Total untracked time (h)", format=",.0f"),
            alt.Tooltip("declared:Q", title="Total declared reported off (h)", format=",.0f"),
            alt.Tooltip("covered:Q", title="Reported off counted against untracked (h)", format=",.0f"),
            alt.Tooltip("unexplained:Q", title="Untracked not explained (h)", format=",.0f"),
            alt.Tooltip("explained_pct:Q", title="Explained share of untracked time (%)", format=".1f")]
rem_base = alt.Chart(segments).encode(
    y=rem_y, x=rem_x, tooltip=rem_tips,
    color=alt.Color("kind:N", scale=rem_scale, legend=alt.Legend(title="Type of time")),
    order=alt.Order("kind_order:Q"))
rem_bars = rem_base.mark_bar(cornerRadius=2)
compare["label_x"] = 0.0
rem_labels = alt.Chart(compare).mark_text(align="left", dx=8, fontSize=12, color="#ffffff").encode(
    y=rem_y,
    x=alt.X("label_x:Q", scale=alt.Scale(domain=[0, 100], nice=False)),
    text="label:N")
show((rem_bars + rem_labels).properties(height=alt.Step(48)),
     "Share of untracked time explained by reported device-off time versus unexplained untracked time, "
     "by what participants said")
st.caption(f"Across all {len(removals_matched):,} matched participants: {covered_total:,.0f} h reported device off, "
           f"capped at untracked time, explains {overall_explained_pct:.2f}% of {unrecorded_total:,.0f} h untracked. "
           "Untracked segment is the remaining untracked time not explained by reported removals. "
           "Only participants with both a questionnaire and GPS tracks.")

st.caption("Reference: Pepey A. et al. (2022). Mobility evaluation by GPS tracking in a rural, low-income "
           "population in Cambodia. PLoS ONE 17(5): e0266460. Supplementary tables S1 to S4.")
