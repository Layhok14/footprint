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
        .properties(height=340, title="Segments by day/night and release")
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
                    "median_txt": f"med {median:,.3f}" if median < 1 else f"med {median:,.2f}",
                    "q1_txt": f"{q1:,.3f}" if q1 < 1 else f"{q1:,.2f}",
                    "q3_txt": f"{q3:,.3f}" if q3 < 1 else f"{q3:,.2f}",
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
        zoom = alt.selection_interval(bind="scales", encodings=["x"])
        tooltip = [
            alt.Tooltip("DayNight:N", title="Period"),
            alt.Tooltip("median:Q", title="Median", format=",.4f"),
            alt.Tooltip("mean:Q", title="Mean", format=",.4f"),
            alt.Tooltip("q1:Q", title="Q1 (25%)", format=",.4f"),
            alt.Tooltip("q3:Q", title="Q3 (75%)", format=",.4f"),
            alt.Tooltip("iqr:Q", title="IQR", format=",.4f"),
            alt.Tooltip("lo:Q", title="Lower whisker", format=",.4f"),
            alt.Tooltip("hi:Q", title="Upper whisker", format=",.4f"),
            alt.Tooltip("positive_records:Q", title="Positive records", format=","),
        ]
        base = alt.Chart(part).encode(
            x=alt.X("lo:Q"),
            opacity=alt.condition(hover, alt.value(1.0), alt.value(0.35)),
            tooltip=tooltip,
        )
        # Wide invisible hit area so hovering anywhere along a row triggers highlight + tooltip
        hit = base.mark_bar(size=64, opacity=0.0).encode(
            x="lo:Q",
            x2="hi:Q",
            opacity=alt.value(0.0),
        )
        whisker = base.mark_rule(color=INK2, strokeWidth=1.8).encode(x="lo:Q", x2="hi:Q")
        lo_cap = base.mark_tick(size=18, thickness=1.8, color=INK2).encode(x="lo:Q")
        hi_cap = base.mark_tick(size=18, thickness=1.8, color=INK2).encode(x="hi:Q")
        box = base.mark_bar(
            size=38,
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
        median = base.mark_tick(size=40, thickness=3.2, color=INK).encode(x="median:Q")
        mean_dot = base.mark_point(
            shape="diamond",
            size=70,
            filled=True,
            color="#ffffff",
            stroke=INK,
            strokeWidth=1.4,
        ).encode(x="mean:Q")
        median_label = base.mark_text(
            dy=-28,
            fontSize=13,
            fontWeight="bold",
            color=INK,
        ).encode(
            x="median:Q",
            text="median_txt:N",
        )
        q1_label = base.mark_text(
            dy=29,
            fontSize=10,
            color=INK2,
        ).encode(
            x="q1:Q",
            text="q1_txt:N",
        )
        q3_label = base.mark_text(
            dy=29,
            fontSize=10,
            color=INK2,
        ).encode(
            x="q3:Q",
            text="q3_txt:N",
        )
        panels.append(
            (
                label,
                (whisker + lo_cap + hi_cap + box + median + mean_dot + median_label + q1_label + q3_label + hit)
                .encode(
                    x=alt.X(
                        scale=alt.Scale(type="log", nice=True),
                        axis=alt.Axis(
                            grid=True,
                            gridColor=GRID,
                            gridDash=[2, 2],
                            tickCount=5,
                        ),
                        title=f"{label} (log scale — scroll to zoom, drag to pan)",
                    ),
                    y=alt.Y(
                        "DayNight:N",
                        title=None,
                        sort=days,
                        axis=alt.Axis(labelFontSize=12, labelFontWeight="bold"),
                    ),
                )
                .properties(height=340, title=f"{label} distribution (◆ = mean)")
                .add_params(hover, zoom),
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
            .properties(height=260, title=f"{day} — {measure_label}")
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
    filter_cols = st.columns([1.2, 1.2, 1.8], vertical_alignment="bottom")
    with filter_cols[0]:
        year_filter = st.segmented_control(
            "Study period",
            ["All", *YEAR_ORDER],
            default="All",
            width="stretch",
            help="2018 and 2019 are separate releases; participant IDs are not linked across years.",
        )
    with filter_cols[1]:
        period = st.segmented_control(
            "Day / night",
            ["All", *DAYNIGHT_ORDER],
            default="All",
            width="stretch",
        )
    with filter_cols[2]:
        selected_measure = st.segmented_control(
            "Measure",
            MEASURE_LABELS,
            default=MEASURE_LABELS[0],
            width="stretch",
            key="bento_measure",
        )

year_filter = year_filter or "All"
period = period or "All"
selected_measure = selected_measure or MEASURE_LABELS[0]
years = YEAR_ORDER if year_filter == "All" else [year_filter]

frame = tracks[tracks["year"].isin(years)]
if period != "All":
    frame = frame[frame["DayNight"] == period]

if frame.empty:
    st.warning("No records match the current filters.")
    st.stop()

def _kde_violin_df(person_summary: pd.DataFrame, days: list[str], upper: float) -> pd.DataFrame:
    """Compute normalized pure-numpy Gaussian KDE curves + true medians for each day/night group."""
    grid = np.linspace(0.0, upper, 120)
    rows = []
    for day in days:
        vals = person_summary.loc[person_summary["DayNight"] == day, "value"].dropna().to_numpy()
        if len(vals) == 0:
            continue
        med = float(np.median(vals))
        trimmed = vals[vals <= upper]
        if len(trimmed) < 2:
            continue
        std = float(np.std(trimmed))
        if std <= 0:
            std = upper * 0.05 if upper > 0 else 1.0
        bw = max(1.06 * std * (len(trimmed) ** -0.2), upper * 0.015)
        diffs = (grid[:, None] - trimmed[None, :]) / bw
        dens = np.exp(-0.5 * diffs * diffs).mean(axis=1)
        peak = float(dens.max())
        if peak > 0:
            dens = dens / peak
        rows.append(
            pd.DataFrame(
                {
                    "DayNight": day,
                    "value": grid,
                    "density": dens,
                    "median_val": med,
                    "y_upper": upper,
                }
            )
        )
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def _violin_facet_chart(
    density_df: pd.DataFrame,
    days: list[str],
    measure_label: str,
    title: str,
    facet_width: int,
) -> alt.Chart:
    """Faceted horizontal violin density plot with true median line and label."""
    y_upper = float(density_df["y_upper"].iloc[0])
    y_scale = alt.Scale(domain=[0, y_upper], nice=True)
    y_axis = alt.Axis(grid=True, gridColor=GRID, gridDash=[2, 2], format=".3f")
    color_scale = alt.Scale(domain=days, range=[DAYNIGHT_COLOR[d] for d in days])

    violin = (
        alt.Chart()
        .mark_area(orient="horizontal", opacity=0.78, clip=True)
        .encode(
            x=alt.X(
                "density:Q",
                stack="center",
                impute=None,
                title=None,
                axis=alt.Axis(labels=False, values=[0], grid=False, ticks=False),
            ),
            y=alt.Y(
                "value:Q",
                title=f"per-person mean {measure_label}",
                scale=y_scale,
                axis=y_axis,
            ),
            color=alt.Color("DayNight:N", scale=color_scale, legend=None),
        )
    )
    med_line = (
        alt.Chart()
        .mark_rule(color=INK, strokeWidth=2.4)
        .encode(
            y=alt.Y("mean(median_val):Q", scale=y_scale),
            tooltip=[
                alt.Tooltip("DayNight:N", title="Period"),
                alt.Tooltip("mean(median_val):Q", title="Median", format=".4f"),
            ],
        )
    )
    med_label = (
        alt.Chart()
        .mark_text(dy=-9, fontSize=11, fontWeight="bold", color=INK)
        .encode(
            x=alt.value(facet_width / 2),
            y=alt.Y("mean(median_val):Q", scale=y_scale),
            text=alt.Text("mean(median_val):Q", format=".2f"),
        )
    )
    return (
        alt.layer(violin, med_line, med_label)
        .properties(width=facet_width, height=260)
        .facet(
            data=density_df,
            column=alt.Column(
                "DayNight:N",
                sort=days,
                header=alt.Header(title=None, labelOrient="bottom", labelColor=INK),
            ),
            title=title,
        )
        .configure_view(stroke=None)
        .configure_axis(gridColor=GRID, labelColor=INK, titleColor=INK, domainColor=GRID)
        .configure_title(color=INK)
    )


def per_person_combined_chart(
    frame: pd.DataFrame, measure_label: str, facet_width: int = 150
) -> alt.Chart | None:
    column = next(col for col, lbl in MEASURES if lbl == measure_label)
    person_summary = (
        frame.groupby(["ID", "DayNight"], observed=True, as_index=False)
        .agg(value=(column, "mean"), segments=("ID", "size"))
        .dropna(subset=["value"])
    )
    if person_summary.empty:
        return None
    days = present_daynight(person_summary)
    upper = float(person_summary["value"].quantile(0.95))
    upper = upper * 1.1 if upper > 0 else 1.0
    density_df = _kde_violin_df(person_summary, days=days, upper=upper)
    if density_df.empty:
        return None
    return _violin_facet_chart(
        density_df,
        days=days,
        measure_label=measure_label,
        title=f"Per-person {measure_label}",
        facet_width=facet_width,
    )


def paired_day_night_scatter(frame: pd.DataFrame, measure_label: str) -> alt.Chart | None:
    """Paired Day vs. Night scatter plot (one dot per participant ID, colored by release)."""
    column = next(col for col, lbl in MEASURES if lbl == measure_label)
    grouped = (
        frame.groupby(["ID", "year", "DayNight"], observed=True, as_index=False)
        .agg(value=(column, "mean"))
        .dropna(subset=["value"])
    )
    if grouped.empty or not {"Day", "Night"}.issubset(set(grouped["DayNight"].unique())):
        return None
    paired = (
        grouped.pivot_table(index=["ID", "year"], columns="DayNight", values="value", aggfunc="mean")
        .dropna(subset=["Day", "Night"])
        .reset_index()
    )
    if paired.empty:
        return None

    pct_higher_night = (paired["Night"] > paired["Day"]).mean() * 100
    paired["ratio"] = paired["Night"] / paired["Day"].replace(0, np.nan)

    max_vals = np.maximum(paired["Day"].to_numpy(), paired["Night"].to_numpy())
    upper = float(np.quantile(max_vals, 0.95))
    upper = upper * 1.08 if upper > 0 else 1.0
    plot_df = paired[(paired["Day"] <= upper) & (paired["Night"] <= upper)].copy()
    if plot_df.empty:
        return None

    years = [y for y in YEAR_ORDER if y in set(plot_df["year"])]
    legend_sel = alt.selection_point(fields=["year"], bind="legend")
    hover = alt.selection_point(on="pointerover", fields=["ID", "year"], empty=True)
    zoom = alt.selection_interval(bind="scales")

    diag_df = pd.DataFrame({"x": [0.0, upper], "y": [0.0, upper]})
    diagonal = (
        alt.Chart(diag_df)
        .mark_line(strokeDash=[5, 4], color=INK2, strokeWidth=1.4)
        .encode(
            x=alt.X("x:Q", scale=alt.Scale(domain=[0, upper])),
            y=alt.Y("y:Q", scale=alt.Scale(domain=[0, upper])),
        )
    )

    dots = (
        alt.Chart(plot_df)
        .mark_circle(size=55)
        .encode(
            x=alt.X(
                "Day:Q",
                title=f"Day mean {measure_label}",
                scale=alt.Scale(domain=[0, upper], nice=True),
                axis=alt.Axis(grid=True, gridColor=GRID, gridDash=[2, 2], format=".3f"),
            ),
            y=alt.Y(
                "Night:Q",
                title=f"Night mean {measure_label}",
                scale=alt.Scale(domain=[0, upper], nice=True),
                axis=alt.Axis(grid=True, gridColor=GRID, gridDash=[2, 2], format=".3f"),
            ),
            color=alt.Color(
                "year:N",
                scale=alt.Scale(domain=years, range=[YEAR_COLOR[y] for y in years]),
                title="Release",
            ),
            opacity=alt.condition(legend_sel, alt.value(0.65), alt.value(0.08)),
            size=alt.condition(hover, alt.value(110), alt.value(55)),
            tooltip=[
                alt.Tooltip("ID:N", title="Participant"),
                alt.Tooltip("year:N", title="Release"),
                alt.Tooltip("Day:Q", title=f"Day mean ({measure_label})", format=".4f"),
                alt.Tooltip("Night:Q", title=f"Night mean ({measure_label})", format=".4f"),
                alt.Tooltip("ratio:Q", title="Night / Day ratio", format=".2f"),
            ],
        )
        .add_params(legend_sel, hover, zoom)
    )

    return (
        (diagonal + dots)
        .properties(
            height=260,
            title=f"Paired Day vs. Night — {pct_higher_night:.0f}% higher at night (n={len(paired):,})",
        )
    )


# --------------------------------------------------------------------------- #
# Bento grid — all plots on a single page
# --------------------------------------------------------------------------- #
box_charts = dict(distribution_charts(frame))
non_cum_charts = dict(period_distribution_charts(frame, selected_measure, cumulative=False))

row1_left, row1_right = st.columns([1.05, 1.35])
with row1_left:
    with st.container(border=True):
        st.altair_chart(counts_chart(frame), width="stretch")
with row1_right:
    with st.container(border=True):
        if selected_measure in box_charts:
            st.altair_chart(box_charts[selected_measure], width="stretch")
        else:
            st.info(f"No positive records for {selected_measure}.")

days = present_daynight(frame)

if any(day in non_cum_charts for day in days):
    dist_cols = st.columns(len(days))
    for col_ui, day in zip(dist_cols, days):
        if day in non_cum_charts:
            with col_ui:
                with st.container(border=True):
                    st.altair_chart(non_cum_charts[day], width="stretch")

row3_left, row3_right = st.columns([1.0, 1.25])
with row3_left:
    combined = per_person_combined_chart(frame, selected_measure, facet_width=130)
    with st.container(border=True):
        if combined is not None:
            st.altair_chart(combined, width="stretch")
        else:
            st.info(f"No per-person records for {selected_measure}.")
with row3_right:
    scatter = paired_day_night_scatter(frame, selected_measure)
    with st.container(border=True):
        if scatter is not None:
            st.altair_chart(scatter, width="stretch")
        else:
            st.info("Select 'All' under Day / night to compare paired Day vs. Night averages.")
