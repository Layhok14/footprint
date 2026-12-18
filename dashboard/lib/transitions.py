"""Adjacent, time-contiguous GPS labels. Pair before applying any display filter."""

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from .data import DATA_DIR, TRACK_FILES
from .land_use import LAND_USE_ORDER, color_of


def _pairs(frame, period):
    labels = frame.LU.str.strip().fillna("").replace({"": "Missing LU", "0": "Unclassified (0)"})
    day = frame.DayNight.str.strip().fillna("Missing")
    same = frame.ID.notna() & frame.ID.eq(frame.ID.shift())
    valid = np.isfinite(frame.Start) & np.isfinite(frame.End) & frame.End.gt(frame.Start)
    linked = (same & frame.N.diff().eq(1) & valid & valid.shift(fill_value=False)
              & frame.Start.eq(frame.End.shift()))
    changed = linked & labels.ne(labels.shift())
    reversal = changed & changed.shift(fill_value=False) & labels.eq(labels.shift(2))
    pairs = pd.DataFrame({
        "participant": period + ":" + frame.ID, "previous": labels.shift(), "following": labels,
        "before": day.shift(), "after": day, "reversal": reversal,
    })
    grouped = pairs.loc[linked].groupby(
        ["participant", "previous", "following", "before", "after"], as_index=False
    ).agg(pairs=("reversal", "size"), reversals=("reversal", "sum"))
    return grouped.assign(period=period), int((same & ~linked).sum())


@st.cache_data(show_spinner="Checking adjacent GPS intervals…")
def _load():
    tables, breaks = [], {}
    for name, period in TRACK_FILES.items():
        frame = pd.read_csv(DATA_DIR / name, usecols=["ID", "N", "Start", "End", "DayNight", "LU"],
                            dtype={"ID": "string", "LU": "string"})
        table, skipped = _pairs(frame, period)
        tables.append(table)
        breaks[period] = breaks.get(period, 0) + skipped
    return pd.concat(tables, ignore_index=True), breaks


def selected_pairs(periods, day_night):
    data, breaks = _load()
    mask = data.period.isin(periods) & data.before.isin(day_night) & data.after.isin(day_night)
    return data.loc[mask], sum(breaks[p] for p in periods)


def _sankey(edges, metric, percent, finding):
    nodes = []
    for column, prefix, depth, side in [("previous", "From ", 0, "right"), ("following", "To ", 1, "left")]:
        for label in edges[column].unique():
            nodes.append({"name": prefix + label, "depth": depth, "itemStyle": {"color": color_of(label)},
                          "label": {"position": side, "formatter": label, "fontSize": 14,
                                    "backgroundColor": "#ffffffed", "padding": [4, 6], "color": "#18292c"}})
    links = []
    for row in edges.to_dict("records"):
        value = row["share"] if percent else row[metric]
        tip = (f"{row['previous']} → {row['following']}<br/>{row['pairs']:,} pairs · "
               f"{row['ids']:,} IDs<br/>{row['share']:.2f}% of displayed {metric.upper() if metric == 'ids' else 'pairs'}")
        links.append({"source": "From " + row["previous"], "target": "To " + row["following"],
                      "value": value, "tooltip": {"formatter": tip}})
    st.echarts_chart({
        "tooltip": {"trigger": "item"},
        "series": [{"type": "sankey", "data": nodes, "links": links, "draggable": False,
                    "top": 20, "bottom": 20, "left": 8, "right": 8, "nodeGap": 36, "nodeWidth": 17,
                    "lineStyle": {"color": "source", "opacity": .43, "curveness": .55},
                    "emphasis": {"focus": "adjacency", "lineStyle": {"opacity": .85}}}],
    }, height=470, alt=finding)


def _matrix(edges, metric, labels):
    matrix = edges.pivot(index="previous", columns="following", values=metric).fillna(0)
    cells = (100 * matrix.div(matrix.sum(axis=1), axis=0)).stack().rename("pct").reset_index()
    cells["label"] = cells.pct.map(lambda n: f"{n:.1f}%" if n else "—")
    base = alt.Chart(cells).encode(
        x=alt.X("following:N", sort=labels, title="Next land use", axis=alt.Axis(orient="top", labelAngle=0)),
        y=alt.Y("previous:N", sort=labels, title="Previous land use"),
    )
    tiles = base.properties(mark=alt.MarkDef(type="rect", stroke="white", strokeWidth=2)).encode(
        color=alt.Color("pct:Q", legend=None, scale=alt.Scale(domain=[0, 100], range=["#eef7f5", "#005156"])))
    text = base.properties(mark=alt.MarkDef(type="text", fontSize=15, fontWeight="bold")).encode(
        text="label:N", color=alt.condition(alt.datum.pct >= 60, alt.value("white"), alt.value("#142423")))
    st.altair_chart((tiles + text).properties(height=alt.Step(60)),
                    alt="Each row shows how the displayed outgoing flow splits among next categories.")


def render_transitions(periods, day_night):
    st.subheader("Which land use appears next?")
    st.write("Read from left to right. Each pair links two consecutive intervals for the same ID. "
             "A change in GPS classification can reflect movement or positional error near a boundary.")
    data, skipped = selected_pairs(periods, day_night)
    labels = sorted(set(data.previous) | set(data.following),
                    key=lambda name: LAND_USE_ORDER.index(name) if name in LAND_USE_ORDER else len(LAND_USE_ORDER))
    with st.container(border=True):
        a, b, c = st.columns(3)
        origin = a.selectbox("Previous land use", ["All", *labels], key="flow_from")
        target = b.selectbox("Next land use", ["All", *labels], key="flow_to")
        minimum = c.number_input("Minimum pairs per connection", min_value=1, value=1, key="flow_min")
        a, b, c = st.columns(3, vertical_alignment="bottom")
        metric = "pairs" if a.segmented_control("Flow width", ["Pairs", "IDs"], default="Pairs",
                 required=True, key="flow_metric") == "Pairs" else "ids"
        percent = b.segmented_control("Display", ["Count", "Share"], default="Count",
                                     required=True, key="flow_display") == "Share"
        unchanged = c.toggle("Include unchanged labels", key="flow_same")
    if not unchanged:
        data = data.loc[data.previous != data.following]
    if origin != "All":
        data = data.loc[data.previous == origin]
    if target != "All":
        data = data.loc[data.following == target]
    data = data.loc[data.groupby(["previous", "following"]).pairs.transform("sum") >= minimum]
    if data.empty:
        st.info("No adjacent pairs match. Try All, lower the minimum or include unchanged labels.")
        return
    edges = data.groupby(["previous", "following"], as_index=False).agg(
        pairs=("pairs", "sum"), ids=("participant", "nunique")).sort_values(metric, ascending=False)
    edges["share"] = 100 * edges[metric] / edges[metric].sum()
    first = edges.iloc[0]
    a, b, c = st.columns(3)
    a.metric("Adjacent pairs" if unchanged else "Label changes", f"{data.pairs.sum():,}", border=True)
    b.metric("Distinct year × ID pairs", f"{data.participant.nunique():,}", border=True)
    c.metric("Displayed connections", len(edges), border=True)
    unit = "pairs" if metric == "pairs" else "contributing IDs"
    value = f"{first['share']:.2f}%" if percent else f"{first[metric]:,} {unit}"
    finding = f"Largest displayed flow by {unit} · {first.previous} → {first.following} ({value})."
    st.write(finding)
    st.caption("Width shows each connection’s share of the displayed total. Hover for counts and percentages. "
               "IDs count once per connection, so one ID can contribute to several flows. "
               "The distinct ID card counts each ID once per year.")
    _sankey(edges, metric, percent, finding)
    st.subheader("How do outgoing connections split?")
    st.caption("Each row totals 100% of its displayed connections before rounding. A dash means no displayed pair. "
               "Selecting a single destination leaves 100% in each remaining row.")
    _matrix(edges, metric, labels)
    with st.expander("Counts, sequence checks and limitations"):
        st.dataframe(edges.rename(columns={"previous": "Previous", "following": "Next", "pairs": "Pairs",
                     "ids": "Year × ID count", "share": "Displayed share (%)"}).round(3),
                     hide_index=True, alt="Counts and shares for all displayed connections.")
        st.write(f"Within each file, adjacent rows must share an ID, advance N by one, have positive finite "
                 f"intervals and match End to the next Start exactly. These checks excluded {skipped:,} "
                 "same-ID pairs in the selected years before filtering. Files are never joined. Both intervals "
                 "must match the day/night filter. Unclassified (0) stays visible as an unknown category.")
        st.write(f"{data.reversals.sum():,} displayed pairs complete an immediate A → B → A reversal "
                 "in the original sequence. We retain these because GPS uncertainty and real returns can look "
                 "similar. Longer tracking can produce more pairs. Counts cannot establish trips or intent.")
