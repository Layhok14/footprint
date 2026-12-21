"""Objective 3: participant-level movement profiles and exposure normalization."""

from __future__ import annotations

import sys
from html import escape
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
    "How do movement characteristics (duration, segment length, and speed) vary across "
    "individual participants when accounting for unequal observation coverage?",
)
require_datasets()

# --------------------------------------------------------------------------- #
# Palette: Objective 1 baseline (see design.md)
# --------------------------------------------------------------------------- #
INK, INK2, GRID = "#191919", "#5c646c", "#e4e7ea"
CARD_BG, CARD_BORDER = "#ffffff", "#d8dde3"
PALE = "#c9cfd6"
BLUE, ORANGE = "#257de0", "#f47230"
YEAR_ORDER = ["2018", "2019"]
YEAR_COLOR = {"2018": BLUE, "2019": ORANGE}
DAYNIGHT_ORDER = ["Day", "Night"]

MIN_RECORDED_H = 24.0
MIN_SEGMENTS = 500
STRICT_RECORDED_H = 72.0
COVERAGE_ORDER = ["Standard coverage", f"Low coverage (under {MIN_RECORDED_H:.0f} h or under {MIN_SEGMENTS} segments)"]
SHIFT_BANDS = ["Under 10", "10 to 20", "20 to 40", "40 or more"]

alt.data_transformers.disable_max_rows()

st.markdown(f"""
<style>
.fp-kpis {{ display: grid; gap: 12px; margin: 4px 0 18px; }}
.fp-kpi {{ height: 116px; box-sizing: border-box; padding: 14px 16px; overflow: hidden;
           background: {CARD_BG}; border: 1px solid {CARD_BORDER}; border-radius: 8px; }}
.fp-kpi-label, .fp-kpi-note {{ color: {INK2}; font-size: 0.85rem; white-space: nowrap;
                               overflow: hidden; text-overflow: ellipsis; }}
.fp-kpi-value {{ color: {INK}; font-size: 1.7rem; font-weight: 600; line-height: 1.45;
                 white-space: nowrap; font-variant-numeric: tabular-nums; }}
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


def style(chart):
    return (chart.configure(background="transparent", padding={"left": 8, "right": 28, "top": 8, "bottom": 8})
            .configure_axis(gridColor=GRID, domainColor=GRID, tickColor=GRID, labelColor=INK2, titleColor=INK2,
                            labelFontSize=12, titleFontSize=13, titleFontWeight="normal", labelLimit=220)
            .configure_view(stroke=None)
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
        ("Length (m)", "m", "len_m", "med_len_m"),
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
    st.warning("No movement segments match the current filters.")
    st.stop()

present_years = [y for y in YEAR_ORDER if y in set(summary["year"])]
YEAR_SCALE = alt.Scale(domain=present_years, range=[YEAR_COLOR[y] for y in present_years])
YEAR_LEGEND = alt.Legend(title="Study year", symbolType="circle", symbolOpacity=1)
COVERAGE_SHAPE = alt.Shape("coverage_label:N", title="Coverage",
                           scale=alt.Scale(domain=COVERAGE_ORDER, range=["circle", "diamond"]))
scope_years = "2018 and 2019 combined" if len(present_years) > 1 else present_years[0]
scope_time = "day and night" if day_filter == "All" else f"{day_filter.lower()} only"

n_low = int(summary["low_coverage"].sum())
counts_by_year = summary["year"].value_counts()
ids_note = " + ".join(f"{int(counts_by_year.get(y, 0))} in {y}" for y in present_years)
ids_note += ", no overlap" if len(present_years) > 1 else ""
sorted_rec = summary["records"].sort_values(ascending=False)
top20_share = 100.0 * sorted_rec.iloc[:max(1, int(0.20 * len(sorted_rec)))].sum() / sorted_rec.sum()

# --------------------------------------------------------------------------- #
# Overview information
# --------------------------------------------------------------------------- #
st.subheader("Overview information")
st.caption(f"{scope_years}, {scope_time}. One row is one processed movement segment, not a person, "
           "a full trip, or a raw GPS point. A tracked ID is one participant ID in one study year.")
kpi_row([
    ("Total tracked IDs", f"{len(summary):,}", ids_note),
    ("Total movement segments", f"{int(summary['records'].sum()):,}", f"Top 20% of IDs hold {top20_share:.0f}%"),
    ("Total recorded hours", f"{summary['recorded_h'].sum():,.0f} h",
     f"Median {summary['recorded_h'].median():,.0f} h per tracked ID"),
    ("Total recorded distance", f"{summary['total_km'].sum():,.0f} km",
     f"{n_low} tracked IDs with low coverage"),
])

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
st.caption(f"Recorded time per tracked ID ranges from {cov['recorded_h'].min():,.1f} h to "
           f"{cov['recorded_h'].max():,.0f} h. Exposure normalization divides distance by recorded hours, "
           "so every tracked ID is compared per hour of data, not by how long the device ran.")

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
        color=alt.Color("year:N", scale=YEAR_SCALE, legend=YEAR_LEGEND),
        fillOpacity=alt.condition(alt.datum.low_coverage, alt.value(0.0), alt.value(0.65)))


left, right = st.columns(2, gap="large")
with left:
    st.markdown(f"**Step 1. Raw total distance mostly measures tracking time (ρ = {rho_raw:.2f})**")
    show((id_points(alt.Y("total_km:Q", title="Total recorded distance (km)")) + flag_rule + flag_label).properties(height=330),
         "Total recorded distance against recorded time, one point per tracked ID")
    st.caption("One point: one tracked ID. Hollow diamond: low coverage. Dashed line: 24 h.")
with right:
    st.markdown(f"**Step 2. Distance per recorded hour removes that link (ρ = {rho_norm:.2f})**")
    rate_cap = float(cov["km_per_h"].quantile(0.99)) * 1.15 or 1.0
    show((id_points(alt.Y("km_per_h:Q", title="Distance per recorded hour (km/h)",
                          scale=alt.Scale(domain=[0, rate_cap], nice=False))) + flag_rule + flag_label).properties(height=330),
         "Distance per recorded hour against recorded time, one point per tracked ID")
    st.caption("ρ: Spearman rank correlation with recorded time. View cut at the 99th percentile.")

left, right = st.columns(2, gap="large")
with left:
    st.markdown(f"**Step 3. Normalizing moves {shift_20:.0f}% of tracked IDs by more than 20 percentile points**")
    cov["shift_band"] = pd.cut(cov["rank_shift_pp"], [-0.1, 10, 20, 40, 100.1], labels=SHIFT_BANDS).astype(str)
    shift = cov.groupby("shift_band").size().reindex(SHIFT_BANDS, fill_value=0).rename("ids").reset_index()
    shift["share"] = shift["ids"] / shift["ids"].sum() * 100
    shift["label"] = [f"{s:.0f}% ({n})" for s, n in zip(shift["share"], shift["ids"])]
    shift["large"] = shift["shift_band"].isin(SHIFT_BANDS[2:])
    shift_x = alt.X("shift_band:N", sort=SHIFT_BANDS, title="Change in percentile rank (percentile points)",
                    axis=alt.Axis(labelAngle=0, ticks=False, domain=False))
    shift_y = alt.Y("share:Q", title="Share of tracked IDs (%)",
                    scale=alt.Scale(domain=[0, float(shift["share"].max()) * 1.2]))
    shift_tips = [alt.Tooltip("shift_band:N", title="Change in percentile rank (points)"),
                  alt.Tooltip("ids:Q", title="Number of tracked IDs (count)"),
                  alt.Tooltip("share:Q", title="Share of tracked IDs (%)", format=".1f")]
    shift_bars = alt.Chart(shift).mark_bar(cornerRadiusEnd=4, width={"band": 0.6}).encode(
        x=shift_x, y=shift_y, tooltip=shift_tips,
        color=alt.condition("datum.large", alt.value(BLUE), alt.value(PALE)))
    shift_labels = alt.Chart(shift).mark_text(dy=-8, color=INK, fontSize=13).encode(
        x=shift_x, y=shift_y, text="label:N")
    show((shift_bars + shift_labels).properties(height=300),
         "Share of tracked IDs by how far their rank moves after normalization")
    st.caption("Rank by total distance compared with rank by distance per recorded hour. Blue: more than 20 points.")

with right:
    st.markdown("**Step 4. Does the result depend on the low-coverage cut-off?**")
    strict = cov[cov["recorded_h"] >= STRICT_RECORDED_H]
    sensitivity = pd.DataFrame([
        (name, f"{len(d):,}", f"{spearman(d['recorded_h'], d['total_km']):.2f}",
         f"{spearman(d['recorded_h'], d['km_per_h']):.2f}", f"{d['km_per_h'].median():.2f}")
        for name, d in [
            ("All tracked IDs", cov),
            (f"Without low coverage (under {MIN_RECORDED_H:.0f} h or under {MIN_SEGMENTS} segments)",
             cov[~cov["low_coverage"]]),
            (f"Only {STRICT_RECORDED_H:.0f} h or more", strict),
        ]
    ], columns=["Tracked IDs included", "Number of tracked IDs (count)", "ρ with total distance",
                "ρ with distance per hour", "Median distance per recorded hour (km/h)"])
    html_table(sensitivity)
    st.caption("If ρ with distance per hour stays near 0 and the median stays similar on every row, "
               "the result does not depend on where the cut-off is set.")

st.markdown("**Method decisions**")
html_table(pd.DataFrame([
    ("Unit of comparison", "One tracked ID: one participant ID in one study year.",
     "2018 and 2019 use different ID series, so they are never linked."),
    ("Exposure", "Divide distance by recorded hours (sum of segment durations).",
     f"Recorded time differs up to {cov['recorded_h'].max() / max(cov['recorded_h'].min(), 0.1):,.0f} times "
     "between tracked IDs."),
    ("Untracked time", "Not counted as exposure.",
     "A gap in the record is not time without movement (Objective 4)."),
    ("Weighting", "Each tracked ID counts once, through its own median.",
     f"The top 20% of tracked IDs hold {top20_share:.0f}% of segments. Pooled median speed is "
     f"{pooled['median_speed_kmh']:.2f} km/h; the median of per-ID medians is "
     f"{summary['med_speed_kmh'].median():.2f} km/h."),
    ("Low coverage", f"{n_low} tracked IDs flagged, none removed.",
     "Step 4 checks whether the result changes without them."),
    ("Ranking", "Tracked IDs are not ranked as more or less mobile.",
     f"Raw totals mostly reflect recorded time (ρ = {rho_raw:.2f})."),
], columns=["Decision", "What we did", "Why"]))

# --------------------------------------------------------------------------- #
# Tracked-ID vs. pooled segment distributions
# --------------------------------------------------------------------------- #
LEVEL_ORDER = ["Tracked IDs (medians)", "All segments (pooled)"]
LEVEL_COLORS = [BLUE, ORANGE]
dist_df = pooled["dist"]

st.subheader("Tracked-ID vs. pooled segment distributions")
st.caption("Blue: each tracked ID counts once (per-ID median). Orange: every segment counts equally.")
st.markdown(box_legend_html(show_mean=True), unsafe_allow_html=True)
for col_ui, (measure_label, unit) in zip(
    st.columns(3, gap="small"),
    [("Duration (min)", "min"), ("Length (m)", "m"), ("Speed (km/h)", "km/h")],
):
    part = dist_df[dist_df["measure"] == measure_label]
    if part.empty:
        continue
    x_max = float(max(part["p95"].max(), part["mean"].max())) * 1.08 or 1.0
    y_enc = alt.Y(
        "level:N", sort=LEVEL_ORDER, title="Aggregation level",
        scale=alt.Scale(paddingInner=0.45, paddingOuter=0.45),
        axis=alt.Axis(labelLimit=130, ticks=False, domain=False),
    )
    tips = [
        alt.Tooltip("level:N", title="Aggregation level"),
        alt.Tooltip("count:Q", title="Number of observations (count)", format=","),
        alt.Tooltip("p05:Q", title=f"P05 ({unit})", format=",.2f"),
        alt.Tooltip("q1:Q", title=f"Q1 ({unit})", format=",.2f"),
        alt.Tooltip("median:Q", title=f"Median ({unit})", format=",.2f"),
        alt.Tooltip("mean:Q", title=f"Mean ({unit})", format=",.2f"),
        alt.Tooltip("q3:Q", title=f"Q3 ({unit})", format=",.2f"),
        alt.Tooltip("p95:Q", title=f"P95 ({unit})", format=",.2f"),
    ]
    base = alt.Chart(part).encode(y=y_enc, tooltip=tips)
    whisker = base.mark_rule(color=INK2, strokeWidth=1.6).encode(
        x=alt.X("p05:Q", title=measure_label, scale=alt.Scale(domain=[0, x_max], nice=False),
                axis=alt.Axis(tickCount=4)),
        x2="p95:Q",
    )
    caps = [base.mark_tick(color=INK2, size=12, thickness=1.6).encode(x=f"{p}:Q") for p in ("p05", "p95")]
    box = base.mark_bar(size=22, cornerRadius=3, opacity=0.9).encode(
        x="q1:Q", x2="q3:Q",
        color=alt.Color("level:N", scale=alt.Scale(domain=LEVEL_ORDER, range=LEVEL_COLORS), legend=None),
    )
    med = base.mark_tick(color=INK, size=24, thickness=2.6).encode(x="median:Q")
    mean_dot = base.mark_point(
        shape="diamond", size=65, filled=True, color="#ffffff", stroke=INK, strokeWidth=1.4,
    ).encode(x="mean:Q")
    med_txt = base.mark_text(dy=-18, fontSize=11, fontWeight="bold", color=INK).encode(
        x="median:Q", text="median_txt:N",
    )
    with col_ui:
        st.markdown(f"**{measure_label.split(' (')[0]} by aggregation level**")
        show(alt.layer(whisker, *caps, box, med, mean_dot, med_txt).properties(height=alt.Step(76)),
             f"Tracked-ID medians vs pooled segment distribution for {measure_label.lower()}")

# --------------------------------------------------------------------------- #
# Cohort distribution by study period
# --------------------------------------------------------------------------- #
def cohort_chart(col: str, xlabel: str, n_bins: int = 24) -> alt.LayerChart:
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
    base = alt.Chart(hist).encode(
        x=alt.X("x:Q", title=xlabel, scale=alt.Scale(domain=[0, edges[-1]], nice=False)),
        y=alt.Y("pct:Q", title="Share of tracked IDs (%)", stack=None,
                scale=alt.Scale(domain=[0, top], nice=False)),
        color=color,
        tooltip=[alt.Tooltip("year:N", title="Study year"), alt.Tooltip("x:Q", title=xlabel, format=".2f"),
                 alt.Tooltip("pct:Q", title="Share of tracked IDs (%)", format=".1f"),
                 alt.Tooltip("ids:Q", title="Number of tracked IDs (count)", format=",")])
    line = base.mark_line(strokeWidth=2.5, interpolate="monotone")
    rules = alt.Chart(med).mark_rule(strokeDash=[5, 4], strokeWidth=2).encode(
        x="med:Q", color=alt.Color("year:N", scale=YEAR_SCALE, legend=None),
        tooltip=[alt.Tooltip("year:N", title="Study year"), alt.Tooltip("med:Q", title=xlabel, format=".2f")])
    labels = alt.Chart(med).mark_text(align="left", dx=5, fontSize=12, fontWeight="bold").encode(
        x="med:Q", y="ypos:Q", text="label:N",
        color=alt.Color("year:N", scale=YEAR_SCALE, legend=None))
    return (line + rules + labels).properties(height=300)


st.subheader("Cohort distribution by study period")
st.caption("Each tracked ID counts once. Dashed lines: median of each study year. View cut at the 99th percentile.")
left, right = st.columns(2, gap="large")
with left:
    st.markdown("**Share of tracked IDs by distance per recorded hour**")
    show(cohort_chart("km_per_h", "Distance per recorded hour (km/h)"),
         "Distribution of distance per recorded hour across tracked IDs, by study year")
with right:
    st.markdown("**Share of tracked IDs by 90th percentile speed**")
    show(cohort_chart("p90_speed_kmh", "90th percentile speed (km/h)"),
         "Distribution of each tracked ID's 90th percentile speed, by study year")
