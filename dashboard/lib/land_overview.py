"""Land-use totals, percentage comparisons and definitions."""

import altair as alt
import streamlit as st

from .data import TRACK_FILES
from .land_use import ALL_LAND_USES, MEASURES, color_of, shares_long


def render_methods():
    st.write("Source · Pepey et al. (2022), Kaev Seima. The three released files contain processed intervals. "
             "Their row count differs from the original study's GPS point count.")
    st.caption(" · ".join(TRACK_FILES))
    st.markdown("""
| Source fields | How to read the selection |
|---|---|
| ID, N | Count distinct year × ID pairs. N is a sequence number. Count rows to count segments. |
| Start, End, Duration_h | Times are fractions of a day. (End − Start) × 24 gives hours. We sum Duration_h. A 0.25 h interval contributes 15 minutes. |
| Length_km, Speed_km_h | Add lengths for distance. The overall rate divides total km by total hours. Each segment has its own speed. |
| LU | Group rows by the supplied land use. Keep code 0 as unclassified and blanks as missing. |
| DayNight | Filter on the supplied labels. The study period comes from the filename. |
| x__geo_, y__geo_ | Longitude and latitude place segments in map cells. Invalid coordinates only affect the map. |
""")
    st.caption("Nonfinite or negative lengths and durations are excluded from their respective sums. "
               "Records remain in the counts. No duplicate removal or study-area crop is applied. "
               "Unequal tracking time and GPS error can affect comparisons. See Objective 4 for coverage.")


def focus_map():
    chosen = st.session_state.share_chart["selection"].get("pick", [])
    st.session_state.map_focus = chosen[0]["land_use"] if chosen else ALL_LAND_USES
    if chosen:
        st.session_state.lu_tabs = "Map"


def render_overview(summary):
    table = summary.sort_values("records", ascending=False).copy()
    table["gap"] = table.hours_pct - table.km_pct
    table["rate"] = table.km / table.hours.where(table.hours > 0)
    order = table.land_use.tolist()
    st.subheader("Which environments lead on each measure?")
    leaders = []
    for column, name in [("records_pct", "segments"), ("hours_pct", "time"), ("km_pct", "distance")]:
        row = table.loc[table[column].idxmax()]
        leaders.append(f"**{row.land_use.capitalize()}** leads on {name} ({row[column]:.1f}%)")
    st.write(" · ".join(leaders))
    view = st.segmented_control("Compare land uses", ["Share of totals", "Time minus distance", "Time composition"],
                               default="Share of totals", required=True, key="lu_chart")
    if view == "Share of totals":
        long = shares_long(table)
        measures = list(MEASURES.values())
        base = alt.Chart(long).encode(
            y=alt.Y("land_use:N", sort=order, title=None, axis=alt.Axis(labelFontSize=15, labelPadding=10, labelLimit=165),
                    scale=alt.Scale(paddingInner=.20, paddingOuter=.08)),
            yOffset=alt.YOffset("measure:N", sort=measures),
            x=alt.X("share_pct:Q", title="Share of selected total (%)",
                    axis=alt.Axis(tickCount=6, labelFontSize=15, titleFontSize=16, titlePadding=14),
                    scale=alt.Scale(domain=[0, min(100, long.share_pct.max() + 8)])),
            tooltip=[alt.Tooltip("land_use:N", title="Land use"), alt.Tooltip("measure:N", title="Measure"),
                     alt.Tooltip("share_pct:Q", title="Share (%)", format=".2f")],
        )
        bars = base.properties(mark=alt.MarkDef(type="bar", size=30, cornerRadiusEnd=4)).encode(
            color=alt.Color("measure:N", title=None, legend=alt.Legend(orient="top", labelFontSize=15, symbolSize=160, offset=18),
                            scale=alt.Scale(domain=measures, range=["#176b72", "#5364ad", "#b5551c"])))
        labels = base.properties(mark=alt.MarkDef(type="text", align="left", dx=6, fontSize=15, fontWeight="bold")).encode(text=alt.Text("share_pct:Q", format=".1f"))
        pick = alt.selection_point(name="pick", fields=["land_use"], toggle=False)
        chart = (bars + labels).add_params(pick).properties(height=660)
        st.altair_chart(chart, key="share_chart", width="stretch",
                        on_select=focus_map, alt=". ".join(leaders).replace("**", ""))
        st.caption("Select a bar to open that land use on the map. Each measure has its own denominator. "
                   "Logging frequency affects record counts, and segment durations vary.")
    elif view == "Time minus distance":
        st.write("Compare percentages because hours and kilometres use different units. "
                 "Positive values mean the time share is larger. Negative values mean the distance share is larger.")
        source = table[["land_use", "gap"]].round(2)
        st.echarts_chart({
            "dataset": {"source": source}, "tooltip": {"trigger": "axis"},
            "grid": {"left": 115, "right": 55, "bottom": 50, "top": 10},
            "xAxis": {"type": "value", "name": "Percentage points", "nameLocation": "middle", "nameGap": 30},
            "yAxis": {"type": "category", "inverse": True},
            "series": [{"type": "bar", "name": "Gap (pp)", "encode": {"x": "gap", "y": "land_use"},
                        "color": "#176b72", "barMaxWidth": 22}],
        }, height=265, alt="Bars left of zero show a higher share of distance. Exact differences appear in the table.")
        chosen = st.selectbox("Show the calculation for", order, index=order.index(table.loc[table.gap.abs().idxmax(), "land_use"]))
        row = table.loc[table.land_use == chosen].iloc[0]
        st.write(f"**Time** · {row.hours:,.2f} / {table.hours.sum():,.2f} h = {row.hours_pct:.2f}%  \n"
                 f"**Distance** · {row.km:,.2f} / {table.km.sum():,.2f} km = {row.km_pct:.2f}%  \n"
                 f"**Time share − distance share** · {row.gap:+.2f} percentage points (calculated before rounding).")
        st.caption(f"{chosen.capitalize()} averages {row.rate:.2f} km per recorded hour, compared with "
                   f"{table.km.sum()/table.hours.sum():.2f} overall. This includes low movement intervals. "
                   "GPS records alone cannot identify activities.")
    else:
        st.echarts_chart({
            "dataset": {"source": table[["land_use", "hours"]].round(2)},
            "color": [color_of(label) for label in order],
            "tooltip": {"trigger": "item", "formatter": "{b} · {d}%"},
            "series": [{"type": "pie", "radius": ["38%", "68%"], "encode": {"itemName": "land_use", "value": "hours"},
                        "label": {"formatter": "{b}\n{d}%"}}],
        }, height=320, alt=f"{leaders[1].replace('**', '')}. The table includes small categories.")
    st.subheader("Selected totals by land use")
    export = table.rename(columns={
        "land_use": "Land use", "records": "Segments", "hours": "Hours", "km": "Distance (km)",
        "participants": "IDs", "hours_pct": "Time (%)", "records_pct": "Segments (%)",
        "km_pct": "Distance (%)", "gap": "Gap (pp)", "rate": "km per hour",
    })
    st.dataframe(export.round(2), hide_index=True, alt="Selected counts, hours, kilometres and percentage shares by land use.")
    st.caption("An ID can contribute to several categories. Gap (pp) = time share minus distance share in percentage points.")
    st.download_button("Download summary CSV", export.to_csv(index=False), "objective2_land_use_summary.csv",
                       "text/csv", icon=":material/download:")
