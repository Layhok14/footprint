"""Objective 4 — data quality, positional accuracy and completeness.

Layout follows the dashboard design: an inline filter toolbar, a KPI metric
row, a master-detail participant directory, then analytical tabs. All numbers
come from ``lib.data_quality``, which mirrors ``Objective4_Data_Quality.ipynb``.

Colour rules (checked with the dataviz palette validator):
- Environments reuse the land-use hues of Objective 2 (forest = green,
  plantation = blue, house = red like built-up areas, open space = yellow like
  fields). The light set passes all-pairs; no four-hue set passes on the dark
  surface, so every environment chart also names the environment in an axis,
  a panel title or a line dash, never by colour alone.
- Recalculated values are blue, published reference values are grey.
"""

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
    ENV_ORDER, ERROR_COLUMNS, HOLE_HOURS, LU_LABEL, PUBLISHED_ACCURACY, PUBLISHED_OPTIMAL_TRACKS,
    PUBLISHED_POINTS, PUBLISHED_PRECISION, PUBLISHED_TRACKS, YEARS, accuracy_data,
    compare_with_published, questionnaire_data, track_quality,
)
from lib.ui import caveat, page_header, sidebar_status

st.set_page_config(page_title="Objective 4 — Data Quality", page_icon=":material/fact_check:", layout="wide")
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
# Palette: follows the shared night-mode toggle when the sidebar provides one
# --------------------------------------------------------------------------- #
NIGHT = bool(st.session_state.get("night_mode", False))
INK, INK2, GRID = ("#fafafa", "#b6bcc4", "#30363d") if NIGHT else ("#191919", "#666666", "#e6e6e6")
SURFACE = "#161b22" if NIGHT else "#ffffff"
PALE = "#3a424d" if NIGHT else "#dcdfe3"
BLUE, ORANGE = ("#338ced", "#e76624") if NIGHT else ("#257de0", "#f47230")
PUBLISHED_GREY = "#8b949e" if NIGHT else "#8a8a8a"
ENV_COLOR = dict(zip(ENV_ORDER, ["#d28e05", "#eb6263", "#0aac23", "#338ced"] if NIGHT
                     else ["#f2a600", "#ec4647", "#008a17", "#257de0"]))
ENV_DASH = dict(zip(ENV_ORDER, [[1, 0], [6, 3], [2, 2], [8, 3, 2, 3]]))
YEAR_COLOR = dict(zip(YEARS, [BLUE, ORANGE]))
RECALCULATED, PUBLISHED = "Recalculated (this project)", "Published (Pepey et al. 2022)"


def style(chart):
    return (chart.configure(background="transparent")
            .configure_axis(gridColor=GRID, domainColor=GRID, tickColor=GRID, labelColor=INK2, titleColor=INK2,
                            labelFontSize=13, titleFontSize=13, titleFontWeight="normal")
            .configure_view(stroke=None)
            .configure_title(color=INK, fontSize=14, anchor="start")
            .configure_legend(labelColor=INK, titleColor=INK2, orient="top", labelFontSize=13))


def show(chart, alt_text: str, **kwargs) -> None:
    st.altair_chart(style(chart), width="stretch", alt=alt_text, **kwargs)


def source(text: str) -> None:
    st.caption(f":material/database: {text}")


def pct(part: float, whole: float) -> float:
    return 100.0 * part / whole if whole else float("nan")


acc = accuracy_data()
tq = track_quality()
quest = questionnaire_data()

# --------------------------------------------------------------------------- #
# 1. Inline filter toolbar
# --------------------------------------------------------------------------- #
with st.container(border=True):
    toolbar = st.columns([1.3, 1, 1.9, 1.1], gap="medium", vertical_alignment="bottom")
    id_query = toolbar[0].text_input(
        "Participant ID search", placeholder="e.g. G091 or G_II_1",
        help="Substring match. Filters the participant directory below.",
    ).strip()
    period = toolbar[1].segmented_control(
        "Study period", ["All", *YEARS], default="All",
        help="Applies to everything computed from the movement-segment files. "
             "2018 is the rainy-season round and 2019 the dry-season round; they hold different participants.",
    ) or "All"
    environments = toolbar[2].pills(
        "Test environment", ENV_ORDER, selection_mode="multi", default=ENV_ORDER,
        help="Applies to the positional-accuracy charts.",
    ) or ENV_ORDER
    measure = toolbar[3].segmented_control(
        "Error measure", ["Accuracy", "Precision"], default="Accuracy",
        help="Accuracy: distance from each fix to the reference point. "
             "Precision: distance from each fix to the centroid of all fixes in that environment.",
    ) or "Accuracy"

years = YEARS if period == "All" else [period]
environments = [env for env in ENV_ORDER if env in environments]
error = acc["summary"][measure]
published_error = PUBLISHED_ACCURACY if measure == "Accuracy" else PUBLISHED_PRECISION
reference_name = "reference point" if measure == "Accuracy" else "environment centroid"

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
# 2. KPI metric row
# --------------------------------------------------------------------------- #
best, worst = error.loc[ENV_ORDER, "mean (m)"].idxmin(), error.loc[ENV_ORDER, "mean (m)"].idxmax()
kpi = st.columns(4)
kpi[0].metric(f"Mean GPS {measure.lower()} error", f"{error.loc['All', 'mean (m)']:.1f} m",
              f"{error.loc[best, 'mean (m)']:.1f} to {error.loc[worst, 'mean (m)']:.1f} m by environment",
              delta_color="off", delta_arrow="off", border=True,
              help=f"Mean distance from each test fix to the {reference_name}, all {acc['facts']['fixes']:,} fixes. Recalculated.")
kpi[1].metric("Movement segments", f"{n_records:,}", "0 removed by this project",
              delta_color="off", delta_arrow="off", border=True,
              help="Records in the released track files for the selected study period. No record is excluded; problems are flagged.")
kpi[2].metric("Tracks with a hole", f"{pct(tracks_with_hole, len(track)):.0f}%",
              f"{tracks_with_hole} of {len(track)} tracks", delta_color="off", delta_arrow="off", border=True,
              help="Tracks with at least one gap of more than 5 minutes between consecutive records. Nearly all holes last more than a day.")
kpi[3].metric("Unrecorded time inside tracks", f"{unrecorded_h:,.0f} h", f"vs {recorded_h:,.0f} h recorded",
              delta_color="off", delta_arrow="off", border=True,
              help="Sum of all gaps between consecutive records of the same track, compared with the sum of Duration_h.")

st.info(
    f"**Main finding for this selection:** the files have no empty cell, yet "
    f"**{pct(tracks_with_hole, len(track)):.0f}% of tracks contain a multi-day hole** and "
    f"**{pct(under_half, len(track)):.0f}%** are less than half recorded. Positional error grows from about "
    f"**{error.loc[best, 'mean (m)']:.0f} m** ({best.lower()}) to **{error.loc[worst, 'mean (m)']:.0f} m** "
    f"({worst.lower()}), which is as large as a typical movement segment ({tq['checks']['median_length_m']:.0f} m).",
    icon=":material/insights:",
)

# --------------------------------------------------------------------------- #
# 3. Master-detail participant directory
# --------------------------------------------------------------------------- #
st.subheader("Participant directory", help="Recording coverage of each participant-release pair. Charts for all tracks are in the Tracking coverage tab.")
directory = person.merge(quest["removals"][["ID", "Removals", "declared_h"]], on="ID", how="left")
if id_query:
    directory = directory[directory["ID"].str.contains(id_query, case=False, regex=False)]
directory = directory.sort_values(["year", "ID"]).reset_index(drop=True)
st.caption(f"{len(directory)} participant-release pairs. Select a row to open that participant's coverage detail. "
           "2018 and 2019 IDs are different ID series and are never linked.")
picked = st.dataframe(
    directory[["ID", "year", "tracks", "records", "recorded_days", "span_days", "coverage_pct", "holes",
               "unrecorded_h", "unclassified", "Removals"]],
    hide_index=True, width="stretch", height=248, on_select="rerun", selection_mode="single-row",
    key="quality_directory",
    column_config={
        "year": st.column_config.TextColumn("Study period"),
        "tracks": st.column_config.NumberColumn("Tracks"),
        "records": st.column_config.NumberColumn("Segments", format="localized"),
        "recorded_days": st.column_config.NumberColumn("Recorded (days)", format="%.1f"),
        "span_days": st.column_config.NumberColumn("Track span (days)", format="%.1f",
                                                   help="Sum over the participant's tracks of last End − first Start."),
        "coverage_pct": st.column_config.ProgressColumn("Coverage", format="%.0f%%", min_value=0, max_value=100,
                                                        help="Recorded days ÷ track span."),
        "holes": st.column_config.NumberColumn("Holes"),
        "unrecorded_h": st.column_config.NumberColumn("Unrecorded (h)", format="%.0f"),
        "unclassified": st.column_config.NumberColumn("LU '0' segments", format="localized"),
        "Removals": st.column_config.NumberColumn("Declared removals",
                                                  help="From the questionnaire; blank when the ID has no questionnaire row."),
    })
rows = picked["selection"]["rows"]
if not rows:
    st.caption(":material/touch_app: No participant selected.")
else:
    chosen = directory.iloc[rows[0]]
    with st.container(border=True):
        st.markdown(f"**Selected participant: `{chosen['ID']}`** · study period {chosen['year']}")
        detail = st.columns(4)
        detail[0].metric("Recorded time", f"{chosen['recorded_days']:.1f} days",
                         f"{chosen['records']:,} segments", delta_color="off", delta_arrow="off", border=True)
        detail[1].metric("Coverage of track span", f"{chosen['coverage_pct']:.0f}%",
                         f"span {chosen['span_days']:.1f} days", delta_color="off", delta_arrow="off", border=True)
        detail[2].metric("Unrecorded inside tracks", f"{chosen['unrecorded_h']:,.0f} h",
                         f"{int(chosen['holes'])} hole(s)", delta_color="off", delta_arrow="off", border=True)
        declared = ("no questionnaire row" if pd.isna(chosen["Removals"])
                    else f"{int(chosen['Removals'])} removal(s), {chosen['declared_h']:.1f} h")
        detail[3].metric("Declared without device", declared.split(",")[-1].strip() if "," in declared else "—",
                         declared.split(",")[0], delta_color="off", delta_arrow="off", border=True,
                         help="Declared removals × average removal length, from the questionnaire.")

        own_tracks = tq["track"][tq["track"]["ID"] == chosen["ID"]]
        own_blocks = tq["blocks"][tq["blocks"]["ID"] == chosen["ID"]]
        y_track = alt.Y("track_id:N", title=None, sort=own_tracks["track_id"].tolist(),
                        axis=alt.Axis(ticks=False, domain=False))
        x_max = float(max(own_tracks["last_end"].max(), 1))
        span_bars = alt.Chart(own_tracks).mark_bar(color=PALE, height=16, cornerRadius=3).encode(
            x=alt.X("first_start:Q", title="days since the track's own day 0",
                    scale=alt.Scale(domain=[0, x_max])), x2="last_end:Q", y=y_track)
        block_bars = alt.Chart(own_blocks).mark_bar(color=YEAR_COLOR[chosen["year"]], height=16).encode(
            x="start:Q", x2="end:Q", y=y_track,
            tooltip=[alt.Tooltip("track_id:N", title="Track"),
                     alt.Tooltip("start:Q", title="Recorded from day", format=".2f"),
                     alt.Tooltip("end:Q", title="to day", format=".2f")])
        show((span_bars + block_bars).properties(height=70 + 34 * len(own_tracks)),
             f"Recorded and unrecorded time in the tracks of participant {chosen['ID']}")
        st.dataframe(
            own_tracks[["track_id", "records", "recorded_days", "span_days", "coverage_pct", "holes", "length_km"]],
            hide_index=True, width="stretch", column_config={
                "track_id": "Track", "records": st.column_config.NumberColumn("Segments", format="localized"),
                "recorded_days": st.column_config.NumberColumn("Recorded (days)", format="%.2f"),
                "span_days": st.column_config.NumberColumn("Span (days)", format="%.2f"),
                "coverage_pct": st.column_config.ProgressColumn("Coverage", format="%.0f%%", min_value=0, max_value=100),
                "holes": "Holes", "length_km": st.column_config.NumberColumn("Length (km)", format="%.1f")})
        st.caption("Coloured = recorded, pale = no record. Unrecorded time is not time without movement.")

# --------------------------------------------------------------------------- #
# 4. Analytical tabs
# --------------------------------------------------------------------------- #
tabs = st.tabs(["Overview", "Positional accuracy", "Completeness", "Tracking coverage",
                "Questionnaire", "Reconciliation and methods"])


# --------------------------------------------------------------------------- #
# Tab 1 — Overview
# --------------------------------------------------------------------------- #
def overview_table() -> pd.DataFrame:
    worst_gap = max(
        float((acc["summary"][m].loc[[*ENV_ORDER, "All"], ERROR_COLUMNS].round(1) - p).abs().to_numpy().max())
        for m, p in (("Accuracy", PUBLISHED_ACCURACY), ("Precision", PUBLISHED_PRECISION)))
    logged = int(PUBLISHED_POINTS.loc[years, "logged"].sum())
    analysed = int(PUBLISHED_POINTS.loc[years, "analysed"].sum())
    rainy = quest["missing"][quest["missing"]["Round"] == "Rainy"]["missing_pct"]
    long_share = tq["shares"]["Length of the record"]
    long_share = long_share[long_share["year"].isin(years)].groupby("category", observed=False)[["records", "hours"]].sum()
    long_rows = ["5 min to 1 h", "over 1 h"]
    rows = [
        ("Positional accuracy", "Mean accuracy error by environment",
         ", ".join(f"{e} {acc['summary']['Accuracy'].loc[e, 'mean (m)']:.1f} m" for e in ENV_ORDER), "Recalculated"),
        ("Positional accuracy", "Largest difference from published S2 / S3 tables",
         f"{worst_gap:.1f} (m or percentage points)", "Recalculated vs published"),
        ("Missingness", "Empty cells in the track files",
         f"{int(tq['columns']['missing'].sum())} of {tq['checks']['records'] * len(tq['columns']):,} (all files)", "Recalculated"),
        ("Missingness", "Unanswered visit questions, rainy round",
         f"{rainy.min():.0f}% to {rainy.max():.0f}% per question (dry round: 0%)", "Recalculated"),
        ("Unclassified", "LU '0' records",
         f"{unclassified_records:,} ({pct(unclassified_records, n_records):.2f}% of records, "
         f"{pct(unclassified_hours, recorded_h):.2f}% of recorded time)", "Recalculated"),
        ("Coverage", "Points removed before release",
         f"{logged - analysed:,} of {logged:,} logged points ({pct(logged - analysed, logged):.0f}%)", "Published (S1)"),
        ("Coverage", "Tracks found by clock resets / tracks in S4",
         f"{len(track)} / {sum(PUBLISHED_TRACKS[y] for y in years)}", "Recalculated vs published"),
        ("Coverage", "Tracks with a hole of more than 5 minutes",
         f"{tracks_with_hole} of {len(track)} ({pct(tracks_with_hole, len(track)):.0f}%)", "Recalculated"),
        ("Coverage", "Tracks less than half recorded",
         f"{under_half} of {len(track)} ({pct(under_half, len(track)):.0f}%)", "Recalculated"),
        ("Coverage", "Unrecorded vs recorded time inside tracks",
         f"{unrecorded_h:,.0f} h vs {recorded_h:,.0f} h", "Recalculated"),
        ("Coverage", "Recorded time per participant ID",
         f"{person['recorded_days'].min():.1f} to {person['recorded_days'].max():.1f} days", "Recalculated"),
        ("Structure", "Recorded time held by records longer than 5 minutes",
         f"{pct(long_share.loc[long_rows, 'hours'].sum(), recorded_h):.0f}% "
         f"(in {pct(long_share.loc[long_rows, 'records'].sum(), n_records):.1f}% of records)", "Recalculated"),
        ("Exclusions", "Records removed by this project", f"0 of {n_records:,}", "Recalculated"),
    ]
    return pd.DataFrame(rows, columns=["Topic", "Measure", "Value", "Source"])


with tabs[0]:
    st.subheader("Data-quality summary")
    summary_table = overview_table()
    st.dataframe(summary_table, hide_index=True, width="stretch")
    st.download_button("Download summary (CSV)", summary_table.to_csv(index=False).encode("utf-8"),
                       file_name="objective4_data_quality_summary.csv", mime="text/csv")
    source("Recalculated = computed here from the released CSV files. Published = copied from the supplementary "
           "tables of Pepey et al. (2022) and used only as a validation reference.")

    st.subheader("What each objective should do with this")
    st.dataframe(pd.DataFrame([
        ("1 — Day/night and study period",
         "Day/night is a fixed 06:00–18:00 clock rule and can be trusted. Say whether a chart counts records or "
         "recorded time: the two give different day shares. No calendar dates exist; 2018 vs 2019 is rainy vs dry "
         "round, with different participants and different amounts of pre-release filtering."),
        ("2 — Land use and maps",
         "Keep LU '0' as its own unclassified category; it lies at the edge of the recorded area. A positional "
         "error of 10–20 m under tree cover can move a fix across a land-use boundary, so small differences in "
         "forest or plantation shares should not be over-read."),
        ("3 — Participant profiles",
         "Participants were recorded for a few hours up to 17 days. Divide totals by recorded time before "
         "comparing people. Use tracks, not IDs, for anything about sequence or elapsed time: the clock restarts "
         "for each track. Never link a 2018 ID to a 2019 ID."),
    ], columns=["Objective", "Caveat that follows from Objective 4"]), hide_index=True, width="stretch")

    with st.expander("How this page measures quality"):
        st.markdown(f"""
- **Accuracy test.** {acc['facts']['fixes']:,} fixes logged by stationary GPS units at one reference point in each
  of four environments ({acc['facts']['first_date']:%d %b %Y} to {acc['facts']['last_date']:%d %b %Y}). Distances use
  the haversine formula on coordinates in decimal degrees (WGS84 assumed).
- **Track.** Inside one participant ID, `Start` sometimes jumps backwards to day 0. Each backward jump is read as the
  start of a new tracking period, which splits the 348 IDs into 608 tracks.
- **Hole.** A gap of more than {HOLE_HOURS * 60:.0f} minutes between consecutive records of one track. It is
  *unrecorded time*, not evidence that a person did not move.
- **Nothing is removed.** Every count on this page uses all released records.
""")


# --------------------------------------------------------------------------- #
# Tab 2 — Positional accuracy
# --------------------------------------------------------------------------- #
def scatter_panel(env: str) -> alt.LayerChart:
    limit = 60
    fixes = acc["sample"][acc["sample"]["Environment"] == env]
    inside = fixes[(fixes["east_m"].abs() <= limit) & (fixes["north_m"].abs() <= limit)]
    theta = np.linspace(0, 2 * np.pi, 121)
    rings = pd.concat([pd.DataFrame({"radius": f"{r} m", "x": r * np.cos(theta), "y": r * np.sin(theta),
                                     "order": range(len(theta))}) for r in (5, 10, 20)])
    axis_x = alt.X("east_m:Q", title="metres east", scale=alt.Scale(domain=[-limit, limit], nice=False),
                   axis=alt.Axis(values=[-40, -20, 0, 20, 40]))
    axis_y = alt.Y("north_m:Q", title="metres north", scale=alt.Scale(domain=[-limit, limit], nice=False),
                   axis=alt.Axis(values=[-40, -20, 0, 20, 40]))
    points = alt.Chart(inside).mark_circle(size=9, opacity=0.35, color=ENV_COLOR[env]).encode(
        x=axis_x, y=axis_y,
        tooltip=[alt.Tooltip("accuracy_m:Q", title="Error (m)", format=".1f")])
    ring_lines = alt.Chart(rings).mark_line(color=INK, strokeWidth=1, strokeDash=[4, 3]).encode(
        x="x:Q", y="y:Q", detail="radius:N", order="order:Q")
    ring_label = alt.Chart(pd.DataFrame({"x": [0], "y": [26], "text": ["20 m"]})).mark_text(
        color=INK, fontSize=11).encode(x="x:Q", y="y:Q", text="text:N")
    cross = alt.Chart(pd.DataFrame({"x": [0], "y": [0]})).mark_point(
        shape="cross", size=160, color=INK, filled=True, angle=0).encode(x="x:Q", y="y:Q")
    return (points + ring_lines + ring_label + cross).properties(height=310)


with tabs[1]:
    st.subheader(f"How far are recorded fixes from the {reference_name}?")
    st.markdown(
        "The test placed several GPS units at one fixed point in each environment and let them log about one fix "
        "per second. **Accuracy** is the distance to the reference point; **precision** is the distance to the "
        "centroid of all fixes in that environment. Switch between them in the toolbar.")

    chosen = error.loc[environments]
    tiles = st.columns(len(environments))
    for tile, env in zip(tiles, environments):
        tile.metric(env, f"{chosen.loc[env, 'mean (m)']:.1f} m",
                    f"{chosen.loc[env, '% within 10 m']:.0f}% of fixes within 10 m",
                    delta_color="off", delta_arrow="off", border=True,
                    help=f"Mean {measure.lower()} error over {int(chosen.loc[env, 'fixes']):,} fixes. Recalculated.")

    with st.container(border=True):
        st.markdown("**Where the fixes fall around the true position**")
        panels = st.columns(len(environments))
        for panel, env in zip(panels, environments):
            with panel:
                st.markdown(f"**{env}** · mean error {acc['summary']['Accuracy'].loc[env, 'mean (m)']:.1f} m")
                show(scatter_panel(env), f"Scatter of test fixes around the reference point in {env}")
        source("Recalculated from GPS_tests_AllEnvironments.csv. Cross = reference point; dashed rings at 5, 10 and "
               "20 m. Each panel shows a fixed random sample of 1,500 fixes within 60 m; every statistic uses all fixes.")

    left, right = st.columns(2, gap="medium")
    with left, st.container(border=True):
        st.markdown(f"**Share of fixes within a given distance ({measure.lower()})**")
        ecdf = acc["ecdf"][(acc["ecdf"]["measure"] == measure) & acc["ecdf"]["Environment"].isin(environments)]
        lines = alt.Chart(ecdf).mark_line(strokeWidth=2).encode(
            x=alt.X("distance_m:Q", title=f"distance from the {reference_name} (m)",
                    scale=alt.Scale(domain=[0, 60], nice=False)),
            y=alt.Y("share_pct:Q", title="% of fixes within this distance", scale=alt.Scale(domain=[0, 100])),
            color=alt.Color("Environment:N", scale=alt.Scale(domain=environments,
                                                             range=[ENV_COLOR[e] for e in environments]),
                            legend=alt.Legend(title=None, symbolStrokeWidth=3, symbolSize=260)),
            strokeDash=alt.StrokeDash("Environment:N", scale=alt.Scale(
                domain=environments, range=[ENV_DASH[e] for e in environments]), legend=None),
            tooltip=[alt.Tooltip("Environment:N"), alt.Tooltip("distance_m:Q", title="Distance (m)"),
                     alt.Tooltip("share_pct:Q", title="% of fixes within", format=".1f")])
        thresholds = pd.DataFrame({"distance_m": [5, 10, 20], "label": ["5 m", "10 m", "20 m"]})
        rules = alt.Chart(thresholds).mark_rule(color=INK2, strokeDash=[4, 3]).encode(x="distance_m:Q")
        rule_labels = alt.Chart(thresholds).mark_text(align="left", dx=4, dy=-6, color=INK2, fontSize=12).encode(
            x="distance_m:Q", y=alt.datum(3), text="label:N")
        show((rules + rule_labels + lines).properties(height=330),
             "Cumulative share of test fixes by distance, one line per environment")
        source(f"Recalculated. Axis cut at 60 m; the largest single accuracy error is "
               f"{acc['facts']['max_error_m']:.0f} m (open space). Line dash also identifies the environment.")

    with right, st.container(border=True):
        st.markdown(f"**Validation: mean {measure.lower()} error, recalculated vs published**")
        order = [*environments, "All"]
        both = pd.concat([
            pd.DataFrame({"Environment": order, "source": RECALCULATED, "mean_m": error.loc[order, "mean (m)"].to_numpy()}),
            pd.DataFrame({"Environment": order, "source": PUBLISHED, "mean_m": published_error.loc[order, "mean (m)"].to_numpy()}),
        ])
        both["label"] = both["mean_m"].map(lambda v: f"{v:.1f}")
        base = alt.Chart(both).encode(
            y=alt.Y("Environment:N", sort=order, title=None, axis=alt.Axis(ticks=False, domain=False)),
            yOffset=alt.YOffset("source:N", sort=[RECALCULATED, PUBLISHED]),
            x=alt.X("mean_m:Q", title="mean error (m)", scale=alt.Scale(domain=[0, 20], nice=False)),
            tooltip=[alt.Tooltip("Environment:N"), alt.Tooltip("source:N", title="Source"),
                     alt.Tooltip("mean_m:Q", title="Mean error (m)", format=".2f")])
        bars = base.mark_bar(cornerRadiusEnd=4).encode(color=alt.Color(
            "source:N", scale=alt.Scale(domain=[RECALCULATED, PUBLISHED], range=[BLUE, PUBLISHED_GREY]),
            legend=alt.Legend(title=None, symbolType="square")))
        labels = base.mark_text(align="left", dx=5, color=INK, fontSize=12).encode(text="label:N")
        show((bars + labels).properties(height=330), "Recalculated and published mean error by environment")
        table_name = "S2" if measure == "Accuracy" else "S3"
        worst_gap = float((error.loc[[*ENV_ORDER, "All"], ERROR_COLUMNS].round(1) - published_error).abs().to_numpy().max())
        source(f"Blue: recalculated with the haversine distance. Grey: copied from {table_name} Table of Pepey et al. "
               f"(2022). Largest difference over all five statistics: {worst_gap:.1f} (m or percentage points).")

    with st.expander(f"Full comparison table: recalculated vs published ({measure.lower()})"):
        comparison = compare_with_published(error, measure)
        comparison.columns = [f"{stat} · {kind}" for stat, kind in comparison.columns]
        st.dataframe(comparison.reset_index(names="Environment"), hide_index=True, width="stretch")
        st.caption("Differences of 0.1 to 0.3 are consistent with rounding or a slightly different distance formula "
                   "in the original analysis; the files cannot tell which.")

    with st.container(border=True):
        st.markdown("**Variation between devices (our own breakdown; not in the paper)**")
        device = acc["device"][acc["device"]["Environment"].isin(environments)]
        column = "accuracy_mean_m" if measure == "Accuracy" else "precision_mean_m"
        pooled = pd.DataFrame({"Environment": environments, "mean_m": error.loc[environments, "mean (m)"].to_numpy()})
        y_env = alt.Y("Environment:N", sort=environments, title=None, axis=alt.Axis(ticks=False, domain=False))
        dots = alt.Chart(device).mark_circle(size=150, opacity=0.9, stroke=SURFACE, strokeWidth=2).encode(
            y=y_env, x=alt.X(f"{column}:Q", title=f"mean {measure.lower()} error of one device (m)",
                             scale=alt.Scale(domain=[0, 42], nice=False)),
            color=alt.Color("Environment:N", scale=alt.Scale(domain=environments,
                                                             range=[ENV_COLOR[e] for e in environments]), legend=None),
            tooltip=[alt.Tooltip("Environment:N"), alt.Tooltip("Device:N", title="Device"),
                     alt.Tooltip(f"{column}:Q", title="Mean error (m)", format=".1f"),
                     alt.Tooltip("fixes:Q", title="Fixes", format=",")])
        ticks = alt.Chart(pooled).mark_tick(color=INK, thickness=3, size=34).encode(
            y=y_env, x="mean_m:Q", tooltip=[alt.Tooltip("mean_m:Q", title="Pooled mean (m)", format=".1f")])
        show((dots + ticks).properties(height=60 + 46 * len(environments)),
             "Mean error of each tested device, grouped by environment")
        source(f"Recalculated. Each dot is one GPS unit in one environment ({acc['facts']['device_tests']} tests in "
               "total); the dark tick is the pooled mean. Each device was tested once per environment, so the "
               "spread mixes device differences with changing satellite conditions.")

    with st.expander("Units, distance method and scope of the test"):
        facts = acc["facts"]
        st.markdown(f"""
- **Units.** Longitude {facts['lon_range'][0]:.3f}–{facts['lon_range'][1]:.3f} and latitude
  {facts['lat_range'][0]:.3f}–{facts['lat_range'][1]:.3f} are decimal degrees inside Mondulkiri. The file names no
  coordinate reference system; WGS84 (EPSG:4326) is assumed.
- **Distance method.** Haversine great-circle distance on a sphere of radius 6,371,008.8 m. A flat-earth check
  differs by at most {facts['flat_vs_haversine_m'] * 1000:.1f} mm, so the formula does not affect any result.
- **Structure.** One reference point and one centroid per environment, shared by all devices. The centroid equals
  the mean position of all fixes in that environment.
- **Scope.** Four points, 7–8 devices each, stationary, one fix every {facts['median_step_s']:.0f} s, between
  {facts['first_date']:%d %b} and {facts['last_date']:%d %b %Y}. The field study logged every 30 s on moving people.
  The test shows the size of the error; it is not a correction that can be applied to each record.
""")
        st.dataframe(acc["structure"], hide_index=True, width="stretch")


# --------------------------------------------------------------------------- #
# Tab 3 — Completeness of the track files
# --------------------------------------------------------------------------- #
def paired_shares(dimension: str) -> pd.DataFrame:
    table = tq["shares"][dimension]
    table = table[table["year"].isin(years)].groupby("category", observed=False)[["records", "hours"]].sum().reset_index()
    table["category"] = table["category"].astype(str).replace(LU_LABEL)
    table["% of records"] = table["records"] / table["records"].sum() * 100
    table["% of recorded time"] = table["hours"] / table["hours"].sum() * 100
    return table


with tabs[2]:
    checks = tq["checks"]
    st.subheader("Missing values and internal consistency")
    st.caption("Checks in this first block use all three track files together, whatever study period is selected.")
    tiles = st.columns(4)
    tiles[0].metric("Empty cells", f"{int(tq['columns']['missing'].sum())}", border=True,
                    help=f"Across {checks['records'] * len(tq['columns']):,} cells in 11 columns.")
    tiles[1].metric("Duplicate records", f"{checks['duplicates']}", border=True,
                    help="Same ID, Start, End, duration, length, speed and coordinates.")
    tiles[2].metric("Zero-length records", f"{pct(checks['zero_length'], checks['records']):.1f}%",
                    f"{checks['zero_length']:,} records", delta_color="off", delta_arrow="off", border=True,
                    help="Stationary intervals, not errors. They pull record-level speed summaries towards zero.")
    tiles[3].metric("Median record length", f"{checks['median_length_m']:.1f} m", border=True,
                    help="About the same size as the positional error, so single short segments are dominated by GPS noise.")

    left, right = st.columns([1, 1.25], gap="medium")
    with left:
        st.dataframe(tq["columns"], hide_index=True, width="stretch", height=423, column_config={
            "missing %": st.column_config.NumberColumn(format="%.2f")})
    with right:
        st.dataframe(pd.DataFrame([
            ("Records with End ≤ Start", f"{checks['end_before_start']:,}"),
            ("Records with negative duration, length or speed", f"{checks['negative_measures']:,}"),
            ("Largest |(End − Start) × 24 − Duration_h|", f"{checks['duration_gap_h']:.6f} h"),
            ("Largest |Length_km ÷ Duration_h − Speed_km_h|", f"{checks['speed_gap_kmh']:.6f} km/h"),
            ("Highest speed", f"{checks['max_speed_kmh']:.2f} km/h"),
            ("Records outside lon 106–108 / lat 11.5–13", f"{checks['outside_region']:,}"),
            ("Records longer than 5 minutes", f"{checks['over_5min']:,}"),
        ], columns=["Check", "Result"]), hide_index=True, width="stretch")
        st.caption("`Duration_h` and `Speed_km_h` are derived from the other columns, so the three movement measures "
                   "are not independent. No speed reaches 100 km/h, which suggests an undocumented upstream speed "
                   "filter; this is an observation, not a known rule.")

    with st.container(border=True):
        st.markdown("**How time is encoded: the fractional part of `Start` is the time of day**")
        hourly = tq["hourly"][tq["hourly"]["year"].isin(years)].groupby(["hour", "DayNight"])["records"].sum().reset_index()
        hourly["thousands"] = hourly["records"] / 1000
        hour_chart = alt.Chart(hourly).mark_bar(stroke=SURFACE, strokeWidth=1).encode(
            x=alt.X("hour:O", title="hour of day taken from the fractional part of Start", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("thousands:Q", title="records (thousands)"),
            color=alt.Color("DayNight:N", scale=alt.Scale(domain=["Day", "Night"],
                                                          range=["#d28e05" if NIGHT else "#f2a600", BLUE]),
                            legend=alt.Legend(title="DayNight label", symbolType="square")),
            order=alt.Order("DayNight:N", sort="descending"),
            tooltip=[alt.Tooltip("hour:O", title="Hour"), alt.Tooltip("DayNight:N", title="Label"),
                     alt.Tooltip("records:Q", title="Records", format=",")])
        show(hour_chart.properties(height=280), "Records per hour of day, split by the DayNight label")
        source("Recalculated from the GPStracks files. Day is exactly 06:00 to 18:00: a fixed clock rule, not sunrise "
               "and sunset. The whole-number part of Start counts days since that track began, so the files hold no "
               "calendar date, weekday or month.")

    left, right = st.columns(2, gap="medium")
    with left, st.container(border=True):
        st.markdown("**Unclassified land use (LU '0') lies at the margins of the recorded area**")
        centre = tq["centre"][tq["centre"]["year"].isin(years)].groupby(
            ["group", "centre_band"], observed=False)["records"].sum().reset_index()
        centre["share_pct"] = centre["records"] / centre.groupby("group")["records"].transform("sum") * 100
        centre["label"] = centre["share_pct"].map(lambda v: f"{v:.0f}%")
        bands = centre["centre_band"].astype(str).unique().tolist()
        groups = ["All records", "Unclassified (LU '0')"]
        centre_base = alt.Chart(centre).encode(
            y=alt.Y("centre_band:N", sort=bands, title="distance from the centre of the data",
                    axis=alt.Axis(ticks=False, domain=False)),
            yOffset=alt.YOffset("group:N", sort=groups),
            x=alt.X("share_pct:Q", title="% of that group's records", scale=alt.Scale(domain=[0, 100], nice=False)),
            tooltip=[alt.Tooltip("group:N", title="Group"), alt.Tooltip("centre_band:N", title="Distance band"),
                     alt.Tooltip("records:Q", title="Records", format=","),
                     alt.Tooltip("share_pct:Q", title="Share (%)", format=".1f")])
        centre_bars = centre_base.mark_bar(cornerRadiusEnd=4).encode(color=alt.Color(
            "group:N", scale=alt.Scale(domain=groups, range=[PUBLISHED_GREY, ORANGE]),
            legend=alt.Legend(title=None, symbolType="square")))
        centre_labels = centre_base.mark_text(align="left", dx=5, color=INK, fontSize=12).encode(text="label:N")
        show((centre_bars + centre_labels).properties(height=320),
             "Share of unclassified and all records by distance from the centre of the data")
        uf = tq["unclassified_facts"]
        source(f"Recalculated. {unclassified_records:,} unclassified records "
               f"({pct(unclassified_records, n_records):.2f}% of records, {pct(unclassified_hours, recorded_h):.2f}% of "
               f"recorded time) from {sum(uf['ids_with'][y] for y in years)} participant IDs. Across both periods none "
               f"is closer than {uf['min_km']:.1f} km to the centre. Distance bands are shown instead of positions "
               "to keep individual places private.")

    with right, st.container(border=True):
        st.markdown("**Counting records and counting recorded time disagree**")
        dimension = st.segmented_control("Compare by", list(tq["shares"]), default="Day / night",
                                         key="share_dimension", label_visibility="collapsed") or "Day / night"
        shares = paired_shares(dimension)
        long = shares.melt("category", ["% of records", "% of recorded time"], var_name="basis", value_name="share_pct")
        long["label"] = long["share_pct"].map(lambda v: f"{v:.1f}")
        order = shares["category"].tolist()
        basis = ["% of records", "% of recorded time"]
        share_base = alt.Chart(long).encode(
            y=alt.Y("category:N", sort=order, title=None, axis=alt.Axis(ticks=False, domain=False, labelLimit=170)),
            yOffset=alt.YOffset("basis:N", sort=basis),
            x=alt.X("share_pct:Q", title="%", scale=alt.Scale(domain=[0, 100], nice=False)),
            tooltip=[alt.Tooltip("category:N", title=dimension), alt.Tooltip("basis:N", title="Measure"),
                     alt.Tooltip("share_pct:Q", title="Share (%)", format=".2f")])
        share_bars = share_base.mark_bar(cornerRadiusEnd=4).encode(color=alt.Color(
            "basis:N", scale=alt.Scale(domain=basis, range=[BLUE, ORANGE]),
            legend=alt.Legend(title=None, symbolType="square")))
        share_labels = share_base.mark_text(align="left", dx=5, color=INK, fontSize=12).encode(text="label:N")
        show((share_bars + share_labels).properties(height=268),
             f"Share of records and share of recorded time by {dimension.lower()}")
        source(f"Recalculated from {n_records:,} records and {recorded_h:,.0f} recorded hours. Record counts show "
               "where the device logged many short segments; recorded time shows where people spent their time. "
               f"Records longer than 5 minutes are mostly stationary (median length {tq['long_median_m']:.0f} m).")

    st.markdown("**Handling rule for LU '0'.** It is kept as its own category, *unclassified*, in every count. It is "
                "not merged into another class and not dropped.")


# --------------------------------------------------------------------------- #
# Tab 4 — Tracking coverage (with the master-detail participant directory)
# --------------------------------------------------------------------------- #
def timeline(year: str, show_days: int = 30) -> alt.LayerChart:
    t = tq["track"][tq["track"]["year"] == year].sort_values(["span_days", "recorded_days"]).reset_index(drop=True)
    t["rank"] = t.index
    t["shown_end"] = t["last_end"].clip(upper=show_days)
    blocks = tq["blocks"][tq["blocks"]["year"] == year].merge(t[["track_id", "rank", "coverage_pct"]], on="track_id")
    blocks = blocks[blocks["start"] < show_days].assign(end=lambda d: d["end"].clip(upper=show_days))
    y = alt.Y("rank:Q", title="tracks, sorted by time span", axis=alt.Axis(labels=False, ticks=False, grid=False),
              scale=alt.Scale(domain=[-3, len(t) + 3], nice=False))
    x = alt.X("first_start:Q", title="days since the track's own day 0",
              scale=alt.Scale(domain=[0, show_days], nice=False))
    spans = alt.Chart(t).mark_rule(color=PALE, strokeWidth=1).encode(x=x, x2="shown_end:Q", y=y)
    recorded = alt.Chart(blocks).mark_rule(color=YEAR_COLOR[year], strokeWidth=1.2).encode(
        x=alt.X("start:Q"), x2="end:Q", y=y,
        tooltip=[alt.Tooltip("track_id:N", title="Track"),
                 alt.Tooltip("start:Q", title="Recorded from day", format=".1f"),
                 alt.Tooltip("end:Q", title="to day", format=".1f"),
                 alt.Tooltip("coverage_pct:Q", title="Track coverage (%)", format=".0f")])
    return (spans + recorded).properties(height=430, title=f"{year}: {len(t)} tracks")


with tabs[3]:
    st.subheader("How much of each track was actually recorded?")
    found = {y: int((tq["track"]["year"] == y).sum()) for y in years}
    tiles = st.columns(4)
    tiles[0].metric("Tracks found", f"{len(track)}", f"{sum(PUBLISHED_TRACKS[y] for y in years)} in published S4 Table",
                    delta_color="off", delta_arrow="off", border=True,
                    help="A track starts whenever Start jumps backwards inside a participant ID. "
                         "S4 Table of Pepey et al. (2022) counts 249 rainy-season and 360 dry-season tracks.")
    tiles[1].metric("Median recorded time per track", f"{track['recorded_days'].median():.1f} days",
                    f"span {track['span_days'].median():.1f} days", delta_color="off", delta_arrow="off", border=True,
                    help="Recorded = sum of Duration_h. Span = last End minus first Start of the track.")
    tiles[2].metric("Tracks less than half recorded", f"{pct(under_half, len(track)):.0f}%",
                    f"{under_half} of {len(track)}", delta_color="off", delta_arrow="off", border=True)
    tiles[3].metric("Holes longer than 24 h", f"{int((holes['hole_h'] > 24).sum())}",
                    f"of {len(holes)} holes · median {holes['hole_h'].median() / 24:.1f} days",
                    delta_color="off", delta_arrow="off", border=True,
                    help="A device either logged continuously or was silent for days; short gaps are rare.")

    with st.container(border=True):
        st.markdown("**Every track as one line: coloured where time was recorded, pale where it was not**")
        columns = st.columns(len(years), gap="medium")
        for column, year in zip(columns, years):
            with column:
                show(timeline(year), f"Recorded and unrecorded time of every {year} track")
        source("Recalculated from the GPStracks files. Time is relative to each track's start, not a calendar date. "
               "View cut at day 30; some 2018 tracks continue to day 84 with only a few recorded days. "
               "The released files carry no optimal/suboptimal flag, so the "
               f"{sum(PUBLISHED_OPTIMAL_TRACKS[y] for y in years)} tracks the authors classed as optimal (S4) cannot "
               "be separated here.")

    left, right = st.columns(2, gap="medium")
    with left, st.container(border=True):
        st.markdown("**Holes follow a schedule: the day on which recording resumes**")
        resume = holes[holes["resume_day"] <= 30].copy()
        resume["day"] = np.floor(resume["resume_day"]).astype(int)
        resume = resume.groupby(["year", "day"]).size().rename("holes").reset_index()
        resume_chart = alt.Chart(resume).mark_bar(cornerRadiusEnd=3).encode(
            x=alt.X("day:Q", title="day since the track's day 0", scale=alt.Scale(domain=[0, 30], nice=False),
                    bin=alt.Bin(step=1, extent=[0, 30]), axis=alt.Axis(format="d", values=list(range(0, 31, 2)))),
            y=alt.Y("holes:Q", title="holes ending on that day"),
            color=alt.Color("year:N", scale=alt.Scale(domain=years, range=[YEAR_COLOR[y] for y in years]), legend=None),
            row=alt.Row("year:N", title=None, header=alt.Header(labelColor=INK, labelFontSize=13, labelFontWeight="bold")),
            tooltip=[alt.Tooltip("year:N", title="Study period"), alt.Tooltip("day:Q", title="Day"),
                     alt.Tooltip("holes:Q", title="Holes")])
        show(resume_chart.properties(height=280 // len(years)), "Number of holes by the day recording resumed")
        source("Recalculated. A regular pattern points to how the study was run (devices that stop after about a "
               "week and restart at a later visit), not to random failures. The files do not confirm the cause.")

    with right, st.container(border=True):
        st.markdown("**Participants were recorded for very different lengths of time**")
        days = person.assign(day=np.floor(person["recorded_days"]).astype(int)).groupby(
            ["year", "day"]).size().rename("participants").reset_index()
        days_chart = alt.Chart(days).mark_bar(cornerRadiusEnd=3).encode(
            x=alt.X("day:Q", title="recorded time per participant ID (days)", scale=alt.Scale(domain=[0, 18], nice=False),
                    bin=alt.Bin(step=1, extent=[0, 18]), axis=alt.Axis(format="d", values=list(range(0, 19, 2)))),
            y=alt.Y("participants:Q", title="participant IDs"),
            color=alt.Color("year:N", scale=alt.Scale(domain=years, range=[YEAR_COLOR[y] for y in years]), legend=None),
            row=alt.Row("year:N", title=None, header=alt.Header(labelColor=INK, labelFontSize=13, labelFontWeight="bold")),
            tooltip=[alt.Tooltip("year:N", title="Study period"), alt.Tooltip("day:Q", title="Recorded days (from)"),
                     alt.Tooltip("participants:Q", title="Participant IDs")])
        show(days_chart.properties(height=280 // len(years)), "Distribution of recorded days per participant ID")
        source(f"Recalculated: sum of Duration_h per participant ID. Range {person['recorded_days'].min():.1f} to "
               f"{person['recorded_days'].max():.1f} days and {person['length_km'].min():.1f} to "
               f"{person['length_km'].max():.0f} km; the maxima equal the figures quoted in the paper.")


# --------------------------------------------------------------------------- #
# Tab 5 — Questionnaire follow-up and declared removals
# --------------------------------------------------------------------------- #
with tabs[4]:
    st.subheader("What the questionnaire files can and cannot support")
    st.caption("The questionnaire sections use both rounds, whatever study period is selected.")
    left, right = st.columns([1.15, 1], gap="medium")
    with left:
        st.markdown("**Which participant IDs appear in which files**")
        st.dataframe(quest["link"].set_index("Study period").T.reset_index(names="Participant IDs"),
                     hide_index=True, width="stretch")
        st.caption("Every `G…` ID is labelled Rainy and every `G_II_…` ID is labelled Dry, which validates that the "
                   "2018 file is the rainy-season round and the 2019 files the dry-season round. The two rounds "
                   "share no ID, so they are treated as different participants.")
    with right:
        rf = quest["removal_facts"]
        st.markdown("**Declared device removals**")
        tiles = st.columns(2)
        tiles[0].metric("Declared at least one removal", f"{pct(rf['with_removal'], rf['participants']):.0f}%",
                        f"{rf['with_removal']} of {rf['participants']}", delta_color="off", delta_arrow="off", border=True)
        tiles[1].metric("Median declared time off", f"{rf['median_declared_h']:.0f} h",
                        f"never more than {rf['max_declared_h']:.0f} h", delta_color="off", delta_arrow="off", border=True,
                        help="Declared removals × average removal length, among participants who declared a removal.")
        st.caption(f"{rf['none_over_24h']} of {rf['none_total']} participants who declared **no** removal still have "
                   "more than 24 h of unrecorded time in their tracks.")

    left, right = st.columns(2, gap="medium")
    with left, st.container(border=True):
        st.markdown("**Rainy round (2018): share of participants with no answer**")
        rainy = quest["missing"][quest["missing"]["Round"] == "Rainy"].sort_values("missing_pct")
        rainy["label"] = rainy["missing_pct"].map(lambda v: f"{v:.0f}%")
        miss_base = alt.Chart(rainy).encode(
            y=alt.Y("question:N", sort=rainy["question"].tolist()[::-1], title=None,
                    axis=alt.Axis(ticks=False, domain=False)),
            x=alt.X("missing_pct:Q", title=f"% of the {quest['rounds'].get('Rainy', 0)} rainy-round participants",
                    scale=alt.Scale(domain=[0, 108], nice=False), axis=alt.Axis(values=[0, 25, 50, 75, 100])),
            tooltip=[alt.Tooltip("question:N", title="Visited in the last 2 weeks"),
                     alt.Tooltip("missing_pct:Q", title="No answer (%)", format=".1f")])
        show((miss_base.mark_bar(color=YEAR_COLOR["2018"], cornerRadiusEnd=4)
              + miss_base.mark_text(align="left", dx=5, color=INK, fontSize=12).encode(text="label:N")
              ).properties(height=330), "Share of rainy-round participants with no answer, per visit question")
        source("Recalculated from Questionnaire_GPS_FollowUp_Visits.csv. The dry round (2019, "
               f"{quest['rounds'].get('Dry', 0)} participants) has 0% missing on every question, so a rainy-vs-dry "
               "comparison of answers would compare a complete group with a self-selected subset.")

    with right, st.container(border=True):
        st.markdown("**Declared time off cannot account for the unrecorded time**")
        compare = quest["removals"].groupby("group").agg(
            participants=("ID", "size"), declared=("declared_h", "median"), unrecorded=("unrecorded_h", "median")).reset_index()
        long = compare.melt(["group", "participants"], ["declared", "unrecorded"], var_name="kind", value_name="hours")
        long["kind"] = long["kind"].map({"declared": "Declared time off",
                                         "unrecorded": "Unrecorded time in tracks"})
        long["label"] = long["hours"].map(lambda v: f"{v:,.0f} h")
        kinds = ["Declared time off", "Unrecorded time in tracks"]
        rem_base = alt.Chart(long).encode(
            y=alt.Y("group:N", title=None, axis=alt.Axis(ticks=False, domain=False, labelLimit=160)),
            yOffset=alt.YOffset("kind:N", sort=kinds),
            x=alt.X("hours:Q", title="median hours per participant",
                    scale=alt.Scale(domain=[0, float(long["hours"].max()) * 1.2])),
            tooltip=[alt.Tooltip("group:N", title="Group"), alt.Tooltip("participants:Q", title="Participants"),
                     alt.Tooltip("kind:N", title="Measure"), alt.Tooltip("hours:Q", title="Hours", format=",.1f")])
        show((rem_base.mark_bar(cornerRadiusEnd=4).encode(color=alt.Color(
                  "kind:N", scale=alt.Scale(domain=kinds, range=[BLUE, ORANGE]),
                  legend=alt.Legend(title=None, symbolType="square", labelLimit=0)))
              + rem_base.mark_text(align="left", dx=5, color=INK, fontSize=12).encode(text="label:N")
              ).properties(height=260), "Median declared time off and median unrecorded time, by removal group")
        source("Recalculated, for participants with both a questionnaire row and tracks. The conclusion is narrow: "
               "declared removals are far too short to explain the holes. This is not evidence of under-reporting; "
               "the holes may have technical causes the files do not record.")

    with st.expander("Known problems and what was deliberately not done"):
        st.markdown(f"""
- **`RoundNb` contains an error.** For {quest['odd_roundnb']} rainy-round rows it counts 2, 3, 4 … in step with the ID
  number, the pattern left by dragging a spreadsheet cell down. The `Round` column is used instead.
- **No questionnaire-vs-GPS agreement analysis.** The published S6 and S7 Tables compare answers with GPS visits for
  197 participants "with a complete dataset". The released files do not say which participants these are or which
  GPS rule counted as a visit, so that analysis cannot be replicated and is not presented here.
""")
        st.dataframe(quest["series"], hide_index=True, width="stretch")


# --------------------------------------------------------------------------- #
# Tab 6 — Reconciliation and methods
# --------------------------------------------------------------------------- #
with tabs[5]:
    st.subheader("Released files against the published point counts")
    recon = PUBLISHED_POINTS.loc[years].copy()
    recon["released"] = [int(tq["files"].loc[tq["files"]["year"] == y, "records"].sum()) for y in years]
    recon.insert(0, "Study period", years)
    recon["difference"] = recon["released"] - recon["analysed"]
    recon["removed_pct"] = (1 - recon["analysed"] / recon["logged"]) * 100
    left, right = st.columns([1.2, 1], gap="medium")
    with left:
        st.dataframe(recon, hide_index=True, width="stretch", column_config={
            "season": "Season in S1 Table",
            "logged": st.column_config.NumberColumn("Points logged (published)", format="localized"),
            "analysed": st.column_config.NumberColumn("Points analysed (published)", format="localized"),
            "released": st.column_config.NumberColumn("Records in released files (recalculated)", format="localized"),
            "difference": st.column_config.NumberColumn("Released − analysed", format="localized"),
            "removed_pct": st.column_config.NumberColumn("Removed before release (% of logged)", format="%.1f%%")})
        st.caption("The released files contain exactly the number of points the authors analysed. Each record "
                   "therefore corresponds to one analysed point, and the cleaning that removed the other logged "
                   "points happened before release: it cannot be inspected or undone here.")
    with right, st.container(border=True):
        st.markdown("**Logged points: released vs removed before release**")
        stack = pd.concat([
            pd.DataFrame({"Study period": years, "part": "In the released files", "points": recon["released"].to_numpy()}),
            pd.DataFrame({"Study period": years, "part": "Removed before release",
                          "points": (recon["logged"] - recon["analysed"]).to_numpy()})])
        stack["millions"] = stack["points"] / 1e6
        parts = ["In the released files", "Removed before release"]
        show(alt.Chart(stack).mark_bar(stroke=SURFACE, strokeWidth=2, size=34).encode(
            y=alt.Y("Study period:N", title=None, axis=alt.Axis(ticks=False, domain=False)),
            x=alt.X("millions:Q", title="GPS points logged (millions)", stack="zero"),
            color=alt.Color("part:N", scale=alt.Scale(domain=parts, range=[BLUE, PUBLISHED_GREY]),
                            legend=alt.Legend(title=None, symbolType="square")),
            order=alt.Order("part:N"),
            tooltip=[alt.Tooltip("Study period:N"), alt.Tooltip("part:N", title="Part"),
                     alt.Tooltip("points:Q", title="Points", format=",")]).properties(height=70 + 50 * len(years)),
             "Logged GPS points split into released and removed before release, by study period")
        source("Logged totals: published S1 Table. Released counts: recalculated from the files.")

    st.subheader("Every rule applied to the movement-segment files")
    checks = tq["checks"]
    n_all = checks["records"]
    st.dataframe(pd.DataFrame([
        ("Load the three GPStracks files", n_all, 0, "No row dropped at load."),
        ("Missing values", n_all, 0, "None found in any column; nothing to drop or fill."),
        ("Exact duplicate records", n_all, 0, f"{checks['duplicates']} found."),
        ("Coordinates outside the study region", n_all, 0, f"{checks['outside_region']} found; no spatial filter applied."),
        ("Negative or impossible duration, length, speed", n_all, 0,
         f"{checks['negative_measures']} found; no speed filter applied by us."),
        ("Unclassified land use (LU '0')", n_all, 0, "KEPT as their own category."),
        ("Zero-length records", n_all, 0, f"{checks['zero_length']:,} records KEPT (stationary intervals)."),
        ("Records longer than 5 minutes", n_all, 0, f"{checks['over_5min']:,} records KEPT; flagged by duration class."),
    ], columns=["Step", "Records after step", "Records removed", "Note"]), hide_index=True, width="stretch",
        column_config={"Records after step": st.column_config.NumberColumn(format="localized")})

    st.subheader("Every rule applied to the accuracy test")
    n_fix = acc["facts"]["fixes"]
    st.dataframe(pd.DataFrame([
        ("Load GPS_tests_AllEnvironments.csv", n_fix, 0, "Header names stripped of leading spaces."),
        ("Missing or invalid coordinates", n_fix, 0, f"{acc['facts']['missing_values']} missing values found."),
        ("Outlier fixes", n_fix, 0,
         f"None removed; the largest error ({acc['facts']['max_error_m']:.0f} m) is included, as in the published table."),
    ], columns=["Step", "Fixes after step", "Fixes removed", "Note"]), hide_index=True, width="stretch",
        column_config={"Fixes after step": st.column_config.NumberColumn(format="localized")})

    st.success(f"**No record is excluded on this page.** Filtered and unfiltered counts are the same: {n_all:,} "
               f"movement-segment records and {n_fix:,} accuracy-test fixes. Quality problems are flagged so that "
               "Objectives 1–3 can choose a rule and state it.", icon=":material/check_circle:")
    st.dataframe(tq["files"].rename(columns={"file": "File", "year": "Study period", "records": "Records",
                                             "ids": "Participant IDs"}), hide_index=True, width="stretch",
                 column_config={"Records": st.column_config.NumberColumn(format="localized")})
    st.caption("Reference: Pepey A. et al. (2022). Mobility evaluation by GPS tracking in a rural, low-income "
               "population in Cambodia. PLoS ONE 17(5): e0266460. Supplementary tables S1–S4.")
