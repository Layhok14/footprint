"""Single-screen charts for the Objective 2 land-use page.

The page shows one stacked share bar, one map and three box plots, with only the
Study period and Day / night filters. The colours follow the Objective 1 page
(blue #257de0, yellow #f2a600, ink #191919 / #666666, grid #e6e6e6). Land-use
hues stay fixed per category, so a filter never repaints a category.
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

from .land_use import ALL_LAND_USES, MIN_PARTICIPANTS, color_of, load_records, map_cells
from .movement_distributions import UNITS, _profiles

MEASURE_TITLES = {"records": "Segments (count)", "hours": "Time (hours)", "km": "Distance (km)"}
# Axis titles share one pattern: "<measure> per segment (<unit>)".
BOX_MEASURES = {
    "Duration": "Duration per segment (min)",
    "Distance": "Distance per segment (m)",
    "Speed": "Speed per segment (km/h)",
}
# Short centred titles that state the Objective 2 question each chart answers.
BOX_TITLES = {
    "Duration": "Duration by land use",
    "Distance": "Distance by land use",
    "Speed": "Speed by land use",
}
SHARE_TITLE = "Time and distance share by land use"
MAP_TITLE = "Where movement clusters by land use"
# Fixed hour bands keep bubble sizes comparable across filters.
HOUR_CUTS = (1, 10, 100, 1000)
RADII = (3, 5, 8, 11, 15)


class _FitToFrame(MacroElement):
    """Resize the Leaflet map to its frame and re-fit the fixed extent.

    The page CSS sizes the map frame from the window height, but st_folium
    gives the map a fixed pixel height, so the map would otherwise be cropped.
    st_folium only runs scripts of the map's children and exposes ``window.map``.
    """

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


def _size_key_html() -> str:
    """Vertical bubble-size key shown to the right of the map, outside the bubbles."""
    t = tokens()
    bands = ["<1", "1–10", "10–100", "100–1k", "≥1k"]
    rows = "".join(
        f'<div style="display:flex;align-items:center;gap:8px;margin:5px 0">'
        f'<span style="width:30px;display:flex;justify-content:center">'
        f'<span style="display:inline-block;width:{2 * r}px;height:{2 * r}px;border-radius:50%;'
        f'background:{t["ink2"]};opacity:.65"></span></span><span style="white-space:nowrap">{b}</span></div>' for r, b in zip(RADII, bands))
    return (f'<div style="font-size:13px;color:{t["ink"]};line-height:1.2">'
            f'<div style="font-weight:700;margin-bottom:4px">Hours<br>per cell</div>{rows}</div>')


def tokens() -> dict[str, str]:
    """Text and grid inks from the Objective 1 page, including its night mode."""
    if st.session_state.get("night_mode"):
        return {"ink": "#fafafa", "ink2": "#b0b8c4", "grid": "#30363d", "surface": "#161b22"}
    return {"ink": "#191919", "ink2": "#666666", "grid": "#e6e6e6", "surface": "#ffffff"}


def _style(chart: alt.TopLevelMixin) -> alt.TopLevelMixin:
    t = tokens()
    return (chart.configure(font="Source Sans Pro, sans-serif", background="transparent")
            .configure_view(strokeWidth=0)
            .configure_axis(labelColor=t["ink2"], titleColor=t["ink"], gridColor=t["grid"],
                            domainColor=t["grid"], tickColor=t["grid"], labelFontSize=13,
                            titleFontSize=14, titleFontWeight=600, titlePadding=8)
            .configure_title(color=t["ink"], fontSize=16, fontWeight=700, anchor="middle", offset=10))


def kpis(items: list[tuple[str, str, str]]) -> None:
    """Compact KPI strip: (label, value, hover help) per tile."""
    t = tokens()
    tiles = "".join(
        f'<div title="{escape(tip)}" style="flex:1;border:1px solid {t["grid"]};border-radius:10px;'
        f'padding:6px 14px"><div style="font-size:12px;color:{t["ink2"]}">{escape(label)}</div>'
        f'<div style="font-size:21px;font-weight:600;color:{t["ink"]};line-height:1.25">{escape(value)}</div></div>'
        for label, value, tip in items)
    st.markdown(f'<div style="display:flex;gap:12px">{tiles}</div>', unsafe_allow_html=True)


def legend(labels: list[str], note: str = "") -> None:
    """One shared land-use legend for every chart on the page."""
    t = tokens()
    items = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:6px;margin-right:18px">'
        f'<span style="width:12px;height:12px;border-radius:3px;background:{color_of(label)}"></span>'
        f'{escape(label[0].upper() + label[1:])}</span>'
        for label in labels
    )
    st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:center;font-size:14px;'
                f'color:{t["ink"]};margin:4px 0 2px"><span><b style="margin-right:12px">Land use</b>{items}</span>'
                f'<span style="font-size:12px;color:{t["ink2"]}">{escape(note)}</span></div>',
                unsafe_allow_html=True)


def share_bar(summary: pd.DataFrame, labels: list[str], height: int | str = "container") -> alt.Chart:
    """100% stacked horizontal bars: each land use's share of segments, time and distance."""
    t = tokens()
    rows = []
    for measure, title in MEASURE_TITLES.items():
        part = summary[["land_use", measure, f"{measure}_pct"]].rename(
            columns={measure: "total", f"{measure}_pct": "share_pct"})
        rows.append(part.assign(measure=title))
    data = pd.concat(rows, ignore_index=True)
    data["order"] = data["land_use"].map({label: i for i, label in enumerate(labels)})
    data["label"] = data["share_pct"].map(lambda v: f"{v:.0f}%" if v >= 7 else "")

    order = list(MEASURE_TITLES.values())
    base = alt.Chart(data).encode(
        y=alt.Y("measure:N", sort=order, title="Measure", scale=alt.Scale(paddingInner=.3, paddingOuter=.15),
                axis=alt.Axis(labelFontSize=14, labelPadding=8, ticks=False, domain=False)),
        x=alt.X("share_pct:Q", stack="normalize", title="Share of each total (%)",
                axis=alt.Axis(format="%", values=[0, .25, .5, .75, 1], grid=True)),
        order=alt.Order("order:Q"),
    )
    bars = base.mark_bar(stroke=t["surface"], strokeWidth=2).encode(
        color=alt.Color("land_use:N", legend=None,
                        scale=alt.Scale(domain=labels, range=[color_of(x) for x in labels])),
        tooltip=[alt.Tooltip("land_use:N", title="Land use"), alt.Tooltip("measure:N", title="Measure"),
                 alt.Tooltip("share_pct:Q", title="Share (%)", format=".1f"),
                 alt.Tooltip("total:Q", title="Total", format=",.1f")],
    )
    text = base.mark_text(color="#ffffff", fontSize=14, fontWeight="bold", align="center").encode(
        x=alt.X("mid:Q", stack=None), text="label:N",
    ).transform_stack(stack="share_pct", groupby=["measure"], sort=[alt.SortField("order")],
                      as_=["start", "end"], offset="normalize"
                      ).transform_calculate(mid="(datum.start + datum.end) / 2")
    chart = (bars + text).properties(height=height, title=SHARE_TITLE)
    return _style(chart)


def box_plot(periods: tuple[str, ...], day_night: tuple[str, ...], measure: str,
             labels: list[str], height: int | str = "container",
             show_labels: bool = True) -> tuple[alt.Chart | None, pd.DataFrame]:
    """Box (P25–P75), whiskers (P5–P95) and median for one segment measure."""
    t = tokens()
    stats, _, _ = _profiles(periods, day_night, measure, "p95")
    if stats.empty:
        return None, stats
    stats = stats.assign(land_use=lambda d: d["land_use"].astype(str))
    shown = [label for label in labels if label in set(stats["land_use"])]
    unit = UNITS[measure]
    # Only the first panel prints land-use names; the panels share row order and the page legend.
    y = alt.Y("land_use:N", sort=shown, title="Land use" if show_labels else None,
              scale=alt.Scale(paddingInner=.3, paddingOuter=.15),
              axis=alt.Axis(labels=show_labels, labelFontSize=13, labelLimit=130, labelPadding=8,
                            ticks=False, domain=False))
    x_scale = alt.Scale(domain=[0, float(stats["p95"].max()) * 1.35], nice=False)
    tips = [alt.Tooltip("land_use:N", title="Land use"),
            alt.Tooltip("records:Q", title="Segments", format=",d"),
            alt.Tooltip("p05:Q", title=f"P5 ({unit})", format=",.2f"),
            alt.Tooltip("q1:Q", title=f"P25 ({unit})", format=",.2f"),
            alt.Tooltip("median:Q", title=f"Median ({unit})", format=",.2f"),
            alt.Tooltip("q3:Q", title=f"P75 ({unit})", format=",.2f"),
            alt.Tooltip("p95:Q", title=f"P95 ({unit})", format=",.2f")]
    stats = stats.assign(median_label=stats["median"].map(lambda v: f"{v:,.2f} {unit}"))
    base = alt.Chart(stats).encode(y=y, tooltip=tips)
    whisker = base.mark_rule(color=t["ink2"], strokeWidth=1.6).encode(
        x=alt.X("p05:Q", title=BOX_MEASURES[measure], scale=x_scale,
                axis=alt.Axis(tickCount=5, grid=True)), x2="p95:Q")
    caps = [base.mark_tick(color=t["ink2"], size=12, thickness=1.6).encode(x=f"{p}:Q")
            for p in ("p05", "p95")]
    box = base.mark_bar(cornerRadius=3, opacity=.9).encode(
        x="q1:Q", x2="q3:Q",
        color=alt.Color("land_use:N", legend=None,
                        scale=alt.Scale(domain=shown, range=[color_of(x) for x in shown])))
    median = base.mark_tick(color=t["ink"], thickness=3).encode(x="median:Q")
    # Median value sits just right of the upper whisker so it never overlaps the box.
    # Every median label carries its unit, with two decimals on all three charts.
    label = base.mark_text(align="left", dx=6, fontSize=13, fontWeight=600, color=t["ink"]).encode(
        x="p95:Q", text="median_label:N")
    chart = alt.layer(whisker, *caps, box, median, label).properties(
        height=height, title=BOX_TITLES[measure])
    return _style(chart), stats


def render_map(periods: tuple[str, ...], day_night: tuple[str, ...], height: int = 420) -> dict:
    """Fixed view: one bubble per privacy-safe cell, colour = land use with most hours, size = hours."""
    records = load_records()
    cells, stats = map_cells(periods, day_night, ALL_LAND_USES, MIN_PARTICIPANTS)
    if cells.empty:
        st.info("No map cells have at least five contributing IDs for this selection.")
        return stats
    # Keep one map extent for every filter so places stay put when filters change.
    full, _ = map_cells(tuple(records["period"].cat.categories), tuple(records["day_night"].cat.categories),
                        ALL_LAND_USES, MIN_PARTICIPANTS)
    south, north = float(full.latitude.min()), float(full.latitude.max())
    west, east = float(full.longitude.min()), float(full.longitude.max())
    view = folium.Map(location=((south + north) / 2, (west + east) / 2), tiles="OpenStreetMap",
                      min_zoom=9, max_zoom=16, zoom_start=11, scroll_wheel_zoom=False,
                      prefer_canvas=True, control_scale=True)
    view.fit_bounds([[south, west], [north, east]], padding=(12, 12))
    view.add_child(_FitToFrame(south, west, north, east))
    for cell in cells.sort_values("hours", ascending=False).to_dict("records"):
        band = sum(cell["hours"] >= cut for cut in HOUR_CUTS)
        tooltip = (f"<b>{escape(cell['land_use'])}</b> · {cell['share_pct']:.1f}% of hours in this cell<br>"
                   f"{cell['hours']:,.1f} h · {cell['km']:,.1f} km · {cell['records']:,} segments · "
                   f"{cell['participants']:,} IDs<br>{escape(cell['breakdown'])}")
        folium.CircleMarker(location=[cell["latitude"], cell["longitude"]], radius=RADII[band],
                            color="#ffffff", weight=1, fill=True, fill_color=color_of(cell["land_use"]),
                            fill_opacity=.75, tooltip=folium.Tooltip(tooltip, sticky=True)).add_to(view)
    t = tokens()
    # Title centred like the Altair charts; the bubble-size key sits to the right of the map.
    st.markdown(f'<div style="text-align:center;font-size:16px;font-weight:700;color:{t["ink"]};'
                f'margin:2px 0 6px">{MAP_TITLE}</div>', unsafe_allow_html=True)
    map_col, key_col = st.columns([5, 1], gap="small", vertical_alignment="center")
    with map_col:
        st_folium(view, key=f"lu_map_{periods}_{day_night}", height=height, width=None, returned_objects=[])
    with key_col:
        st.markdown(_size_key_html(), unsafe_allow_html=True)
    return stats

