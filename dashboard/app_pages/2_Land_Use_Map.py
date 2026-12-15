"""Objective 2 — interactive land-use dashboard for processed GPS segments."""

from __future__ import annotations

import sys
from html import escape
from pathlib import Path
from textwrap import dedent

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import altair as alt
import folium
import streamlit as st
from streamlit_folium import st_folium

from lib.data import DATA_DIR, TRACK_FILES
from lib.land_use import (
    ALL_LAND_USES, CELL_DEGREES, GRID, MIN_PARTICIPANTS, TEXT_PRIMARY, TEXT_SECONDARY,
    color_of, composition, land_use_shares, load_records, map_cells, participant_shares,
)
from lib.ui import caveat

st.set_page_config(page_title="Land-use patterns — Footprints", page_icon=":material/map:", layout="wide")
st.caption("Objective 2 · Spatial distribution")
st.title("Movement by land use", icon=":material/map:")
st.markdown("**Question:** Where were processed movement segments recorded across land uses, "
            "and which land uses account for the most recorded time and distance?")

missing = [name for name in TRACK_FILES if not (DATA_DIR / name).exists()]
if missing:
    st.error("Objective 2 needs the three released GPStracks CSVs in `datasets/`.")
    st.code("\n".join(missing))
    st.stop()

records = load_records()
period_options = sorted(records["period"].astype(str).unique())
day_options = sorted(records["day_night"].astype(str).unique())
land_uses = [str(label) for label in records["land_use"].cat.categories]
focus_options = [ALL_LAND_USES, *land_uses]
domain = land_uses
palette = [color_of(label) for label in land_uses]

# Keep one geographic frame for every filter selection. The privacy-safe cells
# define the extent; individual GPS records never enter the map view calculation.
extent_cells, _ = map_cells(tuple(period_options), tuple(day_options), ALL_LAND_USES, MIN_PARTICIPANTS)
map_south, map_north = float(extent_cells["latitude"].min()), float(extent_cells["latitude"].max())
map_west, map_east = float(extent_cells["longitude"].min()), float(extent_cells["longitude"].max())
map_center_lat = (map_south + map_north) / 2
map_center_lon = (map_west + map_east) / 2
map_bounds = [[map_west - 0.02, map_south - 0.02], [map_east + 0.02, map_north + 0.02]]


def lu_color(legend=None) -> alt.Color:
    return alt.Color("land_use:N", scale=alt.Scale(domain=domain, range=palette), legend=legend)


def style(chart: alt.Chart) -> alt.Chart:
    return (chart.configure_axis(gridColor=GRID, domainColor=GRID, tickColor=GRID, labelColor=TEXT_SECONDARY,
                                 titleColor=TEXT_SECONDARY, labelFontSize=14, titleFontSize=13, titleFontWeight="normal")
                 .configure_header(labelColor=TEXT_PRIMARY, labelFontSize=14, labelFontWeight="bold", title=None)
                 .configure_view(stroke=None)
                 .configure_legend(labelColor=TEXT_PRIMARY, titleColor=TEXT_SECONDARY, orient="top"))


# Clicking a land-use bar focuses the map on that category (BI-style cross-filter).
if "map_focus" not in st.session_state:
    st.session_state["map_focus"] = ALL_LAND_USES


def focus_from_chart() -> None:
    picked = st.session_state["share_chart"]["selection"].get("pick", [])
    st.session_state["map_focus"] = picked[0]["land_use"] if picked else ALL_LAND_USES
    st.rerun(scope="app")


# --------------------------------------------------------------------------- #
# Filter row: applies to every chart, tile and table below
# --------------------------------------------------------------------------- #
filters = st.columns([1, 1, 1.2], gap="small", vertical_alignment="bottom")
periods = filters[0].pills("Study period", period_options, selection_mode="multi", default=period_options)
day_night = filters[1].pills("Day / night", day_options, selection_mode="multi", default=day_options)
focus = filters[2].selectbox(
    "Land use on map", focus_options, key="map_focus",
    help="All land uses: each cell takes the colour of the land use with the most recorded time in it.",
)
if not periods or not day_night:
    st.info("Select at least one study period and one day/night option.")
    st.stop()
periods, day_night = tuple(sorted(periods)), tuple(sorted(day_night))

summary = land_use_shares(periods, day_night)
total_hours, total_records, total_km = summary["hours"].sum(), summary["records"].sum(), summary["km"].sum()
n_participants = int(records.loc[records["period"].isin(periods) & records["day_night"].isin(day_night),
                                 "participant"].nunique())
time_leader = summary.loc[summary["hours_pct"].idxmax()]
distance_leader = summary.loc[summary["km_pct"].idxmax()]
st.info(f"**Main finding for this selection:** **{time_leader['land_use']}** has the largest share of "
        f"recorded time (**{time_leader['hours_pct']:.1f}%**). **{distance_leader['land_use']}** has the "
        f"largest share of recorded distance (**{distance_leader['km_pct']:.1f}%**).",
        icon=":material/insights:")

# --------------------------------------------------------------------------- #
# Map
# --------------------------------------------------------------------------- #
with st.container(border=True):
    map_header = st.columns([3, 1], gap="small", vertical_alignment="bottom")
    map_header[0].subheader("Where were segments recorded?", icon=":material/map:")
    with map_header[1].popover("Options", icon=":material/tune:",
                               help="Adjust the map's participant privacy threshold."):
        min_participants = st.slider(
            "Minimum participants per cell", MIN_PARTICIPANTS, 20, MIN_PARTICIPANTS,
            help=f"Privacy floor: a cell is never shown with fewer than {MIN_PARTICIPANTS} distinct participants.",
        )
    cells, stats = map_cells(periods, day_night, focus, min_participants)

    if cells.empty:
        st.info("No cells meet the participant threshold for this selection.")
    else:
        map_view = folium.Map(
            location=[map_center_lat, map_center_lon], tiles="OpenStreetMap",
            min_zoom=11, max_zoom=16, zoom_start=11,
            min_lat=map_bounds[0][1], max_lat=map_bounds[1][1],
            min_lon=map_bounds[0][0], max_lon=map_bounds[1][0],
            max_bounds=True, max_bounds_viscosity=1.0,
            scroll_wheel_zoom=False, prefer_canvas=True, control_scale=True,
        )
        map_view.fit_bounds([[map_south, map_west], [map_north, map_east]], padding=(24, 24))
        for cell in cells.itertuples(index=False):
            color = color_of(cell.land_use)
            cell_tip = folium.Tooltip(
                f"<b>{escape(cell.land_use)}</b> · {escape(cell.dominant_label)} of time in this cell<br>"
                f"{escape(cell.hours_label)} h recorded · {escape(cell.records_label)} segments<br>"
                f"{cell.participants} participants<br>{escape(cell.breakdown)}",
                sticky=True,
            )
            folium.CircleMarker(
                location=[cell.latitude, cell.longitude], radius=max(3, min(12, float(cell.radius_m) / 25)),
                color="#28303c", weight=1, fill=True, fill_color=color, fill_opacity=0.84,
                tooltip=cell_tip,
            ).add_to(map_view)
        # A new component for each filter selection reapplies the same full-data
        # camera and bounds; streamlit-folium otherwise retains the prior map view.
        map_key = f"land_use_map_{focus}_{periods}_{day_night}_{min_participants}"
        st_folium(map_view, key=map_key, height=650, width=None,
                  center=(map_center_lat, map_center_lon), zoom=11, returned_objects=[])
        st.caption("Use + and − to zoom within the recorded area. Scrolling over the map moves the page.")

    legend_labels = land_uses if focus == ALL_LAND_USES else [focus]
    st.markdown(" ".join(
        f'<span style="display:inline-flex;align-items:center;margin-right:1rem;color:#18292c;font-size:0.9rem">'
        f'<span style="display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;'
        f'background:{color_of(label)}"></span>{escape(label)}</span>'
        for label in legend_labels), unsafe_allow_html=True)
    if not cells.empty:
        leading_land_use = cells["land_use"].value_counts().idxmax()
        leading_cells = int((cells["land_use"] == leading_land_use).sum())
        st.markdown(f":material/insights: **Map pattern:** The most common dominant category is "
                    f"**{leading_land_use}**, appearing in {leading_cells:,} of {stats['cells']:,} visible cells.")
    st.caption(f"{stats['cells']:,} cells shown · {stats['hidden_cells']:,} hidden below the participant threshold. "
               "Colours show the land use with the most recorded time in each cell. "
               f"Circle area grows with the square root of recorded hours in a {CELL_DEGREES}° cell "
               "(about 0.55 km wide). Hover for details.")
    caveat()
    with st.expander("Map coverage and coordinate notes"):
        if not cells.empty:
            st.caption(f"Fixed data footprint: {map_west:.4f}–{map_east:.4f}° E, "
                       f"{map_south:.4f}–{map_north:.4f}° N. "
                       "This covers the privacy-safe cells in the full dataset, not a study boundary.")
        if stats["shown_hours"] + stats["hidden_hours"] > 0:
            hidden_share = stats["hidden_hours"] / (stats["shown_hours"] + stats["hidden_hours"])
            st.caption(f"Hidden cells hold {hidden_share:.1%} of mapped time. They still count in every chart and total.")
        st.caption(f"{stats['excluded_coordinates']:,} records have invalid coordinates and are left off the map only. "
                   "CRS: WGS84 / EPSG:4326 assumed for display; the source datum is not documented.")

@st.fragment(key="land_use_analysis")
def render_analysis() -> None:
    with st.container(height=900, border=True):
        selected_view = st.segmented_control(
            "Analysis view",
            ["Time and distance", "Participants", "Day and night", "Summary and methods"],
            default="Time and distance", key="analysis_view", width="stretch",
        )


        if selected_view == "Time and distance":
            st.subheader("How do time and distance describe land use differently?")
            gap_summary = summary.assign(gap_pp=summary["hours_pct"] - summary["km_pct"])
            widest_gap = gap_summary.loc[gap_summary["gap_pp"].abs().idxmax()]
            st.info(f"The largest difference is **{widest_gap['land_use']}**: "
                    f"**{widest_gap['hours_pct']:.1f}%** of recorded time versus "
                    f"**{widest_gap['km_pct']:.1f}%** of recorded distance "
                    f"(**{widest_gap['gap_pp']:+.1f} percentage points**).",
                    icon=":material/insights:")
            chart_column, gap_column = st.columns(2, gap="medium")
            ordered = summary.sort_values("hours_pct", ascending=False).copy()
            category_order = ordered["land_use"].tolist()
            ordered["time_label"] = ordered["hours_pct"].map(lambda value: f"{value:.1f}%")
            pick = alt.selection_point(fields=["land_use"], name="pick")
            time_base = alt.Chart(ordered).encode(
                y=alt.Y("land_use:N", sort=category_order, title=None,
                        axis=alt.Axis(labelLimit=165, ticks=False, domain=False)),
                x=alt.X("hours_pct:Q", title="Share of recorded time (%)",
                        scale=alt.Scale(domain=[0, 105], nice=False), axis=alt.Axis(values=[0, 25, 50, 75, 100])),
                tooltip=[alt.Tooltip("land_use:N", title="Land use"),
                         alt.Tooltip("hours_pct:Q", title="Time share (%)", format=".1f")],
            )
            bars = time_base.mark_bar(cornerRadiusEnd=4, size=24).encode(
                color=lu_color(), opacity=alt.condition(pick, alt.value(1), alt.value(0.3)),
            ).add_params(pick)
            labels = time_base.mark_text(align="left", dx=5, color=TEXT_PRIMARY, fontSize=14).encode(text="time_label:N")
            with chart_column:
                with st.container(border=True):
                    st.markdown("**Share of recorded time**")
                    st.altair_chart(style((bars + labels).properties(height=340)), key="share_chart",
                                    on_select=focus_from_chart, selection_mode="pick", width="stretch",
                                    alt="Recorded time is greatest in the leading land-use category")
                    st.caption("Click a bar to focus the map; click empty space to reset.")

            gaps = summary[["land_use", "hours_pct", "km_pct"]].copy()
            gaps["difference"] = gaps["hours_pct"] - gaps["km_pct"]
            gaps["difference_label"] = gaps["difference"].map(lambda value: f"{value:+.1f} pp")
            limit = max(10, int(gaps["difference"].abs().max() / 5 + 1) * 5)
            gap_base = alt.Chart(gaps).encode(
                y=alt.Y("land_use:N", sort=category_order, title=None,
                        axis=alt.Axis(labelLimit=165, ticks=False, domain=False)),
                x=alt.X("difference:Q", title="Time − distance share (pp)",
                        scale=alt.Scale(domain=[-limit - 8, limit + 8], nice=False)),
                tooltip=[alt.Tooltip("land_use:N", title="Land use"),
                         alt.Tooltip("hours_pct:Q", title="Time share (%)", format=".1f"),
                         alt.Tooltip("km_pct:Q", title="Distance share (%)", format=".1f"),
                         alt.Tooltip("difference:Q", title="Gap (pp)", format="+.1f")],
            )
            zero = alt.Chart(gaps.head(1)).mark_rule(color=TEXT_SECONDARY, strokeDash=[4, 4]).encode(x=alt.datum(0))
            dots = gap_base.mark_circle(size=155, color="#257de0")
            gap_labels = gap_base.mark_text(align="left", dx=9, fontSize=13, color=TEXT_PRIMARY).encode(
                text="difference_label:N")
            with gap_column:
                with st.container(border=True):
                    st.markdown("**Time versus distance**")
                    st.altair_chart(style((zero + dots + gap_labels).properties(height=340)), width="stretch",
                                    alt="Positive values mean a land use has a larger share of recorded time than distance")
                    st.caption("Right of zero: more time than distance. Left of zero: more distance than time. "
                               "This comparison is descriptive, not a speed estimate.")

        if selected_view == "Participants":
            st.subheader("Does the overall land-use share describe a typical participant?")
            st.markdown("Compare each person's share of recorded time with the share after everyone's hours "
                        "are combined. A large difference means people with longer records have more influence "
                        "on the overall result.")
            min_hours = st.slider("Minimum recorded hours per participant", 0, 96, 24, step=6,
                                  help="Participants with very little recorded time give unstable shares.")
            people = participant_shares(periods, day_night, float(min_hours))
            if people.empty:
                st.info("No participants meet the minimum recorded hours.")
            else:
                medians = people.groupby("land_use", observed=True)["share_pct"].median().rename("median_pct")
                eligible_hours = people.groupby("land_use", observed=True)["recorded_hours"].sum()
                pooled = (eligible_hours / eligible_hours.sum() * 100).rename("pooled_pct")
                comparison = summary[["land_use"]].join(medians, on="land_use").join(pooled, on="land_use")
                comparison["gap"] = comparison["pooled_pct"] - comparison["median_pct"]
                largest_gap = comparison.loc[comparison["gap"].abs().idxmax()]
                n_people = people["participant"].nunique()
                st.info(f"Among **{n_people:,}** participants with at least **{min_hours} h** recorded, "
                        f"**{largest_gap['land_use']}** shows the biggest difference: "
                        f"**{largest_gap['pooled_pct']:.1f}%** of all their recorded hours versus "
                        f"**{largest_gap['median_pct']:.1f}%** for the typical participant.",
                        icon=":material/insights:")
                comparison_long = comparison.melt(id_vars="land_use", value_vars=["median_pct", "pooled_pct"],
                                                  var_name="measure", value_name="share_pct")
                comparison_long["measure"] = comparison_long["measure"].map({
                    "median_pct": "Typical participant", "pooled_pct": "All hours combined"})
                common = {
                    "y": alt.Y("land_use:N", sort=domain, title=None,
                               axis=alt.Axis(labelLimit=165, ticks=False, domain=False)),
                    "x": alt.X("share_pct:Q", title="Share of recorded time (%)",
                               scale=alt.Scale(domain=[0, 100], nice=False)),
                }
                connectors = alt.Chart(comparison).mark_rule(color="#a6afba", strokeWidth=2).encode(
                    y=common["y"], x="median_pct:Q", x2="pooled_pct:Q")
                points = alt.Chart(comparison_long).mark_point(filled=True, size=170).encode(
                    **common,
                    color=alt.Color("measure:N", scale=alt.Scale(
                        domain=["Typical participant", "All hours combined"], range=["#257de0", TEXT_PRIMARY]),
                        legend=alt.Legend(title=None, orient="top")),
                    shape=alt.Shape("measure:N", scale=alt.Scale(
                        domain=["Typical participant", "All hours combined"], range=["circle", "diamond"]),
                        legend=None),
                    tooltip=[alt.Tooltip("land_use:N", title="Land use"),
                             alt.Tooltip("measure:N", title="Measure"),
                             alt.Tooltip("share_pct:Q", title="Share (%)", format=".1f")],
                )
                with st.container(border=True):
                    st.altair_chart(style((connectors + points).properties(height=400)), width="stretch",
                                    alt="Median participant and pooled recorded-time shares differ by land use")
                    st.caption("Blue circle: median of each participant's own time share. Dark diamond: share of "
                               "all recorded hours from those same participants. A longer line means a larger gap.")

        if selected_view == "Day and night":
            st.subheader("Land-use mix by period and time of day")
            mix = composition(periods, day_night)
            group_order = [f"{period} · {time}" for period in periods for time in day_night]
            mix = mix.sort_values(["group", "stack_order"]).copy()
            mix["end_pct"] = mix.groupby("group")["share_pct"].cumsum()
            mix["start_pct"] = mix["end_pct"] - mix["share_pct"]
            mix["mid_pct"] = (mix["start_pct"] + mix["end_pct"]) / 2
            mix["share_label"] = mix["share_pct"].map(lambda value: f"{value:.1f}%" if value >= 5 else "")
            base = alt.Chart(mix).encode(
                y=alt.Y("group:N", sort=group_order, title=None,
                        axis=alt.Axis(labelLimit=170, ticks=False, domain=False)),
                tooltip=[alt.Tooltip("group:N", title="Group"), alt.Tooltip("land_use:N", title="Land use"),
                         alt.Tooltip("share_pct:Q", title="Recorded-time share (%)", format=".1f")],
            )
            segments = base.mark_bar(size=42, stroke="#ffffff", strokeWidth=1).encode(
                x=alt.X("end_pct:Q", title="Share of recorded time (%)",
                        scale=alt.Scale(domain=[0, 100], nice=False),
                        axis=alt.Axis(values=[0, 20, 40, 60, 80, 100])),
                x2="start_pct:Q",
                color=lu_color(alt.Legend(title=None, orient="top", symbolType="square")),
            )
            segment_labels = base.mark_text(fontSize=13, fontWeight="bold").encode(
                x="mid_pct:Q", text="share_label:N",
                color=alt.condition(alt.datum.land_use == "fields",
                                    alt.value(TEXT_PRIMARY), alt.value("#ffffff")),
            )
            with st.container(border=True):
                st.altair_chart(style((segments + segment_labels).properties(height=390)), width="stretch",
                                alt="Land-use composition of recorded time in each selected period and day or night")
                st.caption("Each bar adds to 100%. Labels appear on segments of at least 5%; "
                           "hover any segment for its exact share.")
            gap_table = mix.pivot_table(index=["period", "land_use"], columns="day_night", values="share_pct",
                                        observed=True)
            if {"Day", "Night"}.issubset(gap_table.columns):
                day_night_gap = (gap_table["Night"] - gap_table["Day"]).abs()
                largest_period, largest_land_use = day_night_gap.idxmax()
                st.info(f"The largest day/night difference within a selected period is **{largest_land_use}** in "
                        f"**{largest_period}**: **{gap_table.loc[(largest_period, largest_land_use), 'Day']:.1f}%** "
                        f"by day and **{gap_table.loc[(largest_period, largest_land_use), 'Night']:.1f}%** by night.",
                        icon=":material/insights:")
            st.caption("2018 and 2019 are released file groups with different participants and coverage; "
                       "a difference here is not evidence of a seasonal or causal effect.")

        if selected_view == "Summary and methods":
            # --------------------------------------------------------------------------- #
            # Table view
            # --------------------------------------------------------------------------- #
            st.subheader("Selected data at a glance")
            tiles = st.columns(4)
            tiles[0].metric("Recorded time", f"{total_hours:,.0f} h", border=True,
                            help="Sum of Duration_h over the selected segment records.")
            tiles[1].metric("Recorded distance", f"{total_km:,.0f} km", border=True,
                            help="Sum of Length_km over the selected segment records.")
            tiles[2].metric("Segment records", f"{total_records:,}", border=True,
                            help="One row = one processed movement segment, not a person or a trip.")
            tiles[3].metric("Participants", f"{n_participants:,}", border=True,
                            help="Distinct study period × ID. 2018 and 2019 IDs are not assumed to be the same people.")
            st.subheader("Summary table")
            table = summary.rename(columns={
                "land_use": "Land use", "hours": "Recorded time (h)", "hours_pct": "Time share (%)",
                "records": "Segment records", "records_pct": "Record share (%)", "km": "Distance (km)",
                "km_pct": "Distance share (%)", "participants": "Participants with any time"})
            table = table.round({"Recorded time (h)": 1, "Distance (km)": 1, "Time share (%)": 1,
                                 "Record share (%)": 1, "Distance share (%)": 1})
            table = table[["Land use", "Recorded time (h)", "Time share (%)", "Segment records", "Record share (%)",
                           "Distance (km)", "Distance share (%)", "Participants with any time"]]
            st.dataframe(table, hide_index=True, width="stretch",
                         alt="Summary of selected records and recorded time by land use", column_config={
                "Recorded time (h)": st.column_config.NumberColumn(format="localized"),
                "Distance (km)": st.column_config.NumberColumn(format="localized"),
                "Segment records": st.column_config.NumberColumn(format="localized"),
                "Time share (%)": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=100),
                "Record share (%)": st.column_config.NumberColumn(format="%.1f"),
                "Distance share (%)": st.column_config.NumberColumn(format="%.1f"),
            })
            st.download_button("Download summary (CSV)", data=table.to_csv(index=False).encode("utf-8"),
                               file_name="objective2_land_use_summary.csv", mime="text/csv")

            with st.expander("Method, validation and limits"):
                st.markdown(dedent(f"""
            - **Unit of analysis:** one processed movement-segment record. Totals and shares use every selected record,
              including **Unclassified (0)**; blank labels would appear as **Missing LU**.
            - **Main measure:** recorded time (`Duration_h`), as in the source study's "proportion of time spent".
              Record counts depend on logging frequency; distance depends on movement.
            - **Coordinate checks:** longitude and latitude must be numeric, finite and within ±180° / ±90°.
              Invalid pairs are removed from the map only ({stats['excluded_coordinates']:,} in this selection).
            - **Map aggregation:** records are counted in fixed {CELL_DEGREES}° cells (angular, not equal-area).
              Cells with fewer than {MIN_PARTICIPANTS} distinct participants are never shown. No study-area crop,
              speed rule or duplicate removal is applied.
            - **CRS:** WGS84 / EPSG:4326 is a display assumption; the release does not document the datum.
              Basemap features are present-day context; land-use labels come from the released CSVs.
            - **Participants:** identified by study period × ID. Participant shares use only participants with at least
              the chosen minimum recorded hours.
            - **Interpretation:** circles show repeated recorded presence, not unique destinations, routes or numbers of people.
            """))


render_analysis()
