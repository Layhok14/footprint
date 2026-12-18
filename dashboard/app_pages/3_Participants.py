"""Objective 3 — participant-level movement profiles and exposure normalization."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from lib.data import load_tracks, require_datasets
from lib.ui import caveat, page_header, sidebar_status

st.set_page_config(
    page_title="Objective 3 — Participants",
    page_icon=":material/group:",
    layout="wide",
)
sidebar_status()

page_header(
    "3",
    "Participant profiles",
    "How do movement characteristics (duration, segment length, and speed) vary across "
    "individual participants when accounting for unequal observation coverage?",
)
caveat()
require_datasets()

# --------------------------------------------------------------------------- #
# Palette — aligned with Objective 1 baseline & shared night-mode toggle
# --------------------------------------------------------------------------- #
NIGHT = bool(st.session_state.get("night_mode", False))
if NIGHT:
    INK, INK2, GRID = "#fafafa", "#b0b8c4", "#30363d"
    SURFACE = "#161b22"
else:
    INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
    SURFACE = "#ffffff"

BLUE, ORANGE, YELLOW = "#257de0", "#f47230", "#f2a600"
YEAR_ORDER = ["2018", "2019"]
YEAR_COLOR = {"2018": BLUE, "2019": ORANGE}
DAYNIGHT_ORDER = ["Day", "Night"]
LEVEL_ORDER = ["Participant medians (equal weight)", "All segments (pooled)"]
LEVEL_COLOR = {
    "Participant medians (equal weight)": BLUE,
    "All segments (pooled)": ORANGE,
}
COVERAGE_ORDER = ["Standard coverage", "Low coverage (< 24 h or < 500 segments)"]

MIN_RECORDED_H = 24.0
MIN_SEGMENTS = 500
ACTIVE_SPEED_KMH = 1.0

alt.data_transformers.disable_max_rows()


def style(chart: alt.Chart) -> alt.Chart:
    return (
        chart.configure(background="transparent")
        .configure_axis(
            gridColor=GRID,
            domainColor=GRID,
            tickColor=GRID,
            labelColor=INK2,
            titleColor=INK2,
            labelFontSize=12,
            titleFontSize=13,
            titleFontWeight="normal",
        )
        .configure_view(stroke=None)
        .configure_title(color=INK, fontSize=14, anchor="start")
        .configure_legend(labelColor=INK, titleColor=INK2, orient="top", labelFontSize=12)
    )


@st.cache_data(show_spinner="Computing participant profiles…")
def compute_participant_data(
    years: tuple[str, ...], daynight: str
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute participant-level summaries and pooled-vs-participant distribution stats."""
    tracks = load_tracks()
    mask = tracks["year"].isin(years)
    if daynight != "All":
        mask = mask & (tracks["DayNight"] == daynight)
    frame = tracks.loc[
        mask, ["ID", "year", "Duration_h", "Length_km", "Speed_km_h"]
    ].copy()
    if frame.empty:
        return pd.DataFrame(), pd.DataFrame()

    # 2018 (G001) and 2019 (G_II_001) IDs are never linked across study periods.
    frame["year_str"] = frame["year"].astype(str)
    frame["id_str"] = frame["ID"].astype(str)
    frame["pid"] = frame["year_str"] + ":" + frame["id_str"]
    frame["dur_min"] = frame["Duration_h"] * 60.0
    frame["len_m"] = frame["Length_km"] * 1000.0
    frame["active_h"] = np.where(
        frame["Speed_km_h"] > ACTIVE_SPEED_KMH, frame["Duration_h"], 0.0
    )

    grouped = frame.groupby("pid", sort=False)
    summary = grouped.agg(
        year=("year_str", "first"),
        ID=("id_str", "first"),
        records=("pid", "size"),
        recorded_h=("Duration_h", "sum"),
        total_km=("Length_km", "sum"),
        active_h=("active_h", "sum"),
        med_dur_min=("dur_min", "median"),
        med_len_m=("len_m", "median"),
        med_speed_kmh=("Speed_km_h", "median"),
    ).reset_index()

    # Vectorized P90 speed per participant avoids slow Python-level groupby quantiles.
    p90_speed = grouped["Speed_km_h"].quantile(0.90)
    summary["p90_speed_kmh"] = summary["pid"].map(p90_speed)

    valid_h = summary["recorded_h"] > 0
    summary["km_per_h"] = np.where(
        valid_h, summary["total_km"] / summary["recorded_h"], np.nan
    )
    summary["records_per_h"] = np.where(
        valid_h, summary["records"] / summary["recorded_h"], np.nan
    )
    summary["active_pct"] = np.where(
        valid_h, 100.0 * summary["active_h"] / summary["recorded_h"], np.nan
    )
    summary["low_coverage"] = (summary["recorded_h"] < MIN_RECORDED_H) | (
        summary["records"] < MIN_SEGMENTS
    )
    summary["coverage_label"] = np.where(
        summary["low_coverage"], COVERAGE_ORDER[1], COVERAGE_ORDER[0]
    )

    # Record-level pooled vs. equal-weight participant distribution stats.
    specs = [
        ("Segment duration (min)", "dur_min", "med_dur_min"),
        ("Segment length (m)", "len_m", "med_len_m"),
        ("Segment speed (km/h)", "Speed_km_h", "med_speed_kmh"),
    ]
    dist_rows = []
    for measure_label, seg_col, part_col in specs:
        for level, values in [
            (LEVEL_ORDER[0], summary[part_col].dropna()),
            (LEVEL_ORDER[1], frame[seg_col].dropna()),
        ]:
            if values.empty:
                continue
            p05, q1, med, q3, p95 = values.quantile([0.05, 0.25, 0.50, 0.75, 0.95])
            dist_rows.append(
                {
                    "measure": measure_label,
                    "level": level,
                    "p05": float(p05),
                    "q1": float(q1),
                    "median": float(med),
                    "mean": float(values.mean()),
                    "q3": float(q3),
                    "p95": float(p95),
                    "count": int(len(values)),
                }
            )

    summary = summary.sort_values(["year", "ID"]).reset_index(drop=True)
    return summary, pd.DataFrame(dist_rows)


# --------------------------------------------------------------------------- #
# Inline filter toolbar — Study period and Day / night only
# --------------------------------------------------------------------------- #
with st.container(border=True):
    col_year, col_day = st.columns(2, vertical_alignment="bottom")
    with col_year:
        year_filter = st.segmented_control(
            "Study period",
            ["All", *YEAR_ORDER],
            default="All",
            width="stretch",
            help="2018 and 2019 are separate field rounds; participant IDs are never linked across years.",
        )
    with col_day:
        day_filter = st.segmented_control(
            "Day / night",
            ["All", *DAYNIGHT_ORDER],
            default="All",
            width="stretch",
            help="Uses the supplied DayNight label (06:00–18:00 day, 18:00–06:00 night).",
        )

year_filter = year_filter or "All"
day_filter = day_filter or "All"
selected_years = tuple(YEAR_ORDER) if year_filter == "All" else (year_filter,)

summary, dist_stats = compute_participant_data(selected_years, day_filter)
if summary.empty:
    st.warning("No participant records match the current filters.")
    st.stop()

present_years = [y for y in YEAR_ORDER if y in set(summary["year"])]
year_palette = [YEAR_COLOR[y] for y in present_years]

# --------------------------------------------------------------------------- #
# KPI metric row
# --------------------------------------------------------------------------- #
n_total = len(summary)
n_low = int(summary["low_coverage"].sum())
counts_by_year = summary["year"].value_counts().to_dict()
year_breakdown = " · ".join(
    f"{counts_by_year.get(y, 0)} in {y}" for y in present_years
)
h_q25, h_med, h_q75 = summary["recorded_h"].quantile([0.25, 0.50, 0.75])
r_q25, r_med, r_q75 = summary["km_per_h"].quantile([0.25, 0.50, 0.75])
s_q25, s_med, s_q75 = summary["med_speed_kmh"].quantile([0.25, 0.50, 0.75])

kpi = st.columns(4)
kpi[0].metric(
    "Participants (year × ID)",
    f"{n_total:,}",
    f"{year_breakdown} · {n_low} low-coverage flagged",
    delta_color="off",
    delta_arrow="off",
    border=True,
    help="Counted separately per study period (2018:ID and 2019:ID are distinct cohorts).",
)
kpi[1].metric(
    "Median recorded time / ID",
    f"{h_med:,.1f} h",
    f"IQR {h_q25:,.1f}–{h_q75:,.1f} h",
    delta_color="off",
    delta_arrow="off",
    border=True,
    help="Sum of Duration_h per participant ID in the selected period and time of day.",
)
kpi[2].metric(
    "Median movement rate",
    f"{r_med:.2f} km / h",
    f"IQR {r_q25:.2f}–{r_q75:.2f} km / recorded h",
    delta_color="off",
    delta_arrow="off",
    border=True,
    help="Exposure-normalized rate: total Length_km divided by total Duration_h per participant.",
)
kpi[3].metric(
    "Median participant speed",
    f"{s_med:.2f} km/h",
    f"IQR {s_q25:.2f}–{s_q75:.2f} km/h",
    delta_color="off",
    delta_arrow="off",
    border=True,
    help="Distribution of each participant's median segment Speed_km_h.",
)

# Record concentration & ID-handling callout
sorted_rec = summary["records"].sort_values(ascending=False)
top20_n = max(1, int(np.floor(0.20 * len(sorted_rec))))
top20_share = 100.0 * sorted_rec.iloc[:top20_n].sum() / sorted_rec.sum()
st.info(
    f"**ID handling & exposure rule:** 2018 (`G001`) and 2019 (`G_II_001`) IDs belong to separate study rounds "
    f"and are keyed separately as `year:ID`. Because the top 20% of participants contribute **{top20_share:.1f}%** "
    f"of all segment records, cross-participant comparisons below use **recorded hours (`Duration_h`)** as an "
    f"explicit exposure denominator, and **{n_low}** low-coverage participants (`< {MIN_RECORDED_H:.0f} h` or "
    f"`< {MIN_SEGMENTS}` segments) are flagged rather than dropped.",
    icon=":material/info:",
)

# --------------------------------------------------------------------------- #
# Plot 1 — Participant-level vs. Record-level distributions
# --------------------------------------------------------------------------- #
st.subheader("1. Participant-level vs. record-level distributions")
st.caption(
    "Each participant counts once in blue (distribution of per-participant medians); every processed segment counts "
    "equally in orange (pooled records). Boxes span Q1–Q3, whiskers span the 5th–95th percentiles, vertical bars "
    "mark medians, and diamonds mark means."
)

cols_dist = st.columns(3, gap="medium")
for col_ui, measure_label in zip(
    cols_dist, ["Segment duration (min)", "Segment length (m)", "Segment speed (km/h)"]
):
    part = dist_stats[dist_stats["measure"] == measure_label].copy()
    if part.empty:
        continue
    x_max = float(max(part["p95"].max(), part["mean"].max())) * 1.12
    x_scale = alt.Scale(domain=[0, x_max], nice=True)
    y_enc = alt.Y(
        "level:N",
        sort=LEVEL_ORDER,
        title=None,
        axis=alt.Axis(labelLimit=210, labelFontWeight="bold"),
    )
    color_enc = alt.Color(
        "level:N",
        scale=alt.Scale(
            domain=LEVEL_ORDER,
            range=[LEVEL_COLOR[lvl] for lvl in LEVEL_ORDER],
        ),
        legend=None,
    )
    tips = [
        alt.Tooltip("level:N", title="Aggregation"),
        alt.Tooltip("count:Q", title="Observations", format=","),
        alt.Tooltip("p05:Q", title="P05", format=".2f"),
        alt.Tooltip("q1:Q", title="Q1", format=".2f"),
        alt.Tooltip("median:Q", title="Median", format=".2f"),
        alt.Tooltip("mean:Q", title="Mean", format=".2f"),
        alt.Tooltip("q3:Q", title="Q3", format=".2f"),
        alt.Tooltip("p95:Q", title="P95", format=".2f"),
    ]
    base = alt.Chart(part).encode(y=y_enc, tooltip=tips)
    whiskers = base.mark_rule(color=INK2, strokeWidth=1.5).encode(
        x=alt.X("p05:Q", title=measure_label, scale=x_scale),
        x2="p95:Q",
    )
    cap_lo = base.mark_tick(color=INK2, size=14, thickness=1.5).encode(x="p05:Q")
    cap_hi = base.mark_tick(color=INK2, size=14, thickness=1.5).encode(x="p95:Q")
    boxes = base.mark_bar(size=24, cornerRadius=3, opacity=0.88).encode(
        x="q1:Q", x2="q3:Q", color=color_enc
    )
    med_tick = base.mark_tick(color=INK, size=28, thickness=2.6).encode(x="median:Q")
    mean_dot = base.mark_point(
        shape="diamond", size=95, filled=True, color=YELLOW, stroke=INK, strokeWidth=1.2
    ).encode(x="mean:Q")
    med_text = base.mark_text(
        dy=-18, fontSize=11, fontWeight="bold", color=INK
    ).encode(x="median:Q", text=alt.Text("median:Q", format=".2f"))

    chart = (
        whiskers + cap_lo + cap_hi + boxes + med_tick + mean_dot + med_text
    ).properties(height=180, title=measure_label)
    with col_ui:
        with st.container(border=True):
            st.altair_chart(style(chart), width="stretch")

# --------------------------------------------------------------------------- #
# Plot 2 — Exposure-normalized movement profile (rate vs. active-time share)
# --------------------------------------------------------------------------- #
st.subheader("2. Participant mobility profile (exposure-normalized)")
st.caption(
    f"Each point is one participant (year × ID). Movement rate divides total distance by recorded hours "
    f"(Length_km ÷ Duration_h); active-time share is the percentage of recorded hours spent moving faster than "
    f"{ACTIVE_SPEED_KMH:.0f} km/h. Hollow diamonds mark low-coverage participants (< {MIN_RECORDED_H:.0f} h or "
    f"< {MIN_SEGMENTS} segments)."
)

profile_df = summary.dropna(subset=["km_per_h", "active_pct"]).copy()
with st.container(border=True):
    legend_year = alt.selection_point(fields=["year"], bind="legend")
    profile_scatter = (
        alt.Chart(profile_df)
        .mark_point(size=72, strokeWidth=1.6)
        .encode(
            x=alt.X(
                "active_pct:Q",
                title=f"Active-time share (% of recorded hours with speed > {ACTIVE_SPEED_KMH:.0f} km/h)",
                scale=alt.Scale(zero=True),
            ),
            y=alt.Y(
                "km_per_h:Q",
                title="Movement rate (km per recorded hour)",
                scale=alt.Scale(zero=True),
            ),
            color=alt.Color(
                "year:N",
                title="Study period",
                scale=alt.Scale(domain=present_years, range=year_palette),
            ),
            shape=alt.Shape(
                "coverage_label:N",
                title="Coverage flag",
                scale=alt.Scale(
                    domain=COVERAGE_ORDER, range=["circle", "diamond"]
                ),
            ),
            fillOpacity=alt.condition(
                alt.datum.low_coverage, alt.value(0.0), alt.value(0.75)
            ),
            opacity=alt.condition(legend_year, alt.value(0.95), alt.value(0.15)),
            tooltip=[
                alt.Tooltip("pid:N", title="Participant (year:ID)"),
                alt.Tooltip("coverage_label:N", title="Coverage"),
                alt.Tooltip("recorded_h:Q", title="Recorded hours", format=",.1f"),
                alt.Tooltip("total_km:Q", title="Total distance (km)", format=",.1f"),
                alt.Tooltip("records:Q", title="Segments", format=","),
                alt.Tooltip("km_per_h:Q", title="Rate (km / recorded h)", format=".2f"),
                alt.Tooltip("active_pct:Q", title="Active time (%)", format=".1f"),
                alt.Tooltip("med_speed_kmh:Q", title="Median speed (km/h)", format=".2f"),
                alt.Tooltip("p90_speed_kmh:Q", title="P90 speed (km/h)", format=".2f"),
            ],
        )
        .properties(
            height=360,
            title="Movement rate vs. active-time share across participants",
        )
        .add_params(legend_year)
    )
    st.altair_chart(style(profile_scatter), width="stretch")

# --------------------------------------------------------------------------- #
# Plot 3 — How unequal coverage distorts raw totals
# --------------------------------------------------------------------------- #
st.subheader("3. Why exposure normalization matters for cross-participant comparisons")

cov_df = summary.dropna(subset=["km_per_h"]).copy()
cov_df["pct_total_km"] = cov_df["total_km"].rank(pct=True) * 100.0
cov_df["pct_km_per_h"] = cov_df["km_per_h"].rank(pct=True) * 100.0
cov_df["rank_shift_pp"] = (cov_df["pct_total_km"] - cov_df["pct_km_per_h"]).abs()

rho_raw = float(cov_df["recorded_h"].rank().corr(cov_df["total_km"].rank()))
shift_20 = float((cov_df["rank_shift_pp"] > 20.0).mean() * 100.0)

st.caption(
    f"Raw total distance rises with recorded duration (Spearman ρ = {rho_raw:.2f}). Normalizing distance by "
    f"recorded hours shifts {shift_20:.1f}% of participants by more than 20 percentile points—showing why raw "
    f"totals must not be used to rank participants."
)

col_left, col_right = st.columns(2, gap="medium")
with col_left:
    with st.container(border=True):
        pts_raw = (
            alt.Chart(cov_df)
            .mark_point(size=60, strokeWidth=1.4)
            .encode(
                x=alt.X("recorded_h:Q", title="Recorded duration per participant (h)"),
                y=alt.Y("total_km:Q", title="Total recorded distance (km)"),
                color=alt.Color(
                    "year:N",
                    title="Study period",
                    scale=alt.Scale(domain=present_years, range=year_palette),
                ),
                shape=alt.Shape(
                    "coverage_label:N",
                    title="Coverage flag",
                    scale=alt.Scale(
                        domain=COVERAGE_ORDER, range=["circle", "diamond"]
                    ),
                ),
                fillOpacity=alt.condition(
                    alt.datum.low_coverage, alt.value(0.0), alt.value(0.7)
                ),
                tooltip=[
                    alt.Tooltip("pid:N", title="Participant"),
                    alt.Tooltip("recorded_h:Q", title="Recorded hours", format=",.1f"),
                    alt.Tooltip("total_km:Q", title="Total km", format=",.1f"),
                    alt.Tooltip("km_per_h:Q", title="Rate (km/h)", format=".2f"),
                ],
            )
        )
        thresh_rule = (
            alt.Chart(pd.DataFrame({"x": [MIN_RECORDED_H]}))
            .mark_rule(color=INK2, strokeDash=[5, 4], strokeWidth=1.5)
            .encode(x="x:Q")
        )
        thresh_label = (
            alt.Chart(
                pd.DataFrame(
                    {
                        "x": [MIN_RECORDED_H],
                        "y": [float(cov_df["total_km"].max()) * 0.96],
                        "label": [f" {MIN_RECORDED_H:.0f} h flag"],
                    }
                )
            )
            .mark_text(align="left", color=INK2, fontSize=11)
            .encode(x="x:Q", y="y:Q", text="label:N")
        )
        st.altair_chart(
            style(
                (pts_raw + thresh_rule + thresh_label).properties(
                    height=330,
                    title=f"Total distance vs. recorded duration (ρ = {rho_raw:.2f})",
                )
            ),
            width="stretch",
        )

with col_right:
    with st.container(border=True):
        diag = pd.DataFrame({"x": [0.0, 100.0], "y": [0.0, 100.0]})
        diag_line = (
            alt.Chart(diag)
            .mark_line(color=INK2, strokeDash=[5, 4], strokeWidth=1.5)
            .encode(x="x:Q", y="y:Q")
        )
        pts_shift = (
            alt.Chart(cov_df)
            .mark_point(size=60, strokeWidth=1.4)
            .encode(
                x=alt.X(
                    "pct_total_km:Q",
                    title="Percentile by raw total distance",
                    scale=alt.Scale(domain=[0, 100]),
                ),
                y=alt.Y(
                    "pct_km_per_h:Q",
                    title="Percentile by rate (km per recorded hour)",
                    scale=alt.Scale(domain=[0, 100]),
                ),
                color=alt.Color(
                    "year:N",
                    title="Study period",
                    scale=alt.Scale(domain=present_years, range=year_palette),
                ),
                shape=alt.Shape(
                    "coverage_label:N",
                    title="Coverage flag",
                    scale=alt.Scale(
                        domain=COVERAGE_ORDER, range=["circle", "diamond"]
                    ),
                ),
                fillOpacity=alt.condition(
                    alt.datum.low_coverage, alt.value(0.0), alt.value(0.7)
                ),
                tooltip=[
                    alt.Tooltip("pid:N", title="Participant"),
                    alt.Tooltip("recorded_h:Q", title="Recorded hours", format=",.1f"),
                    alt.Tooltip("total_km:Q", title="Total km", format=",.1f"),
                    alt.Tooltip("km_per_h:Q", title="Rate (km/h)", format=".2f"),
                    alt.Tooltip("pct_total_km:Q", title="Raw km percentile", format=".1f"),
                    alt.Tooltip("pct_km_per_h:Q", title="Normalized percentile", format=".1f"),
                    alt.Tooltip("rank_shift_pp:Q", title="Shift (pp)", format=".1f"),
                ],
            )
        )
        st.altair_chart(
            style(
                (diag_line + pts_shift).properties(
                    height=330,
                    title=f"Percentile shift after normalization ({shift_20:.1f}% shift > 20 pp)",
                )
            ),
            width="stretch",
        )

# --------------------------------------------------------------------------- #
# Plot 4 — Cohort distributions of normalized rate and upper-tail speed
# --------------------------------------------------------------------------- #
st.subheader("4. Cohort distribution by study period (2018 vs. 2019)")
st.caption(
    "Participant-level distributions shown separately by study period (dashed lines mark cohort medians). "
    "While median movement rates are comparable, 90th-percentile speeds separate slow-local profiles from "
    "motorized-transit profiles."
)


def binned_share_chart(
    df_in: pd.DataFrame, col: str, title: str, xlabel: str, n_bins: int = 24
) -> alt.Chart:
    vals = df_in[col].dropna()
    lo, hi = 0.0, float(vals.max()) if not vals.empty else 1.0
    hi = hi * 1.02 if hi > 0 else 1.0
    edges = np.linspace(lo, hi, n_bins + 1)
    centers = 0.5 * (edges[:-1] + edges[1:])
    rows = []
    med_rows = []
    for y in present_years:
        sub = df_in.loc[df_in["year"] == y, col].dropna().to_numpy()
        if len(sub) == 0:
            continue
        counts, _ = np.histogram(sub, bins=edges)
        pct = 100.0 * counts / len(sub)
        rows.append(
            pd.DataFrame(
                {"year": y, "x": centers, "pct": pct, "participants": counts}
            )
        )
        med_rows.append({"year": y, "med": float(np.median(sub))})

    hist_df = pd.concat(rows, ignore_index=True)
    med_df = pd.DataFrame(med_rows)
    base = alt.Chart(hist_df).encode(
        x=alt.X("x:Q", title=xlabel, scale=alt.Scale(domain=[0, hi])),
        y=alt.Y("pct:Q", title="% of participants in study period"),
        color=alt.Color(
            "year:N",
            title="Study period",
            scale=alt.Scale(domain=present_years, range=year_palette),
        ),
        tooltip=[
            alt.Tooltip("year:N", title="Study period"),
            alt.Tooltip("x:Q", title=xlabel, format=".2f"),
            alt.Tooltip("pct:Q", title="% of participants", format=".1f"),
            alt.Tooltip("participants:Q", title="Participants", format=","),
        ],
    )
    area = base.mark_area(opacity=0.22, interpolate="monotone")
    line = base.mark_line(strokeWidth=2.3, interpolate="monotone")
    med_rules = (
        alt.Chart(med_df)
        .mark_rule(strokeDash=[5, 4], strokeWidth=2)
        .encode(
            x="med:Q",
            color=alt.Color(
                "year:N",
                scale=alt.Scale(domain=present_years, range=year_palette),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("year:N", title="Study period"),
                alt.Tooltip("med:Q", title="Cohort median", format=".2f"),
            ],
        )
    )
    return (area + line + med_rules).properties(height=300, title=title)


col_c1, col_c2 = st.columns(2, gap="medium")
with col_c1:
    with st.container(border=True):
        st.altair_chart(
            style(
                binned_share_chart(
                    profile_df,
                    "km_per_h",
                    "Movement rate (km per recorded hour)",
                    "Distance per recorded hour (km/h)",
                )
            ),
            width="stretch",
        )
with col_c2:
    with st.container(border=True):
        st.altair_chart(
            style(
                binned_share_chart(
                    profile_df,
                    "p90_speed_kmh",
                    "Upper-tail speed (participant 90th-percentile speed)",
                    "Participant P90 segment speed (km/h)",
                )
            ),
            width="stretch",
        )

# --------------------------------------------------------------------------- #
# Participant summary table & CSV export (sorted neutrally, not ranked)
# --------------------------------------------------------------------------- #
st.subheader("Participant-level summary table")
st.caption(
    "Sorted by study period and participant ID (not ranked by raw totals). Low-coverage participants "
    f"(< {MIN_RECORDED_H:.0f} recorded hours or < {MIN_SEGMENTS} segments) are flagged for context."
)

export_df = summary[
    [
        "ID",
        "year",
        "coverage_label",
        "records",
        "recorded_h",
        "total_km",
        "km_per_h",
        "active_pct",
        "med_speed_kmh",
        "p90_speed_kmh",
        "med_len_m",
        "med_dur_min",
    ]
].rename(
    columns={
        "ID": "Participant ID",
        "year": "Study period",
        "coverage_label": "Coverage flag",
        "records": "Segments",
        "recorded_h": "Recorded hours",
        "total_km": "Total distance (km)",
        "km_per_h": "Rate (km / recorded h)",
        "active_pct": "Active time (%)",
        "med_speed_kmh": "Median speed (km/h)",
        "p90_speed_kmh": "P90 speed (km/h)",
        "med_len_m": "Median length (m)",
        "med_dur_min": "Median duration (min)",
    }
)

st.dataframe(
    export_df,
    hide_index=True,
    width="stretch",
    height=320,
    column_config={
        "Segments": st.column_config.NumberColumn(format="localized"),
        "Recorded hours": st.column_config.NumberColumn(format="%.1f"),
        "Total distance (km)": st.column_config.NumberColumn(format="%.1f"),
        "Rate (km / recorded h)": st.column_config.NumberColumn(format="%.2f"),
        "Active time (%)": st.column_config.NumberColumn(format="%.1f%%"),
        "Median speed (km/h)": st.column_config.NumberColumn(format="%.2f"),
        "P90 speed (km/h)": st.column_config.NumberColumn(format="%.2f"),
        "Median length (m)": st.column_config.NumberColumn(format="%.1f"),
        "Median duration (min)": st.column_config.NumberColumn(format="%.2f"),
    },
)
st.download_button(
    "Download participant summary (CSV)",
    export_df.to_csv(index=False).encode("utf-8"),
    file_name="objective3_participant_profiles.csv",
    mime="text/csv",
    icon=":material/download:",
)
