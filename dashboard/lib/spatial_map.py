"""Interactive land-use map for Objective 2, using fixed geographic and time scales."""

from html import escape

import folium
import streamlit as st
from streamlit_folium import st_folium

from .land_use import ALL_LAND_USES, CELL_DEGREES, MIN_PARTICIPANTS, color_of, load_records, map_cells

# Fixed cutoffs keep a given value visually comparable across filter selections.
METRICS = {
    "Hours": ("hours", (1, 10, 100, 1000), "h"),
    "Distance": ("km", (1, 10, 100, 1000), "km"),
    "Segments": ("records", (100, 500, 2000, 10000), "rows"),
    "Participants": ("participants", (10, 25, 50, 100), "IDs"),
}
RADII = (3, 5, 8, 11, 15)
OPACITIES = (.18, .33, .48, .65, .82)


def _legend(labels, fill_opacity, grid_only, cuts, unit):
    bands = [f"<{cuts[0]}"] + [f"{a:,}–<{b:,}" for a, b in zip(cuts, cuts[1:])] + [f"≥{cuts[-1]:,}"]
    for numeric, items in [(True, bands), (False, labels)]:
        x = 0
        shapes = []
        for i, item in enumerate(items):
            label = f"{item} {unit}" if numeric else item
            color = "#52677a" if numeric else color_of(item)
            if numeric and grid_only:
                shape = f'<rect x="{x + 5}" y="6" width="22" height="22" fill-opacity="{OPACITIES[i]}"'
            else:
                radius = RADII[i] if numeric else 6
                shape = f'<circle cx="{x + 16}" cy="17" r="{radius}" fill-opacity="{fill_opacity}"'
            shapes.append(
                f'{shape} fill="{color}" stroke="#28303c"/>'
                f'<text x="{x + 37}" y="22">{escape(label)}</text>'
            )
            x += 54 + 8 * len(label)
        st.image(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{x}" height="34" viewBox="0 0 {x} 34">'
            f'<rect width="100%" height="100%" fill="#fff" rx="6"/>'
            f'<g font-family="sans-serif" font-size="14" fill="#192b38">{"".join(shapes)}</g></svg>',
            width=x, alt=("Increasing values in " + unit if numeric else "Land uses") + " · " + ", ".join(items),
        )


def render_map(periods: tuple[str, ...], day_night: tuple[str, ...]) -> None:
    st.subheader("Where do observations cluster?")
    left, right = st.columns(2)
    mode = left.segmented_control("Map view", ["Bubbles", "Grid", "Bubbles + grid"],
                                  default="Bubbles + grid", required=True, key="map_mode")
    metric = right.segmented_control("Map metric", list(METRICS), default="Hours", required=True,
                                     key="map_metric", help="Participants counts unique year × ID pairs per cell.")
    field, cuts, unit = METRICS[str(metric)]
    grid_only = mode == "Grid"
    records = load_records()
    labels = list(records["land_use"].cat.categories)
    with st.container(horizontal=True, vertical_alignment="bottom"):
        focus = st.selectbox(
            "Land use on map", [ALL_LAND_USES, *labels], key="map_focus", width=280,
            help="Focus changes this map only. The percentage always uses all land uses in the cell.",
        )
        threshold = st.slider(
            "Minimum participants per cell", MIN_PARTICIPANTS, 20, MIN_PARTICIPANTS,
            key="map_threshold", width=320,
            help="Hide cells with fewer distinct participant-period IDs contributing to the selected land use.",
        )
    cells, stats = map_cells(periods, day_night, focus, threshold)
    total = stats["shown_hours"] + stats["hidden_hours"]
    hidden = f"{stats['hidden_hours'] / total:.1%} of map hours hidden" if total else "No recorded hours"
    st.caption(
        f"Visible cells {stats['cells']:,} · Hidden cells {stats['hidden_cells']:,} · "
        f"{hidden}. Page totals include hidden cells."
    )
    if cells.empty:
        st.info("No cells meet this threshold. Try all land uses or a lower participant minimum.")
        return

    full, _ = map_cells(
        tuple(records["period"].cat.categories), tuple(records["day_night"].cat.categories),
        ALL_LAND_USES, MIN_PARTICIPANTS,
    )
    st.caption(f"Visible grid footprint ≈ {cells.area_km2.sum():,.1f} km² across {len(cells):,} cells. "
               "This sums whole grid rectangles, including space between observations. "
               "It cannot measure actual land cover or the area people travelled.")
    south, north = float(full.latitude.min()), float(full.latitude.max())
    west, east = float(full.longitude.min()), float(full.longitude.max())
    center = ((south + north) / 2, (west + east) / 2)
    focused = focus != ALL_LAND_USES
    if focused:
        st.markdown(
            f"Each cell shows **{focus}** records only. Hover for the share of all hours "
            "in that cell during the selected period and time of day."
        )
    else:
        leader = cells["land_use"].value_counts().idxmax()
        count = int((cells["land_use"] == leader).sum())
        st.markdown(
            f"**{leader.capitalize()}** leads by recorded time in **{count:,} of {len(cells):,}** visible cells. "
            "Colour always shows the category with the most hours, even when the metric changes."
        )
    fill_opacity = 0.84 if focused else 0.55
    encoding = "Darker shading" if grid_only else "A larger bubble"
    st.write(f"{encoding} means more **{str(metric).lower()}** in a cell. "
             "Hover for exact values. Zoom in to separate neighbouring cells.")
    _legend([focus] if focused else labels, fill_opacity, grid_only, cuts, unit)
    st.caption(
        f"Fixed bands across filters. Each {CELL_DEGREES}° × {CELL_DEGREES}° cell covers about 0.30 km² "
        "(about 540 × 556 m). Bubble radius is a screen symbol. Only grid outlines show geographic boundaries. "
        "These locations cannot identify unique destinations or complete routes."
    )

    view = folium.Map(
        location=center, tiles="OpenStreetMap", min_zoom=9, max_zoom=16, zoom_start=11,
        min_lat=south - 0.02, max_lat=north + 0.02, min_lon=west - 0.02, max_lon=east + 0.02,
        max_bounds=True, max_bounds_viscosity=1.0, scroll_wheel_zoom=False,
        prefer_canvas=True, control_scale=True,
    )
    view.fit_bounds([[south, west], [north, east]], padding=(24, 24))
    ordered = cells.sort_values(field, ascending=False).to_dict("records")
    half = CELL_DEGREES / 2
    for cell in ordered:
        share = f"{cell['share_pct']:.1f}%" if cell['all_hours'] else "unknown share"
        hours_label = "Selected category" if focused else "All land uses"
        tooltip = (
            f"<b>{escape(cell['land_use'])}</b> · {share} of {cell['all_hours']:,.2f} h in this cell<br>"
            f"{hours_label} · {cell['hours']:,.2f} h · {cell['km']:,.2f} km<br>"
            f"{cell['area_km2']:.3f} km² grid cell · {cell['records']:,} segments · "
            f"{cell['participants']:,} participant-period IDs<br>{escape(cell['breakdown'])}"
        )
        lat, lon = cell["latitude"], cell["longitude"]
        band = sum(cell[field] >= cut for cut in cuts)
        color = color_of(cell["land_use"])
        if mode != "Bubbles":
            folium.Rectangle(
                bounds=[[lat - half, lon - half], [lat + half, lon + half]],
                color="#28303c", weight=1, opacity=.6 if grid_only else .32,
                fill=True, fill_color=color, fill_opacity=OPACITIES[band] if grid_only else .04,
                tooltip=folium.Tooltip(tooltip, sticky=True), pane="overlayPane",
            ).add_to(view)
        if not grid_only:
            folium.CircleMarker(
                location=[lat, lon], radius=RADII[band], color="#28303c",
                weight=1, fill=True, fill_color=color, fill_opacity=fill_opacity,
                tooltip=folium.Tooltip(tooltip, sticky=True), pane="markerPane",
            ).add_to(view)
    st_folium(
        view, key=f"land_use_map_{mode}_{metric}_{focus}_{periods}_{day_night}_{threshold}",
        height=610, width=None, returned_objects=[],
    )
    with st.expander("Map extent, grid and coordinate checks"):
        st.caption(
            f"The full dataset's visible cell centres span {west:.4f}–{east:.4f}° E and "
            f"{south:.4f}–{north:.4f}° N. The extent stays fixed across filters. "
            "WGS84 (EPSG:4326) is assumed for display because the source datum is undocumented. "
            "Cell area uses a spherical Earth approximation at each latitude. Land use comes from the CSVs, independent of the basemap."
        )
        st.caption(
            "Coordinates must be finite, with longitude within ±180° and latitude within ±90°. "
            f"The map excludes {stats['excluded_coordinates']:,} invalid records across all land uses "
            "for the selected period and time of day. No study-area boundary is applied."
        )
