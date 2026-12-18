"""Objective 1 — day/night and study-period patterns in recorded mobility."""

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

st.set_page_config(page_title="Objective 1 — Day/Night", page_icon="", layout="wide")
sidebar_status()

page_header(
    "1",
    "Day and night mobility",
    "How do recorded mobility patterns differ between day and night?",
)
caveat()

require_datasets()

# --------------------------------------------------------------------------- #
# Conventions (kept in step with src/objective1.ipynb)
# --------------------------------------------------------------------------- #
if st.session_state.get("night_mode"):
    INK, INK2, GRID = "#fafafa", "#b0b8c4", "#30363d"
else:
    INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE = "#257de0", "#f47230"
YELLOW = "#f2a600"

DAYNIGHT_ORDER = ["Day", "Night"]
DAYNIGHT_COLOR = {"Day": YELLOW, "Night": BLUE}
YEAR_ORDER = ["2018", "2019"]
YEAR_COLOR = {"2018": BLUE, "2019": ORANGE}
MEASURES = [
    ("Duration_h", "duration (h)"),
    ("Length_km", "length (km)"),
    ("Speed_km_h", "speed (km/h)"),
]
MEASURE_LABELS = [label for _, label in MEASURES]

# ECDF data are thinned before they are sent to the browser.
alt.data_transformers.disable_max_rows()


def fmt(value: float, unit: str, digits: int = 2) -> str:
    return "n/a" if pd.isna(value) else f"{value:,.{digits}f} {unit}"


def present_daynight(frame: pd.DataFrame) -> list[str]:
    labels = set(frame["DayNight"].dropna().unique())
    return [label for label in DAYNIGHT_ORDER if label in labels]


def ecdf_points(values, max_points: int = 400):
    """Positive-value ECDF, thinned to at most max_points for plotting."""
    v = np.sort(np.asarray(values)[np.isfinite(values) & (values > 0)])
    n = len(v)
    if n == 0:
        return v, v, 0
    if n > max_points:
        idx = np.unique(np.linspace(0, n - 1, max_points).astype(int))
        return v[idx], (idx + 1) / n * 100, n
    return v, np.arange(1, n + 1) / n * 100, n


def counts_chart(frame: pd.DataFrame) -> alt.Chart:
    days = present_daynight(frame)
    years = [year for year in YEAR_ORDER if year in set(frame["year"])]
    counts = (
        frame.groupby(["year", "DayNight"], as_index=False)
        .size()
        .rename(columns={"size": "records"})
    )
    select = alt.selection_point(fields=["year"], bind="legend")
    hover = alt.selection_point(on="pointerover", fields=["year", "DayNight"], empty=True)

    base = alt.Chart(counts).encode(
        x=alt.X("DayNight:N", title=None, sort=days, axis=alt.Axis(labelAngle=0, grid=False)),
        xOffset=alt.XOffset("year:N", sort=years),
        y=alt.Y("records:Q", title="processed movement segments (records)"),
        color=alt.condition(
            select,
            alt.Color(
                "year:N",
                scale=alt.Scale(domain=years, range=[YEAR_COLOR[y] for y in years]),
                title="release",
            ),
            alt.value("#d9d9d9"),
        ),
        opacity=alt.condition(hover, alt.value(1.0), alt.value(0.35)),
        tooltip=[
            alt.Tooltip("year:N", title="release"),
            alt.Tooltip("DayNight:N"),
            alt.Tooltip("records:Q", format=","),
        ],
    )
    bars = base.mark_bar()
    labels = base.mark_text(
        dy=-8,
        baseline="bottom",
        align="center",
        fontSize=13,
        fontWeight="bold",
    ).encode(
        text=alt.Text("records:Q", format=","),
        color=alt.value(INK),
    )
    return (
        (bars + labels)
        .properties(height=360, title="Recorded processed movement segments by day/night and release")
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
            rows.append(
                {
                    "DayNight": day,
                    "measure": label,
                    "lo": positive[positive >= q1 - 1.5 * iqr].min(),
                    "q1": q1,
                    "median": median,
                    "q3": q3,
                    "hi": positive[positive <= q3 + 1.5 * iqr].max(),
                    "positive_records": len(positive),
                }
            )
    return pd.DataFrame(rows)


def distribution_charts(frame: pd.DataFrame) -> list[tuple[str, alt.Chart]]:
    stats = box_stats(frame)
    days = present_daynight(frame)
    panels = []
    for column, label in MEASURES:
        part = stats[stats["measure"] == label]
        if part.empty:
            continue
        hover = alt.selection_point(on="pointerover", fields=["DayNight"], empty=True)
        base = alt.Chart(part).encode(
            x=alt.X("lo:Q"),
            opacity=alt.condition(hover, alt.value(1.0), alt.value(0.35)),
            tooltip=[
                alt.Tooltip("DayNight:N"),
                alt.Tooltip("median:Q", format=".4f"),
                alt.Tooltip("q1:Q", title="Q1", format=".4f"),
                alt.Tooltip("q3:Q", title="Q3", format=".4f"),
                alt.Tooltip("lo:Q", title="lower whisker", format=".4f"),
                alt.Tooltip("hi:Q", title="upper whisker", format=".4f"),
                alt.Tooltip("positive_records:Q", title="positive records", format=","),
            ],
        )
        whisker = base.mark_rule(color=INK2, strokeWidth=1.4).encode(x="lo:Q", x2="hi:Q")
        lo_cap = base.mark_tick(size=12, thickness=1.4, color=INK2).encode(x="lo:Q")
        hi_cap = base.mark_tick(size=12, thickness=1.4, color=INK2).encode(x="hi:Q")
        box = base.mark_bar(
            size=26,
            cornerRadius=3,
            stroke=INK,
            strokeWidth=0.8,
            opacity=0.9,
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
        median = base.mark_tick(size=26, thickness=2.5, color=INK).encode(x="median:Q")
        median_label = base.mark_text(
            dy=-20,
            fontSize=13,
            fontWeight="bold",
            color=INK,
        ).encode(
            x="median:Q",
            text=alt.Text("median:Q", format=".2f"),
        )
        panels.append(
            (
                label,
                (whisker + lo_cap + hi_cap + box + median + median_label)
                .encode(
                    x=alt.X(
                        scale=alt.Scale(type="log", nice=True),
                        axis=alt.Axis(
                            grid=True,
                            gridColor=GRID,
                            gridDash=[2, 2],
                            tickCount=4,
                        ),
                        title=label + " (log scale)",
                    ),
                    y=alt.Y(
                        "DayNight:N",
                        title=None,
                        sort=days,
                        axis=alt.Axis(labelFontSize=11, labelFontWeight="bold"),
                    ),
                )
                .properties(height=280, title=label)
                .add_params(hover),
            )
        )

    return panels


@st.cache_data(show_spinner=False)
def _period_chart_data(
    frame: pd.DataFrame, day: str, column: str, years: tuple[str, ...], cumulative: bool
) -> pd.DataFrame:
    rows = []
    if cumulative:
        for year in years:
            values = frame.loc[
                (frame["year"] == year) & (frame["DayNight"] == day), column
            ].to_numpy()
            x, y, n = ecdf_points(values)
            if len(x) == 0:
                continue
            rows.append(pd.DataFrame({"year": year, "value": x, "pct": y, "count": n}))
    else:
        all_pos = frame.loc[frame["DayNight"] == day, column].to_numpy()
        all_pos = all_pos[np.isfinite(all_pos) & (all_pos > 0)]
        if len(all_pos) == 0:
            return pd.DataFrame()
        log_min, log_max = np.log10(all_pos.min()), np.log10(all_pos.max())
        bin_edges = np.logspace(log_min, log_max, 32)
        bin_centers = np.sqrt(bin_edges[:-1] * bin_edges[1:])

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
                pd.DataFrame({"year": year, "value": bin_centers, "pct": pct, "count": counts})
            )
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def period_distribution_charts(
    frame: pd.DataFrame, measure_label: str, cumulative: bool = False
) -> list[tuple[str, alt.Chart]]:
    days = present_daynight(frame)
    years = tuple(year for year in YEAR_ORDER if year in set(frame["year"]))
    column = next(col for col, lbl in MEASURES if lbl == measure_label)
    charts: list[tuple[str, alt.Chart]] = []

    for day in days:
        data = _period_chart_data(frame, day, column, years, cumulative)
        if data.empty:
            continue

        legend_sel = alt.selection_point(fields=["year"], bind="legend")
        nearest = alt.selection_point(
            nearest=True,
            on="pointerover",
            empty=False,
        )

        y_title = "% of segments ≤ value" if cumulative else "% of segments"
        y_scale = alt.Scale(domain=[0, 100]) if cumulative else alt.Undefined

        base = alt.Chart(data).encode(
            x=alt.X(
                "value:Q",
                scale=alt.Scale(type="log", nice=True),
                title=f"{measure_label} (log scale)",
                axis=alt.Axis(grid=True, gridColor=GRID, gridDash=[2, 2], tickCount=4),
            ),
            y=alt.Y(
                "pct:Q",
                scale=y_scale,
                title=y_title,
                axis=alt.Axis(grid=True, gridColor=GRID, gridDash=[2, 2]),
            ),
            color=alt.Color(
                "year:N",
                scale=alt.Scale(domain=years, range=[YEAR_COLOR[y] for y in years]),
                title="Release",
            ),
        )

        lines = base.mark_line(strokeWidth=2.5, interpolate="monotone").encode(
            opacity=alt.condition(legend_sel, alt.value(1.0), alt.value(0.2)),
        )
        points = (
            base.mark_circle(size=80)
            .encode(
                opacity=alt.condition(nearest, alt.value(1.0), alt.value(0.0)),
                tooltip=[
                    alt.Tooltip("year:N", title="Release"),
                    alt.Tooltip("value:Q", title=measure_label, format=".3f"),
                    alt.Tooltip("pct:Q", title=y_title, format=".1f"),
                    alt.Tooltip(
                        "count:Q",
                        title="Positive records" if cumulative else "Segments in bin",
                        format=",",
                    ),
                ],
            )
            .add_params(nearest)
        )

        layers = lines + points if cumulative else (
            base.mark_area(opacity=0.2, interpolate="monotone").encode(
                opacity=alt.condition(legend_sel, alt.value(0.2), alt.value(0.03)),
            )
            + lines
            + points
        )

        chart = (
            layers
            .properties(height=320, title=f"{day} — {measure_label}")
            .add_params(legend_sel)
        )
        charts.append((day, chart))

    return charts


def summary_table(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for day in present_daynight(frame):
        part = frame[frame["DayNight"] == day]
        row = {"Day/night": day, "Segments": len(part)}
        for column, _ in MEASURES:
            values = part[column].dropna()
            row[f"{column} median"] = values.median()
            row[f"{column} Q1"] = values.quantile(0.25)
            row[f"{column} Q3"] = values.quantile(0.75)
        rows.append(row)
    return pd.DataFrame(rows)


def period_table(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (year, day), part in frame.groupby(["year", "DayNight"]):
        row = {"Study period": year, "Day/night": day, "Segments": len(part)}
        for column, _ in MEASURES:
            row[f"{column} median"] = part[column].median()
        rows.append(row)
    return pd.DataFrame(rows).sort_values(["Study period", "Day/night"])


# --------------------------------------------------------------------------- #
# Filters — one toolbar above the content, dashboard style
# --------------------------------------------------------------------------- #
tracks = load_tracks()

# --------------------------------------------------------------------------- #
# Inline filter toolbar (accounts-style)
# --------------------------------------------------------------------------- #
with st.container(border=True):
    filter_cols = st.columns([2.2, 1.5, 1.5], vertical_alignment="bottom")
    with filter_cols[0]:
        search_id = st.text_input(
            "Search participant ID",
            placeholder="🔍 Search participant ID...",
            help="Filter segments by participant ID (substring match).",
        ).strip()
    with filter_cols[1]:
        year_filter = st.segmented_control(
            "Study period",
            ["All", *YEAR_ORDER],
            default="All",
            width="stretch",
            help="2018 and 2019 are separate releases; participant IDs are not linked across years.",
        )
    with filter_cols[2]:
        period = st.segmented_control(
            "Day / night",
            ["All", *DAYNIGHT_ORDER],
            default="All",
            width="stretch",
        )

year_filter = year_filter or "All"
period = period or "All"
years = YEAR_ORDER if year_filter == "All" else [year_filter]

frame = tracks[tracks["year"].isin(years)]
if period != "All":
    frame = frame[frame["DayNight"] == period]
if search_id:
    frame = frame[frame["ID"].astype(str).str.contains(search_id, case=False, na=False)]

if frame.empty:
    st.warning("No records match the current filters.")
    st.stop()

# --------------------------------------------------------------------------- #
# Plots
# --------------------------------------------------------------------------- #
tab_overview, tab_daynight, tab_period, tab_per_person = st.tabs(
    ["Overview", "Day vs night", "Study period", "Per-person averages"]
)

with tab_overview:
    with st.container(border=True):
        st.altair_chart(counts_chart(frame), width="stretch")

with tab_daynight:
    box_measure = st.segmented_control(
        "Measure",
        ["All", *MEASURE_LABELS],
        default=MEASURE_LABELS[0],
        key="box_measure",
    )
    box_measure = box_measure or MEASURE_LABELS[0]
    for label, chart in distribution_charts(frame):
        if box_measure == "All" or label == box_measure:
            with st.container(border=True):
                st.altair_chart(chart, width="stretch")

with tab_period:
    selected_measure = st.segmented_control(
        "Measure",
        MEASURE_LABELS,
        default=MEASURE_LABELS[0],
        key="period_measure",
    )
    selected_measure = selected_measure or MEASURE_LABELS[0]
    non_cum_charts = dict(period_distribution_charts(frame, selected_measure, cumulative=False))
    cum_charts = dict(period_distribution_charts(frame, selected_measure, cumulative=True))
    for day in present_daynight(frame):
        if day in non_cum_charts and day in cum_charts:
            col_left, col_right = st.columns(2)
            with col_left:
                with st.container(border=True):
                    st.altair_chart(non_cum_charts[day], width="stretch")
            with col_right:
                with st.container(border=True):
                    st.altair_chart(cum_charts[day], width="stretch")

with tab_per_person:
    agg_fn = "mean"

    person_summary = (
        frame.groupby(["ID", "DayNight"], observed=True, as_index=False)
        .agg(
            Duration_h=("Duration_h", agg_fn),
            Length_km=("Length_km", agg_fn),
            Speed_km_h=("Speed_km_h", agg_fn),
            segments=("ID", "size"),
        )
    )
    days = present_daynight(person_summary)
    st.caption(
        f"Each point is one participant ID's {agg_fn} per-segment value "
        f"({person_summary['ID'].nunique():,} unique IDs). "
        "Note: records are processed movement segments, not trip IDs."
    )

    cols = st.columns(len(MEASURES))
    for col_ui, (col_name, label) in zip(cols, MEASURES):
        upper = float(person_summary[col_name].quantile(0.95))
        upper = upper * 1.1 if upper > 0 else 1.0
        plot_df = person_summary[person_summary[col_name] <= upper]
        chart = (
            alt.Chart(plot_df)
            .transform_density(
                col_name,
                as_=[col_name, "density"],
                groupby=["DayNight"],
            )
            .mark_area(orient="horizontal", opacity=0.75, clip=True)
            .encode(
                x=alt.X(
                    "density:Q",
                    stack="center",
                    impute=None,
                    title=None,
                    axis=alt.Axis(labels=False, values=[0], grid=False, ticks=False),
                ),
                y=alt.Y(
                    f"{col_name}:Q",
                    title=f"per-person {agg_fn} {label}",
                    scale=alt.Scale(domain=[0, upper], nice=True),
                    axis=alt.Axis(grid=True, format=".3f"),
                ),
                color=alt.Color(
                    "DayNight:N",
                    scale=alt.Scale(domain=days, range=[DAYNIGHT_COLOR[d] for d in days]),
                    legend=None,
                ),
                column=alt.Column(
                    "DayNight:N",
                    sort=days,
                    header=alt.Header(title=None, labelOrient="bottom", labelColor=INK),
                ),
            )
            .properties(width=110, height=320, title=f"Per-person {agg_fn} {label}")
            .configure_view(stroke=None)
            .configure_axis(gridColor=GRID, labelColor=INK, titleColor=INK, domainColor=GRID)
            .configure_title(color=INK)
        )
        with col_ui:
            with st.container(border=True):
                st.altair_chart(chart, width="stretch")
