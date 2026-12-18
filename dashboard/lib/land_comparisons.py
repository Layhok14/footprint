"""Land-use comparisons for the selected study periods and day/night labels."""

import altair as alt
import numpy as np
import streamlit as st

from .land_use import LAND_USE_ORDER, composition, participant_shares


def _show(chart, description: str) -> None:
    dark = st.session_state.get("night_mode", False)
    ink = "#fafafa" if dark else "#191919"
    grid = "#424952" if dark else "#e6e6e6"
    chart = (
        chart.properties(background="transparent")
        .configure_axis(labelColor=ink, titleColor=ink, gridColor=grid, labelFontSize=15,
                        titleFontSize=15, labelLimit=155, domain=False, ticks=False)
        .configure_view(stroke=None)
    )
    st.altair_chart(chart, width="stretch", theme=None, alt=description)


def render_people(periods: tuple[str, ...], day_night: tuple[str, ...]) -> None:
    st.subheader("How much do time shares vary across participants?")
    minimum = st.slider(
        "Minimum recorded hours per participant", 0, 96, 24, step=6, key="lu_min_hours",
        help="Applies only to this comparison, after the period and day/night filters. "
             "Each study period and ID counts separately. Zero-hour totals are always excluded.",
    )
    people = participant_shares(periods, day_night, minimum)
    if people.empty:
        st.info("No participants meet this threshold. Lower the minimum or broaden the selection.")
        return

    groups = people.groupby("land_use", observed=True)
    stats = groups["share_pct"].quantile(np.linspace(0, 1, 5)).unstack()
    stats.columns = ["low", "q1", "median", "q3", "high"]
    hours = groups["recorded_hours"].sum()
    stats["pooled"] = 100 * hours / hours.sum()
    largest = (stats["pooled"] - stats["median"]).abs().idxmax()
    row = stats.loc[largest]
    finding = (
        f"Among {people['participant'].nunique():,} participant IDs counted separately by period, "
        f"the largest gap occurs in {largest}. Combined time share is {row.pooled:.1f}% "
        f"and the median individual share is {row['median']:.1f}%."
    )
    st.write(finding)
    st.caption("Each person contributes one percentage per category, including zero. The box spans "
               "the middle 50%, the line spans the full range and the vertical tick marks the median. "
               "The diamond pools hours across the same participants, giving longer recordings more weight.")
    dark = st.session_state.get("night_mode", False)
    ink = "#fafafa" if dark else "#191919"
    base = alt.Chart(stats.reset_index()).encode(
        y=alt.Y("land_use:N", sort=LAND_USE_ORDER, title=None),
        x=alt.X("low:Q", axis=alt.Axis(tickCount=5), scale=alt.Scale(domain=[0, 100]), title="Share of recorded time (%)"),
        tooltip=[alt.Tooltip("land_use:N", title="Land use")] + [
            alt.Tooltip(f"{field}:Q", title=f"{label} (%)", format=".2f")
            for field, label in zip(stats.columns, ["Minimum", "25th percentile", "Median",
                                                   "75th percentile", "Maximum", "Combined hours"])
        ],
    )
    lines = base.properties(mark=alt.MarkDef(type="rule", strokeWidth=2, color=ink)).encode(x2="high:Q")
    boxes = base.properties(mark=alt.MarkDef(type="bar", size=42, color="#82b9ee")).encode(x="q1:Q", x2="q3:Q")
    ticks = base.properties(mark=alt.MarkDef(type="tick", color=ink, thickness=3, size=54, opacity=1)).encode(x="median:Q")
    pooled = base.properties(mark=alt.MarkDef(type="point", shape="diamond", size=260, color="#bf4219", stroke=ink,
                             filled=True, opacity=1)).encode(x="pooled:Q")
    _show((lines + boxes + ticks + pooled).properties(height=alt.Step(92)), finding)


def render_periods(periods: tuple[str, ...], day_night: tuple[str, ...]) -> None:
    st.subheader("Where was time recorded by day and by night?")
    mix = composition(periods, day_night)
    if mix.empty:
        st.info("No recorded time for this selection.")
        return
    shares = mix.pivot(index=["period", "land_use"], columns="day_night", values="share_pct")
    pairs = shares.reindex(columns=["Day", "Night"]).dropna()
    if not pairs.empty:
        gap = (pairs["Night"] - pairs["Day"]).abs()
        period, category = gap.idxmax()
        row = pairs.loc[(period, category)]
        finding = (
            f"The largest day/night gap is in {category} in {period} "
            f"({gap.max():.1f} percentage points). This category accounts for "
            f"{row.Day:.1f}% of daytime hours and {row.Night:.1f}% of nighttime hours."
        )
    else:
        leader = mix.loc[mix["share_pct"].idxmax()]
        finding = (f"The largest share is {leader.land_use} in {leader.group} "
                   f"({leader.share_pct:.1f}%). Select both Day and Night to compare within a period.")
    st.write(finding)
    st.caption("Each column divides category hours by all recorded hours in that group. "
               "Darker cells show larger shares. Participants and tracking coverage differ across periods.")
    mix = mix.assign(label=mix["share_pct"].map(lambda value: f"{value:.1f}%"))
    base = alt.Chart(mix).encode(
        x=alt.X("group:N", title=None, axis=alt.Axis(orient="top", labelAngle=0)),
        y=alt.Y("land_use:N", sort=LAND_USE_ORDER, title=None),
        tooltip=[alt.Tooltip("group:N", title="Group"), alt.Tooltip("land_use:N", title="Land use"),
                 alt.Tooltip("hours:Q", title="Recorded hours", format=",.1f"),
                 alt.Tooltip("share_pct:Q", title="Time share (%)", format=".2f")],
    )
    cells = base.properties(mark=alt.MarkDef(type="rect", stroke="white", strokeWidth=2)).encode(
        color=alt.Color("share_pct:Q", legend=None,
                        scale=alt.Scale(domain=[0, 100], range=["#edf5fc", "#003875"])))
    labels = base.properties(mark=alt.MarkDef(type="text", fontSize=14, fontWeight="bold")).encode(
        text="label:N", color=alt.condition(alt.datum.share_pct >= 57, alt.value("white"), alt.value("#101820")))
    _show((cells + labels).properties(height=alt.Step(50)), finding)

    _period_changes(periods, day_night)


def _period_changes(periods, day_night):
    from .transitions import selected_pairs

    st.subheader("Which changes are most common within each group?")
    pairs, _ = selected_pairs(periods, day_night)
    changes = pairs.loc[(pairs.previous != pairs.following) & (pairs.before == pairs.after)]
    if changes.empty:
        st.info("No consecutive label changes within the selected groups.")
        return
    counts = changes.groupby(["period", "before", "previous", "following"]).pairs.sum().reset_index()
    counts["total"] = counts.groupby(["period", "before"]).pairs.transform("sum")
    counts["share"] = 100 * counts.pairs / counts.total
    counts["group"] = counts.period + " · " + counts.before
    counts["direction"] = counts.previous + " → " + counts.following
    top = counts.groupby("direction").pairs.sum().nlargest(5).index.tolist()
    shown = counts.loc[counts.direction.isin(top)]
    st.caption("Five most frequent directions across the selection. Percentages use all changes in each group. "
               "Both segments must be Day or both Night. Crossovers appear in Transitions with All selected.")
    palette = {"2018 · Day": "#137870", "2018 · Night": "#534f94",
               "2019 · Day": "#ab5119", "2019 · Night": "#285f99"}
    groups = sorted(shown.group.unique())
    chart = alt.Chart(shown, mark=alt.MarkDef(type="bar", cornerRadiusEnd=3)).encode(
        x=alt.X("share:Q", title="Share of changes within group (%)", axis=alt.Axis(tickCount=5)),
        y=alt.Y("direction:N", sort=top, title=None, axis=alt.Axis(labelLimit=240)),
        yOffset="group:N",
        color=alt.Color("group:N", legend=alt.Legend(orient="top", title=None),
                        scale=alt.Scale(domain=groups, range=[palette[g] for g in groups])),
        tooltip=[alt.Tooltip("direction:N", title="Change"), alt.Tooltip("group:N", title="Group"),
                 alt.Tooltip("pairs:Q", title="Changes", format=","), alt.Tooltip("total:Q", title="Group total", format=","),
                 alt.Tooltip("share:Q", title="Share (%)", format=".2f")],
    ).properties(height=125 * counts.group.nunique() + 60)
    _show(chart, f"{top[0]} is the most frequent direction across the displayed groups.")
    with st.expander("Counts and percentages by group"):
        st.dataframe(shown[["group", "direction", "pairs", "total", "share"]].round(2).rename(columns={
            "group": "Group", "direction": "Change", "pairs": "Pairs", "total": "Group total", "share": "Share (%)",
        }), hide_index=True, alt="Counts, group totals and percentages for each displayed direction.")
