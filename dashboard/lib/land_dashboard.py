"""Charts for the Objective 2 land-use page, laid out as one fixed BI screen.

The page shows a filter row, a 100% stacked share bar, a grid-and-bubble
map and three box plots. Filters: study period, day / night and land use
category. Colours follow the Objective 1 page (blue #257de0, yellow #f2a600,
ink #191919 / #666666, grid #e6e6e6). Land-use hues stay fixed per category,
so a filter never repaints a category.
"""

from __future__ import annotations

from html import escape

import altair as alt
import folium
from branca.element import MacroElement
from jinja2 import Template
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from .land_use import ALL_LAND_USES, CELL_DEGREES, MIN_PARTICIPANTS, color_of, load_records, map_cells
from .movement_distributions import UNITS, _profiles

# Display names. "Unclassified (0)" is LU code 0 (no land-use class), not a count of zero.
DISPLAY = {
    "built-up areas": "Built-up areas",
    "fields": "Fields",
    "forest": "Forest",
    "plantations": "Plantations",
    "Unclassified (0)": "Unclassified",
    "Missing LU": "Missing",
}
CATEGORY = "Land use category"
# The three focus measures, as rows of the share bar.
MEASURE_TITLES = {"records": "Segments (count)", "hours": "Time (h)", "km": "Distance (km)"}
SHARE_TITLE = "Focus measure share by land use category"
MAP_TITLE = "Distribution of movement clusters by land use category"
# "Travel" makes clear these describe the person's movement, not the device.
BOX_AXES = {
    "Duration": "Travel duration (min)",
    "Distance": "Travel distance (m)",
    "Speed": "Travel speed (km/h)",
}
# Short enough to fit a third of the screen; the y axis names the land use category.
BOX_TITLES = {
    "Duration": "Travel duration per segment",
    "Distance": "Travel distance per segment",
    "Speed": "Travel speed per segment",
}
# Fixed hour bands keep bubble sizes comparable across filters.
HOUR_CUTS = (1, 10, 100, 1000)
RADII = (2.5, 3.5, 5, 7, 9)


def name(label: str) -> str:
    return DISPLAY.get(label, label)


def tokens() -> dict[str, str]:
    """Text and grid inks from the Objective 1 page, including its night mode."""
    if st.session_state.get("night_mode"):
        return {"ink": "#fafafa", "ink2": "#b0b8c4", "grid": "#30363d", "surface": "#161b22"}
    return {"ink": "#191919", "ink2": "#666666", "grid": "#e6e6e6", "surface": "#ffffff"}


def _style(chart: alt.TopLevelMixin) -> alt.TopLevelMixin:
    t = tokens()
    return (chart.configure(font="Source Sans Pro, sans-serif", background="transparent", padding=8)
            .configure_view(strokeWidth=0)
            .configure_axis(labelColor=t["ink2"], titleColor=t["ink"], gridColor=t["grid"],
                            domainColor=t["grid"], tickColor=t["grid"], labelFontSize=14,
                            titleFontSize=14, titleFontWeight=600, titlePadding=8)
            .configure_title(color=t["ink"], subtitleColor=t["ink2"], fontSize=17, fontWeight=700,
                             subtitleFontSize=13, anchor="middle", frame="bounds", offset=10))


def _color(labels: list[str]) -> alt.Color:
    return alt.Color("category:N", legend=None,
                     scale=alt.Scale(domain=[name(x) for x in labels], range=[color_of(x) for x in labels]))


def legend(labels: list[str]) -> None:
    """One shared colour key for every chart on the page."""
    t = tokens()
    items = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:7px;margin-right:22px">'
        f'<span style="width:14px;height:14px;border-radius:3px;background:{color_of(label)}"></span>'
        f'{escape(name(label))}</span>' for label in labels)
    st.markdown(f'<div style="font-size:15px;color:{t["ink"]};margin:2px 0">'
                f'<b style="margin-right:16px">{CATEGORY}</b>{items}</div>', unsafe_allow_html=True)


def share_bar(summary: pd.DataFrame, labels: list[str]) -> alt.Chart:
    """100% stacked horizontal bars: each category's share of segments, time and distance."""
    t = tokens()
    rows = []
    for measure, title in MEASURE_TITLES.items():
        part = summary[["land_use", measure, f"{measure}_pct"]].rename(
            columns={measure: "total", f"{measure}_pct": "share_pct"})
        rows.append(part.assign(measure=title))
    data = pd.concat(rows, ignore_index=True)
    data["category"] = data["land_use"].map(name)
    data["order"] = data["land_use"].map({label: i for i, label in enumerate(labels)})
    data["label"] = data["share_pct"].map(lambda v: f"{v:.0f}%" if v >= 6 else "")

    base = alt.Chart(data).encode(
        y=alt.Y("measure:N", sort=list(MEASURE_TITLES.values()), title="Focus measure",
                scale=alt.Scale(paddingInner=.3, paddingOuter=.15),
                axis=alt.Axis(labelPadding=8, ticks=False, domain=False)),
        x=alt.X("share_pct:Q", stack="normalize", title="Share of the measure's total (%)",
                axis=alt.Axis(format="%", values=[0, .25, .5, .75, 1], grid=True)),
        order=alt.Order("order:Q"),
    )
    bars = base.mark_bar(stroke=t["surface"], strokeWidth=2).encode(
        color=_color(labels),
        tooltip=[alt.Tooltip("category:N", title=CATEGORY), alt.Tooltip("measure:N", title="Focus measure"),
                 alt.Tooltip("share_pct:Q", title="Share (%)", format=".1f"),
                 alt.Tooltip("total:Q", title="Total", format=",.1f")],
    )
    text = base.mark_text(color="#ffffff", fontSize=15, fontWeight="bold", align="center").encode(
        x=alt.X("mid:Q", stack=None), text="label:N",
    ).transform_stack(stack="share_pct", groupby=["measure"], sort=[alt.SortField("order")],
                      as_=["start", "end"], offset="normalize"
                      ).transform_calculate(mid="(datum.start + datum.end) / 2")
    return _style((bars + text).properties(height="container", title=SHARE_TITLE))


@st.cache_data(show_spinner=False)
def box_stats(periods: tuple[str, ...], day_night: tuple[str, ...], measure: str) -> pd.DataFrame:
    stats, _, _ = _profiles(periods, day_night, measure, "p95")
    return stats.assign(land_use=lambda d: d["land_use"].astype(str)) if not stats.empty else stats


def box_plot(periods: tuple[str, ...], day_night: tuple[str, ...], measure: str,
             labels: list[str]) -> alt.Chart | None:
    """Box (P25–P75), whiskers (P5–P95) and median for one segment measure."""
    t = tokens()
    stats = box_stats(periods, day_night, measure)
    if stats.empty:
        return None
    stats = stats.loc[stats["land_use"].isin(labels)].assign(category=lambda d: d["land_use"].map(name))
    if stats.empty:
        return None
    shown = [label for label in labels if label in set(stats["land_use"])]
    unit = UNITS[measure]
    y = alt.Y("category:N", sort=[name(x) for x in shown], title=CATEGORY,
              scale=alt.Scale(paddingInner=.3, paddingOuter=.15),
              axis=alt.Axis(labelLimit=110, labelPadding=8, ticks=False, domain=False))
    x_scale = alt.Scale(domain=[0, float(stats["p95"].max()) * 1.05], nice=False)
    tips = [alt.Tooltip("category:N", title=CATEGORY),
            alt.Tooltip("records:Q", title="Segments", format=",d"),
            alt.Tooltip("p05:Q", title=f"5th percentile ({unit})", format=",.2f"),
            alt.Tooltip("q1:Q", title=f"25th percentile ({unit})", format=",.2f"),
            alt.Tooltip("median:Q", title=f"Median ({unit})", format=",.2f"),
            alt.Tooltip("q3:Q", title=f"75th percentile ({unit})", format=",.2f"),
            alt.Tooltip("p95:Q", title=f"95th percentile ({unit})", format=",.2f")]
    base = alt.Chart(stats).encode(y=y, tooltip=tips)
    whisker = base.mark_rule(color=t["ink2"], strokeWidth=1.6).encode(
        x=alt.X("p05:Q", title=BOX_AXES[measure], scale=x_scale,
                axis=alt.Axis(tickCount=5, grid=True)), x2="p95:Q")
    caps = [base.mark_tick(color=t["ink2"], size=14, thickness=1.6).encode(x=f"{p}:Q")
            for p in ("p05", "p95")]
    box = base.mark_bar(cornerRadius=3, opacity=.9).encode(x="q1:Q", x2="q3:Q", color=_color(shown))
    median = base.mark_tick(color=t["ink"], thickness=3).encode(x="median:Q")
    chart = alt.layer(whisker, *caps, box, median).properties(
        height="container", title=BOX_TITLES[measure])
    return _style(chart)


class _FitToFrame(MacroElement):
    """Re-fit the fixed extent once the map has its final size (st_folium exposes ``window.map``)."""

    _template = Template("""{% macro script(this, kwargs) %}
        (function () {
            var bounds = [[{{ this.south }}, {{ this.west }}], [{{ this.north }}, {{ this.east }}]];
            function fitFrame() {
                var map = window.map;
                if (!map) { return setTimeout(fitFrame, 50); }
                map.getContainer().style.height = window.innerHeight + "px";
                map.invalidateSize();
                map.fitBounds(bounds, {padding: [12, 12]});
            }
            window.addEventListener("resize", fitFrame);
            setTimeout(fitFrame, 50);
        })();
    {% endmacro %}""")

    def __init__(self, south: float, west: float, north: float, east: float) -> None:
        super().__init__()
        self._name = "FitToFrame"
        self.south, self.west, self.north, self.east = south, west, north, east


def _map_key_html() -> str:
    """Compact vertical key to the right of the map: grid cell, then bubble sizes."""
    t = tokens()
    bands = ["<1", "1–10", "10–100", "100–1k", "≥1k"]
    rows = "".join(
        f'<div style="display:flex;align-items:center;gap:6px;margin:1px 0">'
        f'<span style="width:22px;display:flex;justify-content:center">'
        f'<span style="display:inline-block;width:{2 * r}px;height:{2 * r}px;border-radius:50%;'
        f'background:{t["ink2"]};opacity:.65"></span></span><span style="white-space:nowrap">{b}</span></div>'
        for r, b in zip(RADII, bands))
    return (f'<div style="font-size:12px;color:{t["ink"]};line-height:1.15">'
            f'<div style="display:flex;align-items:center;gap:6px;margin-bottom:6px">'
            f'<span style="flex:none;width:14px;height:14px;border:1px solid {t["ink2"]};background:{t["ink2"]}33"></span>'
            f'<span style="white-space:nowrap"><b>Grid</b> ≈ 0.55 km</span></div>'
            f'<b style="white-space:nowrap">Hours per cell</b>{rows}</div>')


def render_map(periods: tuple[str, ...], day_night: tuple[str, ...], labels: list[str], height: int = 300) -> None:
    """Grid + bubble: each privacy-safe cell is shaded and carries a bubble sized by hours."""
    t = tokens()
    st.markdown(f'<div style="text-align:center;font-size:17px;font-weight:700;color:{t["ink"]};'
                f'margin:0 0 4px">{MAP_TITLE}</div>', unsafe_allow_html=True)
    records = load_records()
    cells, _ = map_cells(periods, day_night, ALL_LAND_USES, MIN_PARTICIPANTS)
    if not cells.empty:
        cells = cells.loc[cells["land_use"].isin(labels)]
    if cells.empty:
        st.info("No map cells have at least five contributing IDs for this selection.")
        return
    # One map extent for every filter so places stay put when filters change.
    full, _ = map_cells(tuple(records["period"].cat.categories), tuple(records["day_night"].cat.categories),
                        ALL_LAND_USES, MIN_PARTICIPANTS)
    south, north = float(full.latitude.min()), float(full.latitude.max())
    west, east = float(full.longitude.min()), float(full.longitude.max())
    view = folium.Map(location=((south + north) / 2, (west + east) / 2), tiles=None,
                      min_zoom=9, max_zoom=16, zoom_start=11, scroll_wheel_zoom=False,
                      prefer_canvas=True, control_scale=True)
    folium.TileLayer("OpenStreetMap", control=False).add_to(view)
    view.fit_bounds([[south, west], [north, east]], padding=(12, 12))
    view.add_child(_FitToFrame(south, west, north, east))
    half = CELL_DEGREES / 2
    grid = folium.FeatureGroup(name="Grid cells (land use category)")
    bubbles = folium.FeatureGroup(name="Bubbles (hours per cell)")
    for cell in cells.sort_values("hours", ascending=False).to_dict("records"):
        colour = color_of(cell["land_use"])
        tip = (f"<b>{escape(name(cell['land_use']))}</b> · {cell['share_pct']:.1f}% of hours in this cell<br>"
               f"{cell['hours']:,.1f} h · {cell['km']:,.1f} km · {cell['records']:,} segments · "
               f"{cell['participants']:,} IDs<br>{escape(cell['breakdown'])}")
        lat, lon = cell["latitude"], cell["longitude"]
        folium.Rectangle(bounds=[[lat - half, lon - half], [lat + half, lon + half]], color=colour, weight=.8,
                         opacity=.8, fill=True, fill_color=colour, fill_opacity=.35,
                         tooltip=folium.Tooltip(tip, sticky=True)).add_to(grid)
        band = sum(cell["hours"] >= cut for cut in HOUR_CUTS)
        folium.CircleMarker(location=[lat, lon], radius=RADII[band], color="#ffffff", weight=1, fill=True,
                            fill_color=colour, fill_opacity=.85, tooltip=folium.Tooltip(tip, sticky=True)).add_to(bubbles)
    # Both layers start on; the control in the top-right corner turns either off.
    grid.add_to(view)
    bubbles.add_to(view)
    folium.LayerControl(collapsed=True, position="topright").add_to(view)
    map_col, key_col = st.columns([5, 1], gap="small", vertical_alignment="center")
    with map_col:
        st_folium(view, key=f"lu_map_{periods}_{day_night}_{tuple(labels)}", height=height, width=None,
                  returned_objects=[])
    with key_col:
        st.markdown(_map_key_html(), unsafe_allow_html=True)
