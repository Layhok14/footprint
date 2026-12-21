"""Objective 1: day/night and study-period patterns in recorded mobility."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from lib.data import load_tracks, require_datasets
from lib.ui import page_header, sidebar_status, sticky_filters

st.set_page_config(
    page_title="Objective 1: Day and night mobility", page_icon="", layout="wide"
)
sidebar_status()

page_header(
    "1",
    "Day and night mobility",
    "How do recorded mobility patterns differ between day and night?",
)

require_datasets()

# --------------------------------------------------------------------------- #
# Conventions (aligned with design.md and notebooks/objective1.ipynb)
# --------------------------------------------------------------------------- #
if st.session_state.get("night_mode"):
    INK, INK2, GRID = "#fafafa", "#b0b8c4", "#30363d"
else:
    INK, INK2, GRID = "#191919", "#5c646c", "#e4e7ea"
BLUE, ORANGE, YELLOW = "#257de0", "#f47230", "#f2a600"

DAYNIGHT_ORDER = ["Day", "Night"]
DAYNIGHT_COLOR = {"Day": YELLOW, "Night": BLUE}
YEAR_ORDER = ["2018", "2019"]
YEAR_COLOR = {"2018": BLUE, "2019": ORANGE}
MEASURES = [
    ("Duration_h", "Duration (h)"),
    ("Length_km", "Distance (km)"),
    ("Speed_km_h", "Speed (km/h)"),
]

alt.data_transformers.disable_max_rows()


def present_daynight(frame: pd.DataFrame) -> list[str]:
    labels = set(frame["DayNight"].dropna().unique())
    return [label for label in DAYNIGHT_ORDER if label in labels]


def counts_chart(frame: pd.DataFrame) -> alt.Chart:
    days = present_daynight(frame)
    years = [year for year in YEAR_ORDER if year in set(frame["year"])]
    counts = (
        frame.groupby(["year", "DayNight"], as_index=False)
        .size()
        .rename(columns={"size": "records"})
    )
    max_records = float(counts["records"].max()) if not counts.empty else 1.0
    select = alt.selection_point(fields=["year"], bind="legend")
    hover = alt.selection_point(
        on="pointerover", fields=["year", "DayNight"], empty=True
    )

    base = alt.Chart(counts).encode(
        x=alt.X(
            "DayNight:N",
            title="Time of day",
            sort=days,
            axis=alt.Axis(labelAngle=0, grid=False, labelColor=INK, titleColor=INK),
        ),
        xOffset=alt.XOffset("year:N", sort=years),
        y=alt.Y(
            "records:Q",
            title="Number of movement segments (count)",
            scale=alt.Scale(domain=[0, max_records * 1.15]),
            axis=alt.Axis(
                grid=True,
                gridColor=GRID,
                labelColor=INK,
                titleColor=INK,
                format=",",
            ),
        ),
        color=alt.condition(
            select,
            alt.Color(
                "year:N",
                scale=alt.Scale(domain=years, range=[YEAR_COLOR[y] for y in years]),
                title="Study year",
            ),
            alt.value("#d9d9d9"),
        ),
        opacity=alt.condition(hover, alt.value(1.0), alt.value(0.35)),
        tooltip=[
            alt.Tooltip("year:N", title="Study year"),
            alt.Tooltip("DayNight:N", title="Time of day"),
            alt.Tooltip("records:Q", title="Number of movement segments (count)", format=","),
        ],
    )
    bars = base.mark_bar()
    labels = base.mark_text(
        dy=-8,
        baseline="bottom",
        align="center",
        fontSize=12,
        fontWeight="bold",
    ).encode(
        text=alt.Text("records:Q", format=","),
        color=alt.value(INK),
    )
    return (
        (bars + labels)
        .properties(
            height=300,
            padding={"top": 20, "right": 16, "left": 8, "bottom": 8},
            title=alt.Title("Segments by time of day and study year", color=INK),
        )
        .add_params(select, hover)
    )


@st.cache_data(show_spinner=False)
def box_stats(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for day in present_daynight(frame):
        for column, label in MEASURES:
            values = frame.loc[frame["DayNight"] == day, column].dropna()
            positive = values[values > 0]
            if positive.empty:
                continue
            q1, median, q3 = positive.quantile([0.25, 0.5, 0.75])
            iqr = q3 - q1
            lo = positive[positive >= q1 - 1.5 * iqr].min()
            hi = positive[positive <= q3 + 1.5 * iqr].max()
            rows.append(
                {
                    "DayNight": day,
                    "measure": label,
                    "lo": lo,
                    "q1": q1,
                    "median": median,
                    "q3": q3,
                    "hi": hi,
                    "iqr": iqr,
                    "mean": positive.mean(),
                    "positive_records": len(positive),
                    "median_txt": (
                        f"med {median:,.3f}" if median < 1 else f"med {median:,.2f}"
                    ),
                    "q1_txt": f"{q1:,.3f}" if q1 < 1 else f"{q1:,.2f}",
                    "q3_txt": f"{q3:,.3f}" if q3 < 1 else f"{q3:,.2f}",
                }
            )
    return pd.DataFrame(rows)


def distribution_charts(frame: pd.DataFrame) -> dict[str, alt.Chart]:
    stats = box_stats(frame)
    days = present_daynight(frame)
    panels: dict[str, alt.Chart] = {}
    for _, label in MEASURES:
        part = stats[stats["measure"] == label]
        if part.empty:
            continue

        unit = label.split("(")[-1].rstrip(")") if "(" in label else ""
        unit_suffix = f" ({unit})" if unit else ""

        x_min = float(part[["lo", "mean"]].min().min()) * 0.85
        x_max = float(part[["hi", "mean"]].max().max()) * 1.18
        if x_min <= 0:
            x_min = float(part["lo"].min()) * 0.85

        hover = alt.selection_point(on="pointerover", fields=["DayNight"], empty=True)
        zoom = alt.selection_interval(bind="scales", encodings=["x"])
        tooltip = [
            alt.Tooltip("DayNight:N", title="Time of day"),
            alt.Tooltip("median:Q", title=f"Median{unit_suffix}", format=",.4f"),
            alt.Tooltip("mean:Q", title=f"Mean{unit_suffix}", format=",.4f"),
            alt.Tooltip("q1:Q", title=f"Q1{unit_suffix}", format=",.4f"),
            alt.Tooltip("q3:Q", title=f"Q3{unit_suffix}", format=",.4f"),
            alt.Tooltip("iqr:Q", title=f"IQR{unit_suffix}", format=",.4f"),
            alt.Tooltip("lo:Q", title=f"Lower whisker{unit_suffix}", format=",.4f"),
            alt.Tooltip("hi:Q", title=f"Upper whisker{unit_suffix}", format=",.4f"),
            alt.Tooltip("positive_records:Q", title="Number of positive segments (count)", format=","),
        ]
        base = alt.Chart(part).encode(
            x=alt.X("lo:Q"),
            opacity=alt.condition(hover, alt.value(1.0), alt.value(0.35)),
            tooltip=tooltip,
        )
        hit = base.mark_bar(size=64, opacity=0.0).encode(
            x="lo:Q",
            x2="hi:Q",
            opacity=alt.value(0.0),
        )
        whisker = base.mark_rule(color=INK2, strokeWidth=1.8).encode(
            x="lo:Q", x2="hi:Q"
        )
        lo_cap = base.mark_tick(size=18, thickness=1.8, color=INK2).encode(x="lo:Q")
        hi_cap = base.mark_tick(size=18, thickness=1.8, color=INK2).encode(x="hi:Q")
        box = base.mark_bar(
            size=30,
            cornerRadius=4,
            stroke=INK,
            strokeWidth=1.0,
            opacity=0.88,
        ).encode(
            x="q1:Q",
            x2="q3:Q",
            color=alt.Color(
                "DayNight:N",
                scale=alt.Scale(
                    domain=DAYNIGHT_ORDER,
                    range=[DAYNIGHT_COLOR[d] for d in DAYNIGHT_ORDER],
                ),
                legend=None,
            ),
        )
        median = base.mark_tick(size=32, thickness=3.0, color=INK).encode(x="median:Q")
        mean_dot = base.mark_point(
            shape="diamond",
            size=70,
            filled=True,
            color="#ffffff",
            stroke=INK,
            strokeWidth=1.4,
        ).encode(x="mean:Q")
        median_label = base.mark_text(
            dy=-25,
            fontSize=12,
            fontWeight="bold",
            color=INK,
        ).encode(x="median:Q", text="median_txt:N")
        q1_label = base.mark_text(dy=26, fontSize=11, color=INK2).encode(
            x="q1:Q", text="q1_txt:N"
        )
        q3_label = base.mark_text(dy=26, fontSize=11, color=INK2).encode(
            x="q3:Q", text="q3_txt:N"
        )
        panels[label] = (
            (
                whisker
                + lo_cap
                + hi_cap
                + box
                + median
                + mean_dot
                + median_label
                + q1_label
                + q3_label
                + hit
            )
            .encode(
                x=alt.X(
                    scale=alt.Scale(type="log", domain=[x_min, x_max], nice=True),
                    axis=alt.Axis(
                        grid=True,
                        gridColor=GRID,
                        gridDash=[2, 2],
                        tickCount=5,
                        labelColor=INK,
                        titleColor=INK2,
                        labelFontSize=12,
                        titleFontSize=13,
                        titlePadding=8,
                    ),
                    title=label,
                ),
                y=alt.Y(
                    "DayNight:N",
                    title="Time of day",
                    sort=days,
                    scale=alt.Scale(paddingInner=0.55, paddingOuter=0.5),
                    axis=alt.Axis(
                        labelFontSize=12,
                        labelFontWeight="bold",
                        labelColor=INK,
                        titleColor=INK2,
                        titleFontSize=13,
                        titlePadding=10,
                    ),
                ),
            )
            .properties(
                height=alt.Step(115),
                padding={"top": 12, "right": 16, "left": 8, "bottom": 8},
                title=alt.Title(
                    f"{label} distribution",
                    subtitle="Log scale (each step is 10x larger); diamond marks mean",
                    fontSize=15,
                    subtitleFontSize=12,
                    subtitleColor=INK2,
                    color=INK,
                    offset=10,
                ),
            )
            .add_params(hover, zoom)
        )
    return panels


@st.cache_data(show_spinner=False)
def _period_hist_data(
    frame: pd.DataFrame, day: str, column: str, years: tuple[str, ...]
) -> pd.DataFrame:
    all_pos = frame.loc[frame["DayNight"] == day, column].to_numpy()
    all_pos = all_pos[np.isfinite(all_pos) & (all_pos > 0)]
    if len(all_pos) == 0:
        return pd.DataFrame()
    log_min, log_max = np.log10(all_pos.min()), np.log10(all_pos.max())
    bin_edges = np.logspace(log_min, log_max, 32)
    bin_centers = np.sqrt(bin_edges[:-1] * bin_edges[1:])

    rows = []
    for year in years:
        values = frame.loc[
            (frame["year"] == year) & (frame["DayNight"] == day), column
        ].to_numpy()
        values = values[np.isfinite(values) & (values > 0)]
        if len(values) == 0:
            continue
        counts, _ = np.histogram(values, bins=bin_edges)
        pct = counts / len(values) * 100
        rows.append(
            pd.DataFrame(
                {"year": year, "value": bin_centers, "pct": pct, "count": counts}
            )
        )
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def period_distribution_charts(
    frame: pd.DataFrame, column: str, measure_label: str
) -> dict[str, alt.Chart]:
    days = present_daynight(frame)
    years = tuple(year for year in YEAR_ORDER if year in set(frame["year"]))
    charts: dict[str, alt.Chart] = {}

    for day in days:
        data = _period_hist_data(frame, day, column, years)
        if data.empty:
            continue

        legend_sel = alt.selection_point(fields=["year"], bind="legend")
        nearest = alt.selection_point(nearest=True, on="pointerover", empty=False)
        y_title = "Share of segments (%)"
        y_max = min(100.0, float(data["pct"].max()) * 1.15) if not data.empty else 100.0

        base = alt.Chart(data).encode(
            x=alt.X(
                "value:Q",
                scale=alt.Scale(type="log", nice=True),
                title=measure_label,
                axis=alt.Axis(
                    grid=True,
                    gridColor=GRID,
                    gridDash=[2, 2],
                    tickCount=4,
                    labelColor=INK,
                    titleColor=INK2,
                    labelFontSize=12,
                    titleFontSize=13,
                    titlePadding=8,
                ),
            ),
            y=alt.Y(
                "pct:Q",
                stack=None,
                scale=alt.Scale(domain=[0, y_max]),
                title=y_title,
                axis=alt.Axis(
                    grid=True,
                    gridColor=GRID,
                    gridDash=[2, 2],
                    labelColor=INK,
                    titleColor=INK2,
                    labelFontSize=12,
                    titleFontSize=13,
                    titlePadding=10,
                ),
            ),
            color=alt.Color(
                "year:N",
                scale=alt.Scale(domain=years, range=[YEAR_COLOR[y] for y in years]),
                legend=alt.Legend(
                    title="Study year",
                    orient="top",
                    labelFontSize=12,
                    titleFontSize=12,
                ),
            ),
        )

        # Unstacked area (stack=None) prevents 2018 and 2019 shares from summing past 100%.
        areas = base.mark_area(opacity=0.2, interpolate="linear").encode(
            opacity=alt.condition(legend_sel, alt.value(0.2), alt.value(0.03)),
        )
        lines = base.mark_line(strokeWidth=2.5, interpolate="linear").encode(
            opacity=alt.condition(legend_sel, alt.value(1.0), alt.value(0.2)),
        )
        points = (
            base.mark_circle(size=80)
            .encode(
                opacity=alt.condition(nearest, alt.value(1.0), alt.value(0.0)),
                tooltip=[
                    alt.Tooltip("year:N", title="Study year"),
                    alt.Tooltip("value:Q", title=measure_label, format=".3f"),
                    alt.Tooltip("pct:Q", title=y_title, format=".1f"),
                    alt.Tooltip("count:Q", title="Segments in bin", format=","),
                ],
            )
            .add_params(nearest)
        )

        charts[day] = (
            (areas + lines + points)
            .properties(
                height=260,
                padding={"top": 12, "right": 16, "left": 8, "bottom": 8},
                title=alt.Title(
                    f"{day}: {measure_label}",
                    subtitle="Log scale (each step is 10x larger)",
                    fontSize=15,
                    subtitleFontSize=12,
                    subtitleColor=INK2,
                    color=INK,
                    offset=10,
                ),
            )
            .configure_view(stroke=None)
            .add_params(legend_sel)
        )

    return charts


# --------------------------------------------------------------------------- #
# Filters: Study period and Day / night only
# --------------------------------------------------------------------------- #
tracks = load_tracks()

sticky_filters("dn_filters")  # the filter row stays at the top while scrolling
with st.container(border=True, key="dn_filters"):
    filter_cols = st.columns([1.0, 1.0], vertical_alignment="bottom")
    with filter_cols[0]:
        year_filter = st.segmented_control(
            "Study period",
            ["All", *YEAR_ORDER],
            default="All",
            required=True,
            width="stretch",
            help="2018 and 2019 are separate study years; tracked IDs are not linked across years.",
        )
    with filter_cols[1]:
        period = st.segmented_control(
            "Day / night",
            ["All", *DAYNIGHT_ORDER],
            default="All",
            required=True,
            width="stretch",
        )

year_filter = year_filter or "All"
period = period or "All"
years = YEAR_ORDER if year_filter == "All" else [year_filter]

frame = tracks[tracks["year"].isin(years)]
if period != "All":
    frame = frame[frame["DayNight"] == period]

if frame.empty:
    st.warning("No records match the current filters.")
    st.stop()

scope_period = "2018 and 2019 combined" if year_filter == "All" else year_filter
scope_day = "day and night" if period == "All" else period.lower()
st.caption(
    f"Showing {scope_period} ({scope_day}): {len(frame):,} movement segments, "
    f"{frame['Duration_h'].sum():,.0f} recorded hours."
)

# --------------------------------------------------------------------------- #
# Charts: segment counts + distributions for all three measures
# --------------------------------------------------------------------------- #
days = present_daynight(frame)
box_charts = distribution_charts(frame)

st.altair_chart(counts_chart(frame), width="stretch")

for column, label in MEASURES:
    st.subheader(label)
    if label in box_charts:
        st.altair_chart(box_charts[label], width="stretch")
    else:
        st.info(f"No positive records for {label}.")

    period_charts = period_distribution_charts(frame, column, label)
    if any(day in period_charts for day in days):
        dist_cols = st.columns(len(days))
        for col_ui, day in zip(dist_cols, days):
            if day in period_charts:
                with col_ui:
                    st.altair_chart(period_charts[day], width="stretch")
