"""Charts for the Objective 2 land-use page, laid out as one fixed BI screen.

The page shows a filter row, a 100% stacked share bar, a grid-and-bubble
map and three box plots. Filters: study period and day / night. Colours follow
the Objective 1 baseline neutrals (ink #191919 / #5c646c, grid #e4e7ea, and
night mode tokens). Land-use hues stay fixed per category, so a filter never
repaints a category.
"""

from __future__ import annotations

from html import escape
import json
import threading

import altair as alt
import folium
from branca.element import MacroElement
from jinja2 import Template
import pandas as pd
import streamlit as st
from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx

from .land_use import (ALL_LAND_USES, CELL_DEGREES, MIN_PARTICIPANTS, color_of, land_use_shares,
                       load_records, map_cells)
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
CATEGORY = "Land-use category"
# The three focus measures, as rows of the share bar.
MEASURE_TITLES = {"records": "Segments (count)", "hours": "Duration (h)", "km": "Distance (km)"}
SHARE_TITLE = "Share of movement by land-use category"
MAP_TITLE = "Movement clusters by land-use category"
BOX_AXES = {
    "Duration": "Duration (min)",
    "Distance": "Distance (m)",
    "Speed": "Speed (km/h)",
}
# Short enough to fit a third of the screen; the y axis names the land-use category.
BOX_TITLES = {
    "Duration": "Segment duration by land-use category",
    "Distance": "Segment distance by land-use category",
    "Speed": "Segment speed by land-use category",
}
# Text colour for percentage labels inside stacked bars (dark ink on yellow/light grey for contrast).
LABEL_INK = {
    "fields": "#191919",
    "Missing LU": "#191919",
}
# Fixed hour bands keep bubble sizes comparable across filters.
HOUR_CUTS = (1, 10, 100, 1000)
RADII = (2.5, 3.5, 5, 7, 9)


def name(label: str) -> str:
    return DISPLAY.get(label, label)


def tokens() -> dict[str, str]:
    """Text and grid inks from the Objective 1 baseline palette (design.md)."""
    return {"ink": "#191919", "ink2": "#5c646c", "grid": "#e4e7ea", "surface": "#ffffff"}


def _style(chart: alt.TopLevelMixin) -> alt.TopLevelMixin:
    t = tokens()
    return (chart.configure(font="Source Sans Pro, sans-serif", background="transparent",
                            padding={"left": 8, "right": 16, "top": 12, "bottom": 8})
            .configure_view(strokeWidth=0)
            .configure_axis(labelColor=t["ink"], titleColor=t["ink2"], gridColor=t["grid"],
                            domainColor=t["grid"], tickColor=t["grid"], labelFontSize=12,
                            titleFontSize=13, titleFontWeight="normal", titlePadding=8)
            .configure_title(color=t["ink"], subtitleColor=t["ink2"], fontSize=15, fontWeight=600,
                             subtitleFontSize=12, anchor="middle", frame="bounds", offset=10))


def _color(labels: list[str]) -> alt.Color:
    return alt.Color("category:N", legend=None,
                     scale=alt.Scale(domain=[name(x) for x in labels], range=[color_of(x) for x in labels]))


def legend(labels: list[str]) -> None:
    """One shared colour key for every chart on the page."""
    t = tokens()
    items = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:6px;white-space:nowrap">'
        f'<span style="width:13px;height:13px;border-radius:3px;flex:none;background:{color_of(label)}"></span>'
        f'{escape(name(label))}</span>' for label in labels)
    st.markdown(f'<div style="display:flex;flex-wrap:wrap;align-items:center;gap:6px 18px;'
                f'font-size:14px;color:{t["ink"]};margin:4px 0 8px">'
                f'<b style="white-space:nowrap">{CATEGORY}</b>{items}</div>', unsafe_allow_html=True)


def share_bar(summary: pd.DataFrame, labels: list[str], height: int = 320) -> alt.Chart:
    """100% stacked horizontal bars: each category's share of segments, duration and distance."""
    t = tokens()
    rows = []
    for measure, title in MEASURE_TITLES.items():
        part = summary[["land_use", measure, f"{measure}_pct"]].rename(
            columns={measure: "total", f"{measure}_pct": "share_pct"})
        if measure == "records":
            part["total_label"] = part["total"].map(lambda v: f"{v:,.0f} segments")
        elif measure == "hours":
            part["total_label"] = part["total"].map(lambda v: f"{v:,.1f} h")
        else:
            part["total_label"] = part["total"].map(lambda v: f"{v:,.1f} km")
        rows.append(part.assign(measure=title))
    data = pd.concat(rows, ignore_index=True)
    data["category"] = data["land_use"].map(name)
    data["order"] = data["land_use"].map({label: i for i, label in enumerate(labels)})
    data["label"] = data["share_pct"].map(lambda v: f"{v:.0f}%" if v >= 6 else "")
    data["label_color"] = data["land_use"].map(lambda x: LABEL_INK.get(x, "#ffffff"))

    base = alt.Chart(data).encode(
        y=alt.Y("measure:N", sort=list(MEASURE_TITLES.values()), title="Measure",
                scale=alt.Scale(paddingInner=.3, paddingOuter=.15),
                axis=alt.Axis(labelPadding=8, ticks=False, domain=False)),
        x=alt.X("share_pct:Q", stack="normalize", title="Share of total (%)",
                axis=alt.Axis(format="%", values=[0, .25, .5, .75, 1], grid=True)),
        order=alt.Order("order:Q"),
    )
    bars = base.mark_bar(stroke=t["surface"], strokeWidth=2).encode(
        color=_color(labels),
        tooltip=[alt.Tooltip("category:N", title=CATEGORY), alt.Tooltip("measure:N", title="Measure"),
                 alt.Tooltip("share_pct:Q", title="Share of total (%)", format=".1f"),
                 alt.Tooltip("total_label:N", title="Total")],
    )
    text = base.mark_text(fontSize=13, fontWeight="bold", align="center").encode(
        x=alt.X("mid:Q", stack=None),
        text="label:N",
        color=alt.Color("label_color:N", scale=None, legend=None),
    ).transform_stack(stack="share_pct", groupby=["measure"], sort=[alt.SortField("order")],
                      as_=["start", "end"], offset="normalize"
                      ).transform_calculate(mid="(datum.start + datum.end) / 2")
    return _style((bars + text).properties(height=height, title=SHARE_TITLE))


@st.cache_data(show_spinner=False)
def box_stats(periods: tuple[str, ...], day_night: tuple[str, ...], measure: str) -> pd.DataFrame:
    stats, _, _ = _profiles(periods, day_night, measure, "p95")
    return stats.assign(land_use=lambda d: d["land_use"].astype(str)) if not stats.empty else stats


def box_plot(periods: tuple[str, ...], day_night: tuple[str, ...], measure: str,
             labels: list[str], height: int = 280) -> alt.Chart | None:
    """Box (P25 to P75), whiskers (P5 to P95), median and mean for one segment measure."""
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
              scale=alt.Scale(paddingInner=.35, paddingOuter=.25),
              axis=alt.Axis(labelLimit=140, labelPadding=6, labelFontWeight="bold",
                            labelColor=t["ink"], titleColor=t["ink2"], titlePadding=10,
                            ticks=False, domain=False))
    x_max = float(max(stats["p95"].max(), stats["mean"].max() if "mean" in stats else 0)) * 1.08
    x_scale = alt.Scale(domain=[0, x_max], nice=True)
    tips = [alt.Tooltip("category:N", title=CATEGORY),
            alt.Tooltip("records:Q", title="Number of segments (count)", format=",d"),
            alt.Tooltip("p05:Q", title=f"5th percentile ({unit})", format=",.2f"),
            alt.Tooltip("q1:Q", title=f"25th percentile ({unit})", format=",.2f"),
            alt.Tooltip("median:Q", title=f"Median ({unit})", format=",.2f"),
            alt.Tooltip("mean:Q", title=f"Mean ({unit})", format=",.2f"),
            alt.Tooltip("q3:Q", title=f"75th percentile ({unit})", format=",.2f"),
            alt.Tooltip("p95:Q", title=f"95th percentile ({unit})", format=",.2f")]
    base = alt.Chart(stats).encode(y=y, tooltip=tips)
    whisker = base.mark_rule(color=t["ink2"], strokeWidth=1.8).encode(
        x=alt.X("p05:Q", title=BOX_AXES[measure], scale=x_scale,
                axis=alt.Axis(tickCount=5, grid=True, gridDash=[2, 2],
                              labelColor=t["ink"], titleColor=t["ink2"], titlePadding=8)),
        x2="p95:Q")
    caps = [base.mark_tick(color=t["ink2"], size=18, thickness=1.8).encode(x=f"{p}:Q")
            for p in ("p05", "p95")]
    box = base.mark_bar(size=28, cornerRadius=4, stroke=t["ink"], strokeWidth=1.0, opacity=.88).encode(
        x="q1:Q", x2="q3:Q", color=_color(shown))
    median = base.mark_tick(color=t["ink"], size=30, thickness=3.0).encode(x="median:Q")
    mean_dot = base.mark_point(
        shape="diamond", size=70, filled=True, color="#ffffff", stroke=t["ink"], strokeWidth=1.4
    ).encode(x="mean:Q")
    chart = alt.layer(whisker, *caps, box, median, mean_dot).properties(
        height=height, title=BOX_TITLES[measure])
    return _style(chart)


class _FitToFrame(MacroElement):
    """Fill the frame and re-fit the fixed extent whenever the frame is resized."""

    _template = Template("""{% macro script(this, kwargs) %}
        (function () {
            var map = {{ this._parent.get_name() }};
            var bounds = [[{{ this.south }}, {{ this.west }}], [{{ this.north }}, {{ this.east }}]];
            function fitFrame() {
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


class _CellLayers(MacroElement):
    """Grid cells and bubbles drawn by one loop over compact data.

    Writing ~1,200 shapes as separate folium objects made a 1.1 MB page that the
    browser rebuilt on every filter click; one data array keeps it small.
    Each row: [lat, lon, colour, bubble radius, tooltip HTML].
    """

    _template = Template("""{% macro script(this, kwargs) %}
        (function () {
            var map = {{ this._parent.get_name() }};
            var rows = {{ this.rows }}, half = {{ this.half }};
            var canvas = L.canvas(), grid = L.featureGroup(), bubbles = L.featureGroup();
            rows.forEach(function (r) {
                L.rectangle([[r[0] - half, r[1] - half], [r[0] + half, r[1] + half]],
                    {renderer: canvas, color: r[2], weight: 0.8, opacity: 0.8, fillColor: r[2], fillOpacity: 0.35})
                    .bindTooltip(r[4], {sticky: true}).addTo(grid);
                L.circleMarker([r[0], r[1]],
                    {renderer: canvas, radius: r[3], color: "#ffffff", weight: 1, fillColor: r[2], fillOpacity: 0.85})
                    .bindTooltip(r[4], {sticky: true}).addTo(bubbles);
            });
            grid.addTo(map);  // bubbles start off; the layer menu turns them on
            L.control.layers(null, {"Grid cells (land-use category)": grid, "Bubbles (hours per cell)": bubbles},
                             {collapsed: true, position: "topright"}).addTo(map);
        })();
    {% endmacro %}""")

    def __init__(self, rows: list, half: float) -> None:
        super().__init__()
        self._name = "CellLayers"
        self.rows = json.dumps(rows).replace("</", "<\\/")
        self.half = half


def _map_key_html() -> str:
    """Compact wrapping horizontal key below the full-width map."""
    t = tokens()
    bands = ["< 1", "1 to 10", "10 to 100", "100 to 1k", ">= 1k"]
    bubbles = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:5px;white-space:nowrap">'
        f'<span style="display:inline-flex;align-items:center;justify-content:center;width:18px;height:18px">'
        f'<span style="display:inline-block;width:{2 * r}px;height:{2 * r}px;border-radius:50%;'
        f'background:{t["ink2"]};opacity:.65"></span></span>{b}</span>'
        for r, b in zip(RADII, bands))
    return (f'<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px 18px;'
            f'font-size:13px;color:{t["ink"]};margin-top:8px">'
            f'<span style="display:inline-flex;align-items:center;gap:6px;white-space:nowrap">'
            f'<span style="flex:none;width:13px;height:13px;border:1px solid {t["ink2"]};background:{t["ink2"]}33"></span>'
            f'<b>Grid cell</b> (approx. 0.55 km)</span>'
            f'<span style="display:inline-flex;flex-wrap:wrap;align-items:center;gap:6px 12px">'
            f'<b style="white-space:nowrap">Hours per cell:</b>{bubbles}</span></div>')


@st.cache_data(show_spinner=False, max_entries=64)
def map_html(periods: tuple[str, ...], day_night: tuple[str, ...], labels: tuple[str, ...]) -> str | None:
    """Finished map page for one filter choice, cached so a repeat choice costs nothing."""
    records = load_records()
    cells, _ = map_cells(periods, day_night, ALL_LAND_USES, MIN_PARTICIPANTS)
    if not cells.empty:
        cells = cells.loc[cells["land_use"].isin(labels)]
    if cells.empty:
        return None
    # One map extent for every filter so places stay put when filters change.
    full, _ = map_cells(tuple(records["period"].cat.categories), tuple(records["day_night"].cat.categories),
                        ALL_LAND_USES, MIN_PARTICIPANTS)
    south, north = float(full.latitude.min()), float(full.latitude.max())
    west, east = float(full.longitude.min()), float(full.longitude.max())
    view = folium.Map(location=((south + north) / 2, (west + east) / 2), tiles=None,
                      min_zoom=9, max_zoom=16, zoom_start=11, scroll_wheel_zoom=False, control_scale=True,
                      zoom_snap=0.25, zoom_delta=0.5)  # quarter steps let the data fill a small frame
    folium.TileLayer("OpenStreetMap", control=False).add_to(view)
    view.fit_bounds([[south, west], [north, east]], padding=(12, 12))
    rows = []
    for cell in cells.sort_values("hours", ascending=False).to_dict("records"):
        tip = (f"<b>{escape(name(cell['land_use']))}</b> · {cell['share_pct']:.1f}% of hours in this cell<br>"
               f"{cell['hours']:,.1f} h · {cell['km']:,.1f} km · {cell['records']:,} segments · "
               f"{cell['participants']:,} IDs<br>{escape(cell['breakdown'])}")
        band = sum(cell["hours"] >= cut for cut in HOUR_CUTS)
        rows.append([round(cell["latitude"], 5), round(cell["longitude"], 5), color_of(cell["land_use"]),
                     RADII[band], tip])
    view.add_child(_CellLayers(rows, CELL_DEGREES / 2))
    view.add_child(_FitToFrame(south, west, north, east))
    return view.get_root().render()


def map_title() -> None:
    t = tokens()
    st.markdown(f'<div style="text-align:center;font-size:15px;font-weight:600;color:{t["ink"]};'
                f'margin:0 0 8px">{MAP_TITLE}</div>', unsafe_allow_html=True)


def render_map(periods: tuple[str, ...], day_night: tuple[str, ...], labels: list[str], height: int = 440,
               title: bool = True) -> None:
    """Grid + bubble: each privacy-safe cell is shaded and carries a bubble sized by hours.

    The grid layer starts on and the bubble layer starts off (the layer menu turns it on).
    """
    if title:
        map_title()
    html = map_html(periods, day_night, tuple(labels))
    if html is None:
        st.info("No map cells have at least five contributing tracked IDs for this selection.")
        return
    # A plain HTML frame at full container width so it never squeezes when the sidebar is open.
    st.iframe(html, height=height, alt="Map of movement clusters by land-use category.")
    st.markdown(_map_key_html(), unsafe_allow_html=True)


def _warm(periods_all: tuple[str, ...], days_all: tuple[str, ...], labels: tuple[str, ...]) -> None:
    """Fill the caches for every Study period x Time of day choice."""
    for periods in [periods_all, *((p,) for p in periods_all)]:
        for day_night in [days_all, *((d,) for d in days_all)]:
            land_use_shares(periods, day_night)
            for measure in BOX_AXES:
                box_stats(periods, day_night, measure)
            map_html(periods, day_night, labels)


@st.cache_resource(show_spinner=False)
def warm_caches(periods_all: tuple[str, ...], days_all: tuple[str, ...], labels: tuple[str, ...]) -> threading.Thread:
    """Start the cache warm-up once per server, in the background, so the page is not held up."""
    thread = threading.Thread(target=_warm, args=(periods_all, days_all, labels), daemon=True)
    add_script_run_ctx(thread, get_script_run_ctx())
    thread.start()
    return thread
