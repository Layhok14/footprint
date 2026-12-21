"""Segment distributions and anonymous participant totals for Objective 2."""

import json

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from .land_use import color_of, select

UNITS = {"Duration": "min", "Distance": "m", "Speed": "km/h"}


@st.cache_data(show_spinner=False, max_entries=54)
def _profiles(periods, day_night, measure, cutoff="p99"):
    """Compute exact percentiles and smooth a linear histogram for each violin."""
    rows = select(periods, day_night)
    if measure == "Duration":
        values = rows["Duration_h"] * 60
    elif measure == "Distance":
        values = rows["Length_km"] * 1000
    else:
        hours = rows["Duration_h"]
        values = rows["Length_km"] / hours.where(hours > 0)

    groups = values.groupby(rows["land_use"], observed=True)
    stats = groups.quantile([.05, .25, .5, .75, .95, .99]).unstack()
    stats.columns = ["p05", "q1", "median", "q3", "p95", "p99"]
    stats["mean"] = groups.mean()
    stats["records"] = groups.count()
    stats = stats.loc[stats["records"] > 0].reset_index()
    if stats.empty:
        return stats, pd.DataFrame(), len(rows)

    # Use one domain across land uses, including stationary intervals at zero.
    edges = np.linspace(0, float(stats[cutoff].max()) or 1, 121)
    profiles = []
    for label in stats["land_use"]:
        counts, _ = np.histogram(groups.get_group(label).dropna(), bins=edges)
        smooth = np.convolve(np.pad(counts, 2, mode="symmetric"), [1, 4, 6, 4, 1], mode="valid")
        width = smooth / max(smooth.max(), 1)
        profiles.append(pd.DataFrame({
            "land_use": label, "value": (edges[:-1] + edges[1:]) / 2,
            "upper": width, "lower": -width,
        }))
    return stats, pd.concat(profiles, ignore_index=True), len(rows)


@st.cache_data(show_spinner=False, max_entries=9)
def _totals(periods, day_night):
    rows = select(periods, day_night).dropna(subset=["Duration_h", "Length_km"])
    totals = rows.groupby(["period", "land_use", "participant"], observed=True).agg(
        hours=("Duration_h", "sum"), km=("Length_km", "sum")
    )
    return totals.reset_index().drop(columns="participant")


def _distribution_chart(stats, profiles, measure, kind, cutoff="p99"):
    labels = stats["land_use"].tolist()
    color = alt.Color("land_use:N", legend=None, scale=alt.Scale(
        domain=labels, range=[color_of(label) for label in labels]))
    title = f"Segment {measure.lower()} ({UNITS[measure]})"
    limit = float(stats[cutoff].max()) or 1
    x_scale = alt.Scale(domain=[0, limit], nice=False)
    tips = [alt.Tooltip("land_use:N", title="Land use"),
            alt.Tooltip("records:Q", title="Segments", format=",d")]
    tips.extend(alt.Tooltip(f"{key}:Q", title=name, format=".3f")
                for key, name in (("p05", "5th percentile"), ("q1", "25th percentile"),
                                  ("median", "Median"), ("q3", "75th percentile"),
                                  ("p95", "95th percentile")))
    if kind == "Box":
        base = alt.Chart(stats).encode(
            y=alt.Y("land_use:N", title=None, sort=labels), tooltip=tips)
        line = base.properties(mark=alt.MarkDef(type="rule", strokeWidth=2, color="#657483")).encode(x=alt.X("p05:Q", title=title, scale=x_scale), x2="p95:Q")
        ends = [base.properties(mark=alt.MarkDef(type="tick", size=26, thickness=2, color="#657483")).encode(x=f"{p}:Q") for p in ("p05", "p95")]
        box = base.properties(mark=alt.MarkDef(type="bar", size=44, cornerRadius=4, opacity=.8)).encode(x="q1:Q", x2="q3:Q", color=color)
        median = base.properties(mark=alt.MarkDef(type="tick", size=56, thickness=4, color="#172938")).encode(x="median:Q")
        return alt.layer(line, *ends, box, median).properties(height=500)

    # Draw all categories on one responsive axis. Facets otherwise use a fixed
    # default width even when the Streamlit container spans the whole page.
    positions = {label: i for i, label in enumerate(labels)}
    centers = profiles["land_use"].map(positions)
    data = profiles.assign(top=centers - .42 * profiles.upper, bottom=centers - .42 * profiles.lower)
    axis = alt.Axis(values=list(positions.values()), labelExpr=f"{json.dumps(labels)}[datum.value]",
                    ticks=False, grid=False, domain=False)
    scale = alt.Scale(domain=[len(labels) - .5, -.5], nice=False, zero=False)
    violin = alt.Chart(data, mark=alt.MarkDef(type="area", orient="vertical", opacity=.85)).encode(
        x=alt.X("value:Q", title=title, scale=x_scale), color=color,
        y=alt.Y("top:Q", title=None, scale=scale, axis=axis), y2="bottom:Q",
    )
    rows = np.arange(len(labels))
    marks = stats.assign(start=rows - .43, end=rows + .43)
    median = alt.Chart(marks, mark=alt.MarkDef(type="rule", strokeWidth=3, color="#172938")).encode(
        x="median:Q", y=alt.Y("start:Q", title=None, scale=scale, axis=axis), y2="end:Q", tooltip=tips,
    )
    return (violin + median).properties(height=500)


def render_distributions(periods: tuple[str, ...], day_night: tuple[str, ...]) -> None:
    compare, scatter = st.tabs(["Box & violin", "Time vs distance"], key="lu_detail", on_change="rerun")
    if compare.open:
        with compare:
            _compare(periods, day_night)
    if scatter.open:
        with scatter:
            _scatter(periods, day_night)


def _compare(periods, day_night):
    with st.container(border=True):
        st.subheader("How do individual segments vary by land use?")
        left, right = st.columns([3, 2], vertical_alignment="bottom")
        measure = left.segmented_control("Segment measure", list(UNITS), default="Duration",
                                         required=True, key="lu_measure")
        wide = right.toggle("Show longer tails (P99)", key="lu_wide",
                            help="Extend both axes from the largest category P95 to the largest P99.")
        cutoff = "p99" if wide else "p95"
        stats, profiles, total = _profiles(periods, day_night, measure, cutoff)
        if stats.empty:
            st.info("No valid segment measurements for this selection.")
            return
        high = stats.loc[stats["median"].idxmax()]
        low = stats.loc[stats["median"].idxmin()]
        unit = UNITS[measure]
        finding = (f"Median segment {measure.lower()} ranges from "
                   f"{low['median']:.2f} {unit} in {low['land_use']} to "
                   f"{high['median']:.2f} {unit} in {high['land_use']}.")
        st.markdown(finding)
        for panel, kind in zip(st.columns(2, gap="medium"), ("Box", "Violin")):
            with panel:
                st.markdown(f"**{kind} plot**")
                chart = _distribution_chart(stats, profiles, measure, kind, cutoff).configure_axis(
                    labelFontSize=14, titleFontSize=15, titlePadding=12, labelPadding=7, labelLimit=135,
                ).configure_axisX(tickCount=5)
                st.altair_chart(chart, width="stretch", alt=f"{kind} plot. {finding}")
                if kind == "Box":
                    st.caption("Boxes show the middle 50%. Whiskers span the 5th to 95th percentiles.")
                else:
                    st.caption("Wider sections show more segments near that value. Each row has its own peak.")
        st.caption(f"Dark lines mark medians. Both axes end at the highest category {cutoff[1:]}th percentile. "
                   "Values above the limit still count in the summaries. Violin widths use 120 bins and five-bin smoothing.")
        n = int(stats["records"].sum())
        st.caption(f"Percentiles use {n:,} valid segments, including zero values. "
                   f"{total - n:,} segments excluded. Each segment counts equally. "
                   "Speed divides each segment’s distance by its positive duration.")
        with st.expander(f"Segment {measure.lower()} percentiles ({unit}) and counts"):
            table = stats.rename(columns={"land_use": "Land use", "records": "Segments",
                                         "median": "Median", "q1": "P25", "q3": "P75",
                                         "p05": "P05", "p95": "P95", "p99": "P99"})
            st.dataframe(table[["Land use", "Segments", "P05", "P25", "Median", "P75", "P95", "P99"]].round(3),
                         hide_index=True,
                         alt=f"Segment {measure.lower()} percentiles in {unit} and counts by land use")


def _scatter(periods, day_night):
    with st.container(border=True):
        st.subheader("How much distance accumulates as recorded hours increase?")
        totals = _totals(periods, day_night)
        if totals.empty:
            st.info("No segments have both duration and distance.")
            return
        label = st.selectbox("Land use for the scatter plot", totals["land_use"].unique().tolist(),
                             key="lu_scatter_focus")
        points = totals.loc[totals["land_use"] == label, ["period", "hours", "km"]]
        insight = (f"Across {len(points):,} participant-periods in {label}, "
                   f"median totals are {points['hours'].median():,.2f} h and "
                   f"{points['km'].median():,.2f} km.")
        st.markdown(insight)
        chart = alt.Chart(points).properties(mark=alt.MarkDef(type="point", filled=True, opacity=.65, size=70)).encode(
            x=alt.X("hours:Q", axis=alt.Axis(tickCount=6, labelFontSize=15), title="Recorded duration per participant-period (h)"),
            y=alt.Y("km:Q", axis=alt.Axis(tickCount=6, labelFontSize=15), title="Recorded distance per participant-period (km)"),
            color=alt.Color("period:N", title="Study period"),
            shape=alt.Shape("period:N", title="Study period"),
            tooltip=[alt.Tooltip("period:N", title="Study period"),
                     alt.Tooltip("hours:Q", title="Hours", format=",.2f"),
                     alt.Tooltip("km:Q", title="Kilometers", format=",.2f")],
        ).properties(height=490)
        st.altair_chart(chart, alt=insight, width="stretch")
        st.caption("Each point sums segments with both measurements for one ID in one study period "
                   "with records in this land use. Longer tracking can increase both totals. "
                   "At similar hours, higher points indicate greater recorded distance.")
