"""Objective 3: participant-level movement profiles and exposure normalization."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from lib.data import load_tracks, require_datasets
from lib.ui import box_legend_html, page_header, sticky_filters

st.set_page_config(page_title="Objective 3: Participants", page_icon=":material/group:", layout="wide")

page_header(
    "3",
    "Participant profiles",
    "How do movement characteristics (duration, distance, and speed) vary across "
    "individual participants when accounting for unequal observation coverage?",
)
require_datasets()

# --------------------------------------------------------------------------- #
# Palette: Objective 1 baseline (see design.md)
# --------------------------------------------------------------------------- #
INK, INK2, GRID = "#191919", "#5c646c", "#e4e7ea"
CARD_BG = "#ffffff"
PALE = "#c9cfd6"  # light grey for the comparison group, as in Objective 4
BLUE, ORANGE = "#257de0", "#f47230"
# Highlight vs comparison, as in Objective 4: blue = what to read, light grey = the rest.
HIGHLIGHT, CONTEXT = BLUE, PALE
YEAR_ORDER = ["2018", "2019"]
YEAR_COLOR = {"2018": BLUE, "2019": ORANGE}
DAYNIGHT_ORDER = ["Day", "Night"]

MIN_RECORDED_H = 24.0
MIN_SEGMENTS = 500
COVERAGE_ORDER = ["Standard coverage", "Low coverage"]
SHIFT_BANDS = ["Under 10", "10 to 20", "20 to 40", "40 or more"]

alt.data_transformers.disable_max_rows()

def style(chart):
    """One chart style, matching the Objective 1 and 2 titles, axes and spacing."""
    return (chart.configure(background="transparent", padding={"left": 8, "right": 16, "top": 16, "bottom": 8})
            .configure_axis(gridColor=GRID, gridDash=[2, 2], domainColor=GRID, tickColor=GRID,
                            labelColor=INK, titleColor=INK2, labelFontSize=12, titleFontSize=13,
                            titleFontWeight="normal", labelLimit=220)
            .configure_axisX(titlePadding=8)
            .configure_axisY(titlePadding=10)
            .configure_view(stroke=None)
            .configure_title(color=INK, fontSize=15, fontWeight=600, anchor="middle", offset=12,
                             subtitleColor=INK2, subtitleFontSize=12)
            .configure_legend(labelColor=INK, titleColor=INK2, orient="top", labelFontSize=12, titleFontSize=12,
                              labelLimit=0))


def show(chart, alt_text: str) -> None:
    st.altair_chart(style(chart), width="stretch", alt=alt_text)


def spearman(a: pd.Series, b: pd.Series) -> float:
    pair = pd.concat([a, b], axis=1).dropna()
    return float(pair.iloc[:, 0].rank().corr(pair.iloc[:, 1].rank())) if len(pair) >= 3 else float("nan")


@st.cache_data(show_spinner="Computing participant profiles...")
def compute_participant_data(years: tuple[str, ...], daynight: str) -> tuple[pd.DataFrame, dict]:
    """One row per tracked ID (year:ID), plus pooled segment-level figures."""
    tracks = load_tracks()
    mask = tracks["year"].astype(str).isin(years)
    if daynight != "All":
        mask &= tracks["DayNight"] == daynight
    frame = tracks.loc[mask, ["ID", "year", "Duration_h", "Length_km", "Speed_km_h"]].copy()
    if frame.empty:
        return pd.DataFrame(), {}

    # 2018 (G001) and 2019 (G_II_001) IDs are never linked across study periods.
    frame["year"] = frame["year"].astype(str)
    frame["ID"] = frame["ID"].astype(str)
    frame["pid"] = frame["year"] + ":" + frame["ID"]
    frame["dur_min"] = frame["Duration_h"] * 60.0
    frame["len_m"] = frame["Length_km"] * 1000.0
    grouped = frame.groupby("pid", sort=False)
    summary = grouped.agg(
        year=("year", "first"), ID=("ID", "first"), records=("pid", "size"),
        recorded_h=("Duration_h", "sum"), total_km=("Length_km", "sum"),
        med_dur_min=("dur_min", "median"), med_len_m=("len_m", "median"),
        med_speed_kmh=("Speed_km_h", "median"),
    ).reset_index()
    summary["p90_speed_kmh"] = summary["pid"].map(grouped["Speed_km_h"].quantile(0.90))
    summary["km_per_h"] = np.where(summary["recorded_h"] > 0, summary["total_km"] / summary["recorded_h"], np.nan)
    summary["low_coverage"] = (summary["recorded_h"] < MIN_RECORDED_H) | (summary["records"] < MIN_SEGMENTS)
    summary["coverage_label"] = np.where(summary["low_coverage"], COVERAGE_ORDER[1], COVERAGE_ORDER[0])

    dist_rows = []
    for measure_label, unit, seg_col, id_col in [
        ("Duration (min)", "min", "dur_min", "med_dur_min"),
        ("Distance (m)", "m", "len_m", "med_len_m"),
        ("Speed (km/h)", "km/h", "Speed_km_h", "med_speed_kmh"),
    ]:
        for level, vals in [
            ("Tracked IDs (medians)", summary[id_col].dropna()),
            ("All segments (pooled)", frame[seg_col].dropna()),
        ]:
            if vals.empty:
                continue
            p05, q1, med, q3, p95 = vals.quantile([0.05, 0.25, 0.50, 0.75, 0.95])
            med_val = float(med)
            dist_rows.append({
                "measure": measure_label, "unit": unit, "level": level,
                "p05": float(p05), "q1": float(q1), "median": med_val,
                "mean": float(vals.mean()),
                "q3": float(q3), "p95": float(p95), "count": int(len(vals)),
                "median_txt": f"median = {med_val:,.3f}" if med_val < 1 else f"median = {med_val:,.2f}",
            })

    pooled = {"median_speed_kmh": float(frame["Speed_km_h"].median()), "dist": pd.DataFrame(dist_rows)}
    return summary.sort_values(["year", "ID"]).reset_index(drop=True), pooled


# --------------------------------------------------------------------------- #
# Controls: Study period and Time of day (sticky, matching Obj 1 and 2)
# --------------------------------------------------------------------------- #
sticky_filters("p_filters")
with st.container(border=True, key="p_filters"):
    col_year, col_day = st.columns(2, vertical_alignment="bottom")
    with col_year:
        year_filter = st.segmented_control(
            "Study period",
            ["All", *YEAR_ORDER],
            default="All",
            required=True,
            width="stretch",
            help="2018 and 2019 are separate study years; tracked IDs are not linked across years.",
        )
    with col_day:
        day_filter = st.segmented_control(
            "Time of day",
            ["All", *DAYNIGHT_ORDER],
            default="All",
            required=True,
            width="stretch",
        )
year_filter = year_filter or "All"
day_filter = day_filter or "All"
selected_years = tuple(YEAR_ORDER) if year_filter == "All" else (year_filter,)

summary, pooled = compute_participant_data(selected_years, day_filter)
if summary.empty:
    st.info("No movement segments match these filters.")
    st.stop()

present_years = [y for y in YEAR_ORDER if y in set(summary["year"])]
YEAR_SCALE = alt.Scale(domain=present_years, range=[YEAR_COLOR[y] for y in present_years])
YEAR_LEGEND = alt.Legend(title="Study year", symbolType="circle", symbolOpacity=1)
COVERAGE_SHAPE = alt.Shape("coverage_label:N", title="Coverage", legend=None,
                           scale=alt.Scale(domain=COVERAGE_ORDER, range=["circle", "diamond"]))

period_txt = "2018 and 2019 combined" if year_filter == "All" else year_filter
day_txt = "day and night" if day_filter == "All" else day_filter.lower()
ids_by_year = summary["year"].value_counts()
ids_txt = " + ".join(f"{int(ids_by_year.get(y, 0))} in {y}" for y in present_years)
ids_txt += ", no overlap" if len(present_years) > 1 else ""
st.caption(f"Showing {period_txt} ({day_txt}): {int(summary['records'].sum()):,} movement segments, "
           f"{summary['recorded_h'].sum():,.0f} recorded hours, {len(summary):,} tracked IDs ({ids_txt}).")


def shared_key() -> str:
    """One key above Steps 1 and 2: study year colours and coverage shapes."""
    dot = ("<span style='display:inline-block;width:11px;height:11px;border-radius:50%;"
           "border:2px solid {c};margin:0 6px 0 14px;vertical-align:middle'></span>")
    diamond = ("<span style='display:inline-block;width:9px;height:9px;transform:rotate(45deg);"
               f"border:2px solid {INK2};margin:0 7px 0 16px;vertical-align:middle'></span>")
    years = "".join(dot.format(c=YEAR_COLOR[y]) + y for y in present_years)
    return (f"<div style='color:{INK};font-size:12px;margin:2px 0 4px'>"
            f"<span style='color:{INK2}'>Study year</span>{years}"
            f"<span style='color:{INK2};margin-left:28px'>Coverage</span>{dot.format(c=INK2)}Standard"
            f"{diamond}Low (under {MIN_RECORDED_H:.0f} h or under {MIN_SEGMENTS:,} segments)</div>")


# --------------------------------------------------------------------------- #
# Why exposure normalization matters
# --------------------------------------------------------------------------- #
cov = summary.dropna(subset=["km_per_h"]).copy()
rho_raw = spearman(cov["recorded_h"], cov["total_km"])
rho_norm = spearman(cov["recorded_h"], cov["km_per_h"])
cov["pct_total_km"] = cov["total_km"].rank(pct=True) * 100.0
cov["pct_km_per_h"] = cov["km_per_h"].rank(pct=True) * 100.0
cov["rank_shift_pp"] = (cov["pct_total_km"] - cov["pct_km_per_h"]).abs()
shift_20 = float((cov["rank_shift_pp"] > 20.0).mean() * 100.0)

st.subheader("Why exposure normalization matters for cross-participant comparisons")

x_scale = alt.Scale(domain=[0, float(cov["recorded_h"].max()) * 1.05], nice=False)
x_hours = alt.X("recorded_h:Q", title="Recorded time per tracked ID (h)", scale=x_scale)
point_tips = [alt.Tooltip("pid:N", title="Tracked ID"), alt.Tooltip("coverage_label:N", title="Coverage"),
              alt.Tooltip("recorded_h:Q", title="Recorded time (h)", format=",.1f"),
              alt.Tooltip("total_km:Q", title="Distance (km)", format=",.1f"),
              alt.Tooltip("km_per_h:Q", title="Distance per recorded hour (km/h)", format=".2f"),
              alt.Tooltip("records:Q", title="Number of movement segments (count)", format=",")]
flag_rule = alt.Chart(pd.DataFrame({"x": [MIN_RECORDED_H]})).mark_rule(
    color=INK2, strokeDash=[4, 3]).encode(x="x:Q")
flag_label = alt.Chart(pd.DataFrame({"x": [MIN_RECORDED_H], "label": [f" {MIN_RECORDED_H:.0f} h"]})).mark_text(
    align="left", baseline="top", dy=6, color=INK2, fontSize=11).encode(
    x="x:Q", y=alt.value(0), text="label:N")


def id_points(y: alt.Y) -> alt.Chart:
    return alt.Chart(cov).mark_point(size=55, strokeWidth=1.4, clip=True).encode(
        x=x_hours, y=y, shape=COVERAGE_SHAPE, tooltip=point_tips,
        color=alt.Color("year:N", scale=YEAR_SCALE, legend=None),
        fillOpacity=alt.condition(alt.datum.low_coverage, alt.value(0.0), alt.value(0.65)))


if abs(rho_norm) < 0.2:
    step2_note = f"Step 2. Per recorded hour, the link with recorded time disappears, ρ = {rho_norm:.2f}"
elif rho_norm < 0:
    step2_note = f"Step 2. Per recorded hour, the link with recorded time reverses, ρ = {rho_norm:.2f}"
else:
    step2_note = f"Step 2. Per recorded hour, a weaker link with recorded time remains, ρ = {rho_norm:.2f}"
step1_title = alt.TitleParams("Total distance by recorded time",
                              subtitle=f"Step 1. Rises with recorded time, ρ = {rho_raw:.2f}")
step2_title = alt.TitleParams("Distance per recorded hour by recorded time", subtitle=step2_note)

st.markdown(shared_key(), unsafe_allow_html=True)
left, right = st.columns(2, gap="large")
with left:
    show((id_points(alt.Y("total_km:Q", title="Total recorded distance (km)")) + flag_rule + flag_label).properties(
        height=330, title=step1_title),
         "Scatter plot of total distance by recorded time, one point per tracked ID.")
with right:
    rate_cap = float(cov["km_per_h"].quantile(0.99)) * 1.15 or 1.0
    show((id_points(alt.Y("km_per_h:Q", title="Distance per recorded hour (km/h)",
                          scale=alt.Scale(domain=[0, rate_cap], nice=False))) + flag_rule + flag_label).properties(
        height=330, title=step2_title),
         "Scatter plot of distance per recorded hour by recorded time, one point per tracked ID.")

cov["shift_band"] = pd.cut(cov["rank_shift_pp"], [-0.1, 10, 20, 40, 100.1], labels=SHIFT_BANDS).astype(str)
shift = cov.groupby("shift_band").size().reindex(SHIFT_BANDS, fill_value=0).rename("ids").reset_index()
shift["share"] = shift["ids"] / shift["ids"].sum() * 100
shift["label"] = [f"{s:.0f}% ({n})" for s, n in zip(shift["share"], shift["ids"])]
shift["large"] = shift["shift_band"].isin(SHIFT_BANDS[2:])
shift_y = alt.Y("shift_band:N", sort=SHIFT_BANDS, title="Change in percentile rank (percentile points)",
                axis=alt.Axis(ticks=False, domain=False))
shift_x = alt.X("share:Q", title="Share of tracked IDs (%)",
                scale=alt.Scale(domain=[0, float(shift["share"].max()) * 1.5]))
shift_tips = [alt.Tooltip("shift_band:N", title="Change in percentile rank (points)"),
              alt.Tooltip("ids:Q", title="Number of tracked IDs (count)"),
              alt.Tooltip("share:Q", title="Share of tracked IDs (%)", format=".1f")]
shift_bars = alt.Chart(shift).mark_bar(cornerRadiusEnd=4, height={"band": 0.65}).encode(
    x=shift_x, y=shift_y, tooltip=shift_tips,
    color=alt.condition("datum.large", alt.value(HIGHLIGHT), alt.value(CONTEXT)))
shift_labels = alt.Chart(shift).mark_text(align="left", dx=8, color=INK, fontSize=12).encode(
    x=shift_x, y=shift_y, text="label:N")
show((shift_bars + shift_labels).properties(
    height=alt.Step(44), title=alt.TitleParams(
        "Tracked IDs by change in percentile rank",
        subtitle=f"Step 3. {shift_20:.0f}% move more than 20 percentile points after normalization")),
     "Bar chart of share of tracked IDs by change in percentile rank.")
st.caption("ρ: Spearman rank correlation with recorded time. Rank change: rank by total distance compared with "
           "rank by distance per recorded hour. Dark bars: more than 20 points. Scatter view cut at the 99th percentile.")

# --------------------------------------------------------------------------- #
# Box plots (full width, one per measure, aligned with Objectives 1 and 2)
# --------------------------------------------------------------------------- #
LEVEL_ORDER = ["Tracked IDs (medians)", "All segments (pooled)"]
LEVEL_COLORS = [HIGHLIGHT, CONTEXT]
dist_df = pooled["dist"]


def level_box_plot(part: pd.DataFrame, measure_label: str, unit: str) -> alt.LayerChart:
    """Box (P25 to P75), whiskers (P5 to P95), median and mean for each aggregation level."""
    x_max = float(max(part["p95"].max(), part["mean"].max())) * 1.08 or 1.0
    y_enc = alt.Y(
        "level:N", sort=LEVEL_ORDER, title="Aggregation level",
        scale=alt.Scale(paddingInner=0.55, paddingOuter=0.5),
        axis=alt.Axis(labelFontWeight="bold", ticks=False, domain=False),
    )
    tips = [
        alt.Tooltip("level:N", title="Aggregation level"),
        alt.Tooltip("count:Q", title="Number of observations (count)", format=","),
        alt.Tooltip("p05:Q", title=f"5th percentile ({unit})", format=",.2f"),
        alt.Tooltip("q1:Q", title=f"25th percentile ({unit})", format=",.2f"),
        alt.Tooltip("median:Q", title=f"Median ({unit})", format=",.2f"),
        alt.Tooltip("mean:Q", title=f"Mean ({unit})", format=",.2f"),
        alt.Tooltip("q3:Q", title=f"75th percentile ({unit})", format=",.2f"),
        alt.Tooltip("p95:Q", title=f"95th percentile ({unit})", format=",.2f"),
    ]
    base = alt.Chart(part).encode(y=y_enc, tooltip=tips)
    whisker = base.mark_rule(color=INK2, strokeWidth=1.8).encode(
        x=alt.X("p05:Q", title=measure_label, scale=alt.Scale(domain=[0, x_max], nice=False),
                axis=alt.Axis(tickCount=5)),
        x2="p95:Q",
    )
    caps = [base.mark_tick(color=INK2, size=18, thickness=1.8).encode(x=f"{p}:Q") for p in ("p05", "p95")]
    box = base.mark_bar(size=30, cornerRadius=4, stroke=INK, strokeWidth=1.0, opacity=0.88).encode(
        x="q1:Q", x2="q3:Q",
        color=alt.Color("level:N", scale=alt.Scale(domain=LEVEL_ORDER, range=LEVEL_COLORS), legend=None),
    )
    median = base.mark_tick(color=INK, size=32, thickness=3.0).encode(x="median:Q")
    mean_dot = base.mark_point(
        shape="diamond", size=70, filled=True, color=CARD_BG, stroke=INK, strokeWidth=1.4,
    ).encode(x="mean:Q")
    return alt.layer(whisker, *caps, box, median, mean_dot).properties(
        height=alt.Step(80), title=f"Segment {measure_label.split(' (')[0].lower()} by aggregation level")


st.subheader("Typical segment: each tracked ID counted once vs all segments pooled")
st.markdown(box_legend_html(show_mean=True), unsafe_allow_html=True)
for measure_label, unit in [("Duration (min)", "min"), ("Distance (m)", "m"), ("Speed (km/h)", "km/h")]:
    part = dist_df[dist_df["measure"] == measure_label]
    if part.empty:
        st.info(f"No valid measurements for {measure_label}.")
        continue
    show(level_box_plot(part, measure_label, unit),
         f"Box plot of segment {measure_label.split(' (')[0].lower()} by aggregation level.")
st.caption("Box: 25th to 75th percentile. Dark tick: median. Diamond: mean. Whiskers: 5th to 95th percentile. "
           "Tracked IDs (medians): each tracked ID counts once. All segments (pooled): every segment counts once.")

# --------------------------------------------------------------------------- #
# Cohort distribution by study period
# --------------------------------------------------------------------------- #
def cohort_chart(col: str, xlabel: str, title: str, n_bins: int = 24) -> alt.LayerChart:
    vals = cov[col].dropna()
    hi = float(vals.quantile(0.99)) * 1.05 if not vals.empty else 1.0
    edges = np.linspace(0.0, hi or 1.0, n_bins + 1)
    centers = 0.5 * (edges[:-1] + edges[1:])
    rows, meds = [], []
    for y in present_years:
        sub = cov.loc[cov["year"] == y, col].dropna().clip(upper=edges[-1] - 1e-9).to_numpy()
        if len(sub) == 0:
            continue
        counts, _ = np.histogram(sub, bins=edges)
        rows.append(pd.DataFrame({"year": y, "x": centers, "pct": 100.0 * counts / len(sub), "ids": counts}))
        meds.append({"year": y, "med": float(np.median(sub)), "label": f"{y} median {np.median(sub):.1f}"})
    hist, med = pd.concat(rows, ignore_index=True), pd.DataFrame(meds)
    top = float(hist["pct"].max()) * 1.25
    med["ypos"] = [top * (0.97 - 0.09 * i) for i in range(len(med))]
    color = alt.Color("year:N", scale=YEAR_SCALE, legend=YEAR_LEGEND)
    legend_sel = alt.selection_point(fields=["year"], bind="legend")
    nearest = alt.selection_point(nearest=True, on="pointerover", empty=False)
    base = alt.Chart(hist).encode(
        x=alt.X("x:Q", title=xlabel, scale=alt.Scale(domain=[0, edges[-1]], nice=False)),
        y=alt.Y("pct:Q", title="Share of tracked IDs (%)", stack=None,
                scale=alt.Scale(domain=[0, top], nice=False)),
        color=color)
    # Unstacked areas, as in Objective 1, so each study year reads against the same axis.
    areas = base.mark_area(interpolate="linear").encode(
        opacity=alt.condition(legend_sel, alt.value(0.2), alt.value(0.03)))
    lines = base.mark_line(strokeWidth=2.5, interpolate="linear").encode(
        opacity=alt.condition(legend_sel, alt.value(1.0), alt.value(0.2)))
    points = base.mark_circle(size=80).encode(
        opacity=alt.condition(nearest, alt.value(1.0), alt.value(0.0)),
        tooltip=[alt.Tooltip("year:N", title="Study year"), alt.Tooltip("x:Q", title=xlabel, format=".2f"),
                 alt.Tooltip("pct:Q", title="Share of tracked IDs (%)", format=".1f"),
                 alt.Tooltip("ids:Q", title="Number of tracked IDs (count)", format=",")],
    ).add_params(nearest)
    rules = alt.Chart(med).mark_rule(strokeDash=[5, 4], strokeWidth=2).encode(
        x="med:Q", color=alt.Color("year:N", scale=YEAR_SCALE, legend=None),
        tooltip=[alt.Tooltip("year:N", title="Study year"), alt.Tooltip("med:Q", title=xlabel, format=".2f")])
    labels = alt.Chart(med).mark_text(align="left", dx=5, fontSize=12, fontWeight="bold").encode(
        x="med:Q", y="ypos:Q", text="label:N",
        color=alt.Color("year:N", scale=YEAR_SCALE, legend=None))
    return (areas + lines + points + rules + labels).properties(height=300, title=title).add_params(legend_sel)


st.subheader("Cohort distribution by study period")
left, right = st.columns(2, gap="large")
with left:
    show(cohort_chart("km_per_h", "Distance per recorded hour (km/h)",
                      "Share of tracked IDs by distance per recorded hour"),
         "Line chart of share of tracked IDs by distance per recorded hour and study year.")
with right:
    show(cohort_chart("p90_speed_kmh", "90th percentile speed (km/h)",
                      "Share of tracked IDs by 90th percentile speed"),
         "Line chart of share of tracked IDs by 90th percentile speed and study year.")
st.caption("Each tracked ID counts once. Dashed lines: median of each study year. Click a year in the legend to "
           "highlight it. View cut at the 99th percentile.")
