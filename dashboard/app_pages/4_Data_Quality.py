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
    ENV_ORDER, ERROR_COLUMNS, PUBLISHED_ACCURACY, PUBLISHED_POINTS, PUBLISHED_PRECISION, PUBLISHED_TRACKS,
    YEARS, accuracy_data, compare_with_published, questionnaire_data, track_quality,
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
# 1. Filters
# --------------------------------------------------------------------------- #
with st.container(border=True):
    toolbar = st.columns([1, 1.9, 1.1], gap="medium", vertical_alignment="bottom")
    period = toolbar[0].segmented_control(
        "Study period", ["All", *YEARS], default="All",
        help="Applies to the tracking-coverage numbers. 2018 is the rainy-season round and 2019 the dry-season "
             "round; they hold different participants.",
    ) or "All"
    environments = toolbar[1].pills(
        "Test environment", ENV_ORDER, selection_mode="multi", default=ENV_ORDER,
        help="Applies to the positional-accuracy charts.",
    ) or ENV_ORDER
    measure = toolbar[2].segmented_control(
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
# 2. Headline numbers
# --------------------------------------------------------------------------- #
best, worst = error.loc[ENV_ORDER, "mean (m)"].idxmin(), error.loc[ENV_ORDER, "mean (m)"].idxmax()
kpi = st.columns(4)
kpi[0].metric(f"Mean GPS {measure.lower()} error", f"{error.loc['All', 'mean (m)']:.1f} m",
              f"{error.loc[best, 'mean (m)']:.1f} to {error.loc[worst, 'mean (m)']:.1f} m by environment",
              delta_color="off", delta_arrow="off", border=True,
              help=f"Mean distance from each test fix to the {reference_name}, all {acc['facts']['fixes']:,} fixes.")
kpi[1].metric("Movement segments", f"{n_records:,}", "0 removed by this project",
              delta_color="off", delta_arrow="off", border=True,
              help="Records in the released track files for the selected study period.")
kpi[2].metric("Tracks with an untracked period", f"{pct(tracks_with_hole, len(track)):.0f}%",
              f"{tracks_with_hole} of {len(track)} tracks", delta_color="off", delta_arrow="off", border=True,
              help="Tracks with at least one gap of more than 5 minutes between consecutive records.")
kpi[3].metric("Untracked time inside tracks", f"{unrecorded_h:,.0f} h", f"vs {recorded_h:,.0f} h recorded",
              delta_color="off", delta_arrow="off", border=True,
              help="Sum of all gaps between consecutive records of the same track.")

st.info(
    f"GPS error: **{error.loc[best, 'mean (m)']:.0f}–{error.loc[worst, 'mean (m)']:.0f} m**, about one movement "
    f"segment ({tq['checks']['median_length_m']:.0f} m). Tracks with an untracked period: "
    f"**{pct(tracks_with_hole, len(track)):.0f}%**.",
    icon=":material/insights:",
)


def summary_table() -> pd.DataFrame:
    worst_gap = max(
        float((acc["summary"][m].loc[[*ENV_ORDER, "All"], ERROR_COLUMNS].round(1) - p).abs().to_numpy().max())
        for m, p in (("Accuracy", PUBLISHED_ACCURACY), ("Precision", PUBLISHED_PRECISION)))
    logged = int(PUBLISHED_POINTS.loc[years, "logged"].sum())
    analysed = int(PUBLISHED_POINTS.loc[years, "analysed"].sum())
    rainy = quest["missing"][quest["missing"]["Round"] == "Rainy"]["missing_pct"]
    rows = [
        ("Positional accuracy", "Mean accuracy error by environment",
         ", ".join(f"{e} {acc['summary']['Accuracy'].loc[e, 'mean (m)']:.1f} m" for e in ENV_ORDER), "Recalculated"),
        ("Positional accuracy", "Largest difference from the published tables (S2, S3)",
         f"{worst_gap:.1f} (m or percentage points)", "Recalculated vs published"),
        ("Missing values", "Empty cells in the track files",
         f"{int(tq['columns']['missing'].sum())} of {tq['checks']['records'] * len(tq['columns']):,} (all files)",
         "Recalculated"),
        ("Missing values", "Unanswered questionnaire questions, rainy round",
         f"{rainy.min():.0f}% to {rainy.max():.0f}% per question (dry round: 0%)", "Recalculated"),
        ("Unclassified", "Records with land use '0'",
         f"{unclassified_records:,} ({pct(unclassified_records, n_records):.2f}% of records, "
         f"{pct(unclassified_hours, recorded_h):.2f}% of recorded time); kept as their own category", "Recalculated"),
        ("Coverage", "GPS points removed by the authors before release",
         f"{logged - analysed:,} of {logged:,} logged points ({pct(logged - analysed, logged):.0f}%)", "Published (S1)"),
        ("Coverage", "Tracks with an untracked period (gap over 5 minutes)",
         f"{tracks_with_hole} of {len(track)} ({pct(tracks_with_hole, len(track)):.0f}%)", "Recalculated"),
        ("Coverage", "Untracked vs recorded time inside tracks",
         f"{unrecorded_h:,.0f} h vs {recorded_h:,.0f} h", "Recalculated"),
        ("Record counts", "Records in released files vs points analysed in the paper",
         f"{n_records:,} vs {analysed:,} (difference {n_records - analysed:,})", "Recalculated vs published"),
        ("Record counts", "Records removed by this project",
         f"0 of {n_records:,}: filtered and unfiltered counts are the same", "Recalculated"),
    ]
    return pd.DataFrame(rows, columns=["Topic", "Measure", "Value", "Source"])


with st.expander("Data-quality summary table"):
    st.dataframe(summary_table(), hide_index=True, width="stretch")
    source("Recalculated = from the released files. Published = Pepey et al. (2022). No record is removed.")

tabs = st.tabs(["Positional accuracy", "Tracking coverage", "Questionnaire"])


# --------------------------------------------------------------------------- #
# Tab 1 — Positional accuracy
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


with tabs[0]:
    st.subheader(f"How far are recorded fixes from the {reference_name}?")
    st.caption("Accuracy = distance to the true point. Precision = distance to the average of all fixes.")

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
        source("Cross = true position. Rings at 5, 10 and 20 m. Sample of 1,500 fixes per panel.")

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
        source(f"Axis cut at 60 m. Largest error: {acc['facts']['max_error_m']:.0f} m.")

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
        source(f"Published = {table_name} Table, Pepey et al. (2022). Largest difference: {worst_gap:.1f}.")

    with st.expander(f"Full comparison table: recalculated vs published ({measure.lower()})"):
        comparison = compare_with_published(error, measure)
        comparison.columns = [f"{stat} · {kind}" for stat, kind in comparison.columns]
        st.dataframe(comparison.reset_index(names="Environment"), hide_index=True, width="stretch")
        st.caption("Differences of 0.1 to 0.3 are consistent with rounding.")

    with st.container(border=True):
        st.markdown("**Variation between devices**")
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
        source("One dot = one GPS unit. Dark tick = mean of all units.")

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
# Tab 2 — Tracking coverage
# --------------------------------------------------------------------------- #
GAP_BANDS = ["under 1 day", "1–3 days", "3–7 days", "1–2 weeks", "over 2 weeks"]

with tabs[1]:
    st.subheader("How much time inside the tracks was not recorded?")
    st.caption("Untracked period = a gap of more than 5 minutes between two records of the same track.")

    tiles = st.columns(4)
    tiles[0].metric("Tracks found", f"{len(track)}", f"{sum(PUBLISHED_TRACKS[y] for y in years)} in published S4 Table",
                    delta_color="off", delta_arrow="off", border=True,
                    help="A new track starts whenever Start jumps back to day 0 inside a participant ID.")
    tiles[1].metric("Median recorded time per track", f"{track['recorded_days'].median():.1f} days",
                    f"from first to last record: {track['span_days'].median():.1f} days",
                    delta_color="off", delta_arrow="off", border=True)
    tiles[2].metric("Tracks less than half recorded", f"{pct(under_half, len(track)):.0f}%",
                    f"{under_half} of {len(track)}", delta_color="off", delta_arrow="off", border=True)
    tiles[3].metric("Untracked periods longer than a day", f"{int((holes['hole_h'] > 24).sum())}",
                    f"of {len(holes)} · median {holes['hole_h'].median() / 24:.1f} days",
                    delta_color="off", delta_arrow="off", border=True)

    left, right = st.columns(2, gap="medium")
    with left, st.container(border=True):
        st.markdown("**Recorded vs untracked time inside tracks**")
        totals = (gap_totals.groupby("year")[["recorded_h", "unrecorded_h"]].sum()
                  .reindex(years).fillna(0).rename_axis("year").reset_index())
        time_long = totals.melt("year", ["recorded_h", "unrecorded_h"], var_name="kind", value_name="hours")
        kinds = ["Recorded", "Untracked"]
        time_long["kind"] = time_long["kind"].map({"recorded_h": kinds[0], "unrecorded_h": kinds[1]})
        time_long["share"] = time_long["hours"] / time_long.groupby("year")["hours"].transform("sum") * 100
        time_long["label"] = [f"{h:,.0f} h · {s:.0f}%" for h, s in zip(time_long["hours"], time_long["share"])]
        time_base = alt.Chart(time_long).encode(
            y=alt.Y("year:N", sort=years, title=None, axis=alt.Axis(ticks=False, domain=False)),
            yOffset=alt.YOffset("kind:N", sort=kinds),
            x=alt.X("hours:Q", title="hours", scale=alt.Scale(domain=[0, float(time_long["hours"].max()) * 1.3 or 1])),
            tooltip=[alt.Tooltip("year:N", title="Study period"), alt.Tooltip("kind:N", title="Time"),
                     alt.Tooltip("hours:Q", title="Hours", format=",.0f"),
                     alt.Tooltip("share:Q", title="Share of track time (%)", format=".0f")])
        time_bars = time_base.mark_bar(cornerRadiusEnd=4).encode(color=alt.Color(
            "kind:N", scale=alt.Scale(domain=kinds, range=[BLUE, ORANGE]),
            legend=alt.Legend(title=None, symbolType="square")))
        time_labels = time_base.mark_text(align="left", dx=5, color=INK, fontSize=12).encode(text="label:N")
        show((time_bars + time_labels).properties(height=110 + 70 * len(years)),
             "Recorded and untracked hours inside tracks, by study period")
        source("Percentages are shares of each period's track time.")

    with right, st.container(border=True):
        st.markdown("**How long do the untracked periods last?**")
        if holes.empty:
            st.info("No untracked period in this selection.")
        else:
            banded = holes.assign(band=pd.cut(holes["hole_h"] / 24, [0, 1, 3, 7, 14, np.inf], labels=GAP_BANDS))
            gaps = banded.groupby(["year", "band"], observed=False).size().rename("gaps").reset_index()
            gaps = gaps[gaps["year"].isin(years)]
            gaps["band"] = gaps["band"].astype(str)
            gaps["label"] = gaps["gaps"].map(lambda v: f"{v:,}")
            gap_base = alt.Chart(gaps).encode(
                x=alt.X("band:N", sort=GAP_BANDS, title="length of one untracked period", axis=alt.Axis(labelAngle=0)),
                xOffset=alt.XOffset("year:N", sort=years),
                y=alt.Y("gaps:Q", title="number of untracked periods",
                        scale=alt.Scale(domain=[0, float(gaps["gaps"].max()) * 1.15])),
                tooltip=[alt.Tooltip("year:N", title="Study period"), alt.Tooltip("band:N", title="Length"),
                         alt.Tooltip("gaps:Q", title="Untracked periods", format=",")])
            gap_bars = gap_base.mark_bar(cornerRadiusEnd=3).encode(color=alt.Color(
                "year:N", scale=alt.Scale(domain=years, range=[YEAR_COLOR[y] for y in years]),
                legend=alt.Legend(title="Study period", symbolType="square")))
            gap_labels = gap_base.mark_text(dy=-7, color=INK, fontSize=12).encode(text="label:N")
            show((gap_bars + gap_labels).properties(height=250),
                 "Number of untracked periods by length, per study period")
        source("Each untracked period is counted once.")



# --------------------------------------------------------------------------- #
# Tab 3 — Questionnaire
# --------------------------------------------------------------------------- #
with tabs[2]:
    st.subheader("What the questionnaires tell us about the gaps")
    st.caption("Always shows both study rounds.")
    left, right = st.columns([1.15, 1], gap="medium")
    with left:
        st.markdown("**Who has a questionnaire and who has GPS tracks**")
        st.dataframe(quest["link"].set_index("Study period").T.reset_index(names="Participant IDs"),
                     hide_index=True, width="stretch")
        st.caption("`G…` = rainy round (2018). `G_II_…` = dry round (2019). No ID is in both.")
    with right:
        rf = quest["removal_facts"]
        st.markdown("**Did participants say they took the GPS device off?**")
        tiles = st.columns(2)
        tiles[0].metric("Said they took it off at least once", f"{pct(rf['with_removal'], rf['participants']):.0f}%",
                        f"{rf['with_removal']} of {rf['participants']} participants",
                        delta_color="off", delta_arrow="off", border=True)
        tiles[1].metric("Typical time off (median)", f"{rf['median_declared_h']:.0f} h",
                        f"longest: {rf['max_declared_h']:.0f} h", delta_color="off", delta_arrow="off", border=True,
                        help="Number of removals × average length of a removal, for participants who reported one.")
        st.caption(f"{rf['none_over_24h']} of {rf['none_total']} who never took it off still have over a day untracked.")

    left, right = st.columns(2, gap="medium")
    with left, st.container(border=True):
        rainy = quest["missing"][quest["missing"]["Round"] == "Rainy"].sort_values("missing_pct").copy()
        rainy["label"] = rainy["missing_pct"].map(lambda v: f"{v:.0f}%")
        levels = ["Skipped by almost everyone (90% or more)", "Skipped by some"]
        rainy["level"] = np.where(rainy["missing_pct"] >= 90, levels[0], levels[1])
        n_high = int((rainy["missing_pct"] >= 90).sum())
        st.markdown(f"**Rainy round (2018): {n_high} of {len(rainy)} visit questions were skipped by almost everyone**"
                    if n_high else "**Rainy round (2018): how many participants skipped each question**")
        miss_base = alt.Chart(rainy).encode(
            y=alt.Y("question:N", sort=rainy["question"].tolist()[::-1], title=None,
                    axis=alt.Axis(ticks=False, domain=False)),
            x=alt.X("missing_pct:Q", title=f"% of the {quest['rounds'].get('Rainy', 0)} rainy-round participants with no answer",
                    scale=alt.Scale(domain=[0, 108], nice=False),
                    axis=alt.Axis(values=[0, 50, 100], grid=False, domain=False, ticks=False)),
            tooltip=[alt.Tooltip("question:N", title="Place visited in the last 2 weeks"),
                     alt.Tooltip("missing_pct:Q", title="No answer (%)", format=".1f")])
        miss_bars = miss_base.mark_bar(cornerRadiusEnd=4).encode(color=alt.Color(
            "level:N", scale=alt.Scale(domain=levels, range=[ORANGE, PUBLISHED_GREY]),
            legend=alt.Legend(title=None, symbolType="square", labelLimit=0)))
        half = alt.Chart(pd.DataFrame({"x": [50]})).mark_rule(color=INK2, strokeDash=[4, 3]).encode(x="x:Q")
        show((miss_bars + half
              + miss_base.mark_text(align="left", dx=5, color=INK, fontSize=12).encode(text="label:N")
              ).properties(height=330), "Share of rainy-round participants with no answer, per visit question")
        source(f"Dry round (2019, {quest['rounds'].get('Dry', 0)} participants): every question answered.")

    with right, st.container(border=True):
        st.markdown("**Reported time off vs untracked time**")
        compare = quest["removals"].groupby("group").agg(
            participants=("ID", "size"), declared=("declared_h", "median"), unrecorded=("unrecorded_h", "median")).reset_index()
        long = compare.melt(["group", "participants"], ["declared", "unrecorded"], var_name="kind", value_name="hours")
        kinds = ["Time off reported by participant", "Untracked time in GPS tracks"]
        long["kind"] = long["kind"].map({"declared": kinds[0], "unrecorded": kinds[1]})
        long["label"] = long["hours"].map(lambda v: f"{v:,.0f} h")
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
              ).properties(height=260), "Median reported time off and median untracked time, by removal group")
        source("Only participants with both a questionnaire and GPS tracks.")

    with st.expander("Limits of the questionnaire data"):
        st.markdown(f"""
- **The `RoundNb` column is unreliable.** In {quest['odd_roundnb']} rainy-round rows it simply counts 2, 3, 4 …
  along with the ID number, which looks like a spreadsheet fill-down mistake. We use the `Round` column instead.
- **We do not compare questionnaire answers with GPS visits.** The paper does this for 197 participants
  "with a complete dataset" (S6 and S7 Tables), but the released files do not say who those participants are or
  how a GPS visit was defined, so the comparison cannot be reproduced.
""")

st.caption("Reference: Pepey A. et al. (2022). Mobility evaluation by GPS tracking in a rural, low-income "
           "population in Cambodia. PLoS ONE 17(5): e0266460. Supplementary tables S1–S4.")
