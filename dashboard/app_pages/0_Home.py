"""Footprints dashboard Home page: dataset background, overview, and key terms."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import altair as alt
import pandas as pd
import streamlit as st

from lib.data import (
    DATASET_DOWNLOAD_URL,
    datasets_available,
    load_tracks,
    missing_files,
)
from lib.ui import sidebar_status

st.set_page_config(
    page_title="Footprints: Human Movement, Mondulkiri",
    layout="wide",
)

sidebar_status()

# Baseline palette from Objective 1 (1_Day_Night_Mobility.py)
NIGHT_MODE = bool(st.session_state.get("night_mode"))
if NIGHT_MODE:
    INK, INK2, GRID = "#fafafa", "#b0b8c4", "#30363d"
    CARD_BG, CARD_BORDER, ROW_BORDER = "#161b22", "#30363d", "#262c34"
else:
    INK, INK2, GRID = "#191919", "#5c646c", "#e4e7ea"
    CARD_BG, CARD_BORDER, ROW_BORDER = "#ffffff", "#d8dde3", "#e6eaee"

BLUE = "#257de0"    # 2018 baseline
ORANGE = "#f47230"  # 2019 baseline

YEAR_ORDER = ["2018", "2019"]
YEAR_COLOR = {"2018": BLUE, "2019": ORANGE}

alt.data_transformers.disable_max_rows()


def _inject_home_css() -> None:
    st.markdown(
        f"""
        <style>
        .kpi-box {{
            background-color: {CARD_BG};
            border: 1px solid {CARD_BORDER};
            border-radius: 8px;
            padding: 18px 20px;
            height: 108px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            gap: 8px;
            box-sizing: border-box;
        }}
        .kpi-label {{
            color: {INK2};
            font-size: 0.9rem;
            font-weight: 500;
            line-height: 1.3;
        }}
        .kpi-value {{
            color: {INK};
            font-size: clamp(1.5rem, 1.95vw, 2rem);
            font-weight: 700;
            letter-spacing: -0.02em;
            line-height: 1.15;
            white-space: nowrap;
            font-variant-numeric: tabular-nums;
        }}
        .home-table {{
            width: 100%;
            border-collapse: collapse;
            margin: 0.4rem 0 0 0 !important;
            border: none !important;
            font-size: 0.92rem;
        }}
        .home-table th {{
            text-align: left;
            color: {INK2};
            font-weight: 600;
            padding: 10px 12px;
            background-color: transparent !important;
            border-top: none !important;
            border-left: none !important;
            border-right: none !important;
            border-bottom: 1px solid {CARD_BORDER} !important;
            white-space: nowrap;
        }}
        .home-table th.num,
        .home-table td.num {{
            text-align: right;
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
        }}
        .home-table tbody tr:last-child td {{
            border-bottom: none !important;
        }}
        .home-table td {{
            color: {INK};
            padding: 10px 12px;
            border-top: none !important;
            border-left: none !important;
            border-right: none !important;
            border-bottom: 1px solid {ROW_BORDER} !important;
            vertical-align: top;
            line-height: 1.45;
            white-space: normal;
            word-wrap: break-word;
        }}
        .home-table td.term-cell {{
            font-weight: 600;
            width: 24%;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _kpi_box(label: str, value: str) -> str:
    return (
        f'<div class="kpi-box">'
        f'  <div class="kpi-label">{label}</div>'
        f'  <div class="kpi-value">{value}</div>'
        f'</div>'
    )


def _rows_by_year_chart(df: pd.DataFrame) -> alt.Chart:
    summary = (
        df.groupby("year", observed=True, as_index=False)
        .agg(rows=("year", "size"), ids=("ID", "nunique"), hours=("Duration_h", "sum"))
    )
    total = int(summary["rows"].sum())
    summary["year_str"] = summary["year"].astype(str)
    summary["share_pct"] = summary["rows"] / total * 100.0
    summary["season"] = summary["year_str"].map(
        {"2018": "2018 (Rainy)", "2019": "2019 (Dry)"}
    )
    summary["label"] = summary.apply(
        lambda r: f"{int(r['rows']):,} ({r['share_pct']:.1f}%)", axis=1
    )
    max_rows = int(summary["rows"].max())

    base = alt.Chart(summary).encode(
        x=alt.X(
            "season:N",
            title="Study period (season)",
            sort=["2018 (Rainy)", "2019 (Dry)"],
            axis=alt.Axis(labelAngle=0, labelFontSize=13, grid=False, titlePadding=10),
        ),
        y=alt.Y(
            "rows:Q",
            title="Number of movement segments (count)",
            scale=alt.Scale(domain=[0, max_rows * 1.18]),
            axis=alt.Axis(format="~s", gridColor=GRID, titlePadding=10),
        ),
        color=alt.Color(
            "year_str:N",
            scale=alt.Scale(domain=YEAR_ORDER, range=[YEAR_COLOR[y] for y in YEAR_ORDER]),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip("season:N", title="Study period"),
            alt.Tooltip("rows:Q", title="Number of segments", format=","),
            alt.Tooltip("share_pct:Q", title="Share of segments (%)", format=".1f"),
            alt.Tooltip("ids:Q", title="Tracked IDs (count)", format=","),
            alt.Tooltip("hours:Q", title="Recorded duration (h)", format=",.1f"),
        ],
    )
    bars = base.mark_bar(size=84)
    labels = base.mark_text(
        dy=-8, baseline="bottom", align="center", fontSize=12.5, fontWeight="bold"
    ).encode(text="label:N", color=alt.value(INK))

    return (
        (bars + labels)
        .properties(
            height=290,
            padding={"left": 6, "right": 12, "top": 20, "bottom": 6},
            title=alt.TitleParams(
                "Number of movement segments per study period",
                subtitle="Combined totals across all released GPS track files",
                anchor="start",
                offset=12,
                fontSize=15,
                subtitleFontSize=12,
                color=INK,
                subtitleColor=INK2,
            ),
        )
        .configure_axis(labelColor=INK, titleColor=INK2, domainColor=GRID, tickColor=GRID)
        .configure_view(stroke=None)
    )


def _rows_by_file_chart(df: pd.DataFrame) -> alt.Chart:
    by_file = (
        df.groupby(["file", "year"], observed=True, as_index=False)
        .agg(rows=("year", "size"), ids=("ID", "nunique"))
    )
    file_labels = {
        "GPStracks2018.csv": "2018 file",
        "GPStracks2019-part1.csv": "2019 part 1",
        "GPStracks2019-part2.csv": "2019 part 2",
    }
    by_file["year_str"] = by_file["year"].astype(str)
    by_file["short_name"] = by_file["file"].map(file_labels)
    by_file["label"] = by_file.apply(
        lambda r: f"{int(r['rows']):,} ({int(r['ids'])} IDs)", axis=1
    )
    max_rows = int(by_file["rows"].max())

    base = alt.Chart(by_file).encode(
        y=alt.Y(
            "short_name:N",
            title="Source CSV file",
            sort=["2018 file", "2019 part 1", "2019 part 2"],
            axis=alt.Axis(labelFontSize=12, labelLimit=140, grid=False, titlePadding=10),
        ),
        x=alt.X(
            "rows:Q",
            title="Number of movement segments (count)",
            scale=alt.Scale(domain=[0, max_rows * 1.85]),
            axis=alt.Axis(format="~s", gridColor=GRID, titlePadding=10),
        ),
        color=alt.Color(
            "year_str:N",
            scale=alt.Scale(domain=YEAR_ORDER, range=[YEAR_COLOR[y] for y in YEAR_ORDER]),
            legend=alt.Legend(title="Study year", orient="top"),
        ),
        tooltip=[
            alt.Tooltip("file:N", title="Source CSV file"),
            alt.Tooltip("year_str:N", title="Study year"),
            alt.Tooltip("rows:Q", title="Number of segments", format=","),
            alt.Tooltip("ids:Q", title="Tracked IDs (count)", format=","),
        ],
    )
    bars = base.mark_bar(height=30)
    labels = base.mark_text(
        dx=8, align="left", baseline="middle", fontSize=12, fontWeight="bold"
    ).encode(text="label:N", color=alt.value(INK))

    return (
        (bars + labels)
        .properties(
            height=290,
            padding={"left": 6, "right": 18, "top": 20, "bottom": 6},
            title=alt.TitleParams(
                "Number of movement segments by source file",
                subtitle="2019 is split across two CSV files",
                anchor="start",
                offset=12,
                fontSize=15,
                subtitleFontSize=12,
                color=INK,
                subtitleColor=INK2,
            ),
        )
        .configure_axis(labelColor=INK, titleColor=INK2, domainColor=GRID, tickColor=GRID)
        .configure_legend(labelColor=INK, titleColor=INK2)
        .configure_view(stroke=None)
    )


def _segments_by_daynight_chart(df: pd.DataFrame) -> alt.Chart:
    summary = (
        df.groupby("DayNight", observed=True, as_index=False)
        .agg(rows=("DayNight", "size"), hours=("Duration_h", "sum"))
    )
    total = int(summary["rows"].sum())
    summary["share_pct"] = summary["rows"] / total * 100.0
    summary["label"] = summary.apply(
        lambda r: f"{int(r['rows']):,} ({r['share_pct']:.1f}%)", axis=1
    )
    order = ["Day", "Night"]
    colors = {"Day": "#f2a600", "Night": BLUE}
    max_rows = int(summary["rows"].max())

    base = alt.Chart(summary).encode(
        y=alt.Y(
            "DayNight:N",
            title="Time of day",
            sort=order,
            scale=alt.Scale(paddingInner=0.4, paddingOuter=0.3),
            axis=alt.Axis(labelFontSize=12, grid=False, titlePadding=10),
        ),
        x=alt.X(
            "rows:Q",
            title="Number of movement segments (count)",
            scale=alt.Scale(domain=[0, max_rows * 1.48]),
            axis=alt.Axis(format="~s", tickCount=5, gridColor=GRID, titlePadding=8),
        ),
        color=alt.Color(
            "DayNight:N",
            scale=alt.Scale(domain=order, range=[colors[k] for k in order]),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip("DayNight:N", title="Time of day"),
            alt.Tooltip("rows:Q", title="Number of segments (count)", format=","),
            alt.Tooltip("share_pct:Q", title="Share of segments (%)", format=".1f"),
            alt.Tooltip("hours:Q", title="Recorded duration (h)", format=",.1f"),
        ],
    )
    bars = base.mark_bar(height={"band": 0.65})
    labels = base.mark_text(
        dx=8, align="left", baseline="middle", fontSize=12, fontWeight="bold"
    ).encode(text="label:N", color=alt.value(INK))

    return (
        (bars + labels)
        .properties(
            height=250,
            padding={"left": 8, "right": 16, "top": 16, "bottom": 8},
            title=alt.TitleParams(
                "Segments by time of day",
                subtitle="Preview of Objective 1 (2018 and 2019 combined)",
                anchor="start",
                offset=12,
                fontSize=15,
                subtitleFontSize=12,
                color=INK,
                subtitleColor=INK2,
            ),
        )
        .configure_axis(labelColor=INK, titleColor=INK2, domainColor=GRID, tickColor=GRID, labelFontSize=12, titleFontSize=13)
        .configure_view(stroke=None)
    )


def _segments_by_land_use_chart(df: pd.DataFrame) -> alt.Chart:
    lu_labels = {
        "fields": "Fields",
        "built-up areas": "Built-up areas",
        "plantations": "Plantations",
        "forest": "Forest",
        "0": "Unclassified",
    }
    lu_colors = {
        "Fields": "#f2a600",
        "Built-up areas": "#ec4647",
        "Plantations": BLUE,
        "Forest": "#008a17",
        "Unclassified": "#8a8a8a",
    }
    summary = (
        df.assign(lu_key=df["LU"].astype(str).str.strip())
        .groupby("lu_key", observed=True, as_index=False)
        .agg(rows=("lu_key", "size"), hours=("Duration_h", "sum"))
    )
    summary["category"] = summary["lu_key"].map(lambda k: lu_labels.get(k, k))
    total = int(summary["rows"].sum())
    summary["share_pct"] = summary["rows"] / total * 100.0
    summary["label"] = summary.apply(
        lambda r: f"{int(r['rows']):,} ({r['share_pct']:.1f}%)", axis=1
    )
    order = summary.sort_values("rows", ascending=False)["category"].tolist()
    max_rows = int(summary["rows"].max())

    base = alt.Chart(summary).encode(
        y=alt.Y(
            "category:N",
            title="Land-use category",
            sort=order,
            scale=alt.Scale(paddingInner=0.35, paddingOuter=0.25),
            axis=alt.Axis(labelFontSize=12, labelLimit=130, grid=False, titlePadding=10),
        ),
        x=alt.X(
            "rows:Q",
            title="Number of movement segments (count)",
            scale=alt.Scale(domain=[0, max_rows * 1.58]),
            axis=alt.Axis(format="~s", tickCount=5, gridColor=GRID, titlePadding=8),
        ),
        color=alt.Color(
            "category:N",
            scale=alt.Scale(
                domain=list(lu_colors.keys()),
                range=list(lu_colors.values()),
            ),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip("category:N", title="Land-use category"),
            alt.Tooltip("rows:Q", title="Number of segments (count)", format=","),
            alt.Tooltip("share_pct:Q", title="Share of segments (%)", format=".1f"),
            alt.Tooltip("hours:Q", title="Recorded duration (h)", format=",.1f"),
        ],
    )
    bars = base.mark_bar(height={"band": 0.68})
    labels = base.mark_text(
        dx=8, align="left", baseline="middle", fontSize=12, fontWeight="bold"
    ).encode(text="label:N", color=alt.value(INK))

    return (
        (bars + labels)
        .properties(
            height=250,
            padding={"left": 8, "right": 16, "top": 16, "bottom": 8},
            title=alt.TitleParams(
                "Segments by land-use category",
                subtitle="Preview of Objective 2 (2018 and 2019 combined)",
                anchor="start",
                offset=12,
                fontSize=15,
                subtitleFontSize=12,
                color=INK,
                subtitleColor=INK2,
            ),
        )
        .configure_axis(labelColor=INK, titleColor=INK2, domainColor=GRID, tickColor=GRID, labelFontSize=12, titleFontSize=13)
        .configure_view(stroke=None)
    )


# --------------------------------------------------------------------------- #
# Header
# --------------------------------------------------------------------------- #
_inject_home_css()

st.title("Footprints")
st.markdown(
    "Human movement GPS tracks from Kaev Seima, Mondulkiri, Cambodia (2018 to 2019)."
)

if not datasets_available():
    st.warning(
        f"`datasets/` is missing {len(missing_files())} required file(s). "
        "Download the data before opening the charts."
    )
    st.markdown(
        f"""
1. Create the folder: `mkdir datasets`
2. Download the zip from [SharePoint]({DATASET_DOWNLOAD_URL})
3. Extract into `datasets/`: `unzip <downloaded-file>.zip -d datasets`
4. Refresh this page.
"""
    )
    st.stop()

# --------------------------------------------------------------------------- #
# Load tracks
# --------------------------------------------------------------------------- #
tracks = load_tracks()

total_segments = len(tracks)
total_hours = float(tracks["Duration_h"].sum())
total_distance = float(tracks["Length_km"].sum())

ids_2018 = int(tracks.loc[tracks["year"] == "2018", "ID"].nunique())
ids_2019 = int(tracks.loc[tracks["year"] == "2019", "ID"].nunique())
total_ids = int(tracks["ID"].nunique())

rows_2018 = int((tracks["year"] == "2018").sum())
rows_2019 = int((tracks["year"] == "2019").sum())
hours_2018 = float(tracks.loc[tracks["year"] == "2018", "Duration_h"].sum())
hours_2019 = float(tracks.loc[tracks["year"] == "2019", "Duration_h"].sum())

# --------------------------------------------------------------------------- #
# About the dataset (top section)
# --------------------------------------------------------------------------- #
st.subheader("About the dataset")
st.markdown(
    "Researchers in **Kaev Seima district, Mondulkiri** gave GPS loggers to men aged **13 to 60** "
    "for about **two weeks** to record where people went during daily work in fields, plantations, "
    "and forests. Two rounds were collected to cover both seasons, followed by short questionnaires "
    "on land visits and times participants removed the device."
)

st.markdown(
    f"""
    <table class="home-table">
      <thead>
        <tr>
          <th>Year</th>
          <th>Season</th>
          <th>Dates</th>
          <th class="num">Enrolled</th>
          <th>Tracked IDs</th>
          <th class="num">Segments</th>
          <th class="num">Hours</th>
          <th>CSV files</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>2018</strong></td>
          <td>Rainy</td>
          <td>Apr to Sep 2018</td>
          <td class="num">160</td>
          <td>{ids_2018} (G001 to G160)</td>
          <td class="num">{rows_2018:,}</td>
          <td class="num">{hours_2018:,.0f} h</td>
          <td>GPStracks2018.csv</td>
        </tr>
        <tr>
          <td><strong>2019</strong></td>
          <td>Dry</td>
          <td>Feb to Apr 2019</td>
          <td class="num">200</td>
          <td>{ids_2019} (G_II_001 to G_II_200)</td>
          <td class="num">{rows_2019:,}</td>
          <td class="num">{hours_2019:,.0f} h</td>
          <td>GPStracks2019-part1.csv, part2.csv</td>
        </tr>
      </tbody>
    </table>
    """,
    unsafe_allow_html=True,
)

st.caption(
    "Supporting files used in Objective 4: GPS_tests_AllEnvironments.csv (42,377 static fixes) "
    "and 2 follow-up questionnaire CSVs (declared removals and reported land visits)."
)

st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Overview information (4 equal-height boxes, single-line numbers)
# --------------------------------------------------------------------------- #
st.subheader("Overview information")
st.caption(
    f"Unfiltered totals for 2018 and 2019 combined across all 3 GPS track files "
    f"({ids_2018} tracked IDs in 2018 + {ids_2019} in 2019, no overlap)."
)

c1, c2, c3, c4 = st.columns(4, gap="medium")
c1.markdown(
    _kpi_box("Total movement segments", f"{total_segments:,}"),
    unsafe_allow_html=True,
)
c2.markdown(
    _kpi_box("Total tracked IDs", f"{total_ids:,}"),
    unsafe_allow_html=True,
)
c3.markdown(
    _kpi_box("Total recorded hours", f"{total_hours:,.0f} h"),
    unsafe_allow_html=True,
)
c4.markdown(
    _kpi_box("Total recorded distance", f"{total_distance:,.0f} km"),
    unsafe_allow_html=True,
)

st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Rows recorded each year
# --------------------------------------------------------------------------- #
chart_left, chart_right = st.columns([1.05, 1], gap="large")
with chart_left:
    st.altair_chart(_rows_by_year_chart(tracks), width="stretch")
with chart_right:
    st.altair_chart(_rows_by_file_chart(tracks), width="stretch")

st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Time of day and land-use breakdown (previews of Objectives 1 and 2)
# --------------------------------------------------------------------------- #
preview_left, preview_right = st.columns([1.05, 1], gap="large")
with preview_left:
    st.altair_chart(_segments_by_daynight_chart(tracks), width="stretch")
with preview_right:
    st.altair_chart(_segments_by_land_use_chart(tracks), width="stretch")

st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Objectives
# --------------------------------------------------------------------------- #
st.subheader("Objectives")
st.markdown(
    """
- **Objective 1: Day and night mobility.** Compare segment counts, duration, distance, and speed between day and night.
- **Objective 2: Land-use map.** See where movement was recorded and compare shares across land-use types.
- **Objective 3: Participant profiles.** Compare individuals and see how uneven tracking time affects totals.
- **Objective 4: Data quality.** Check GPS positional accuracy, tracking coverage, and follow-up questionnaires.
"""
)

st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Context
# --------------------------------------------------------------------------- #
st.subheader("Context")
st.markdown(
    "Reference: Pepey A. et al. (2022). Mobility evaluation by GPS tracking in a rural, low-income "
    "population in Cambodia. PLoS ONE 17(5): e0266460. Supplementary tables S1 to S4. "
    "Each row is one movement segment, not a person, a full trip, or a raw GPS point. "
    "This dashboard describes recorded movement and data quality; it does not estimate disease risk."
)

context_items = [
    (
        "Movement segment (row)",
        "One recorded interval from Start to End with duration, distance, speed, day/night label, land use, and coordinates.",
    ),
    (
        "Tracked ID",
        "Anonymous label for one participant in one release (G001 in 2018, G_II_001 in 2019). The 151 and 197 IDs do not overlap.",
    ),
    (
        "Study period",
        "Two collection rounds: 2018 (rainy season, Apr to Sep) and 2019 (dry season, Feb to Apr).",
    ),
    (
        "Measurements",
        "Duration_h (h), Length_km (km), and Speed_km_h (km/h). Medians sit beside totals so extreme values do not dominate.",
    ),
    (
        "Exposure normalization",
        "Dividing totals by recorded hours (for example, km per recorded h) so participants tracked longer do not dominate comparisons.",
    ),
    (
        "Static accuracy tests",
        "Separate file of 42,377 fixed-point GPS fixes across House, Forest, Plantation, and Open Space used in Objective 4 to measure positional error (m).",
    ),
]
rows_html = "".join(
    f'<tr><td class="term-cell">{term}</td><td>{meaning}</td></tr>'
    for term, meaning in context_items
)
st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Key terms (plain visible table, no wrapper/expander)
# --------------------------------------------------------------------------- #
st.subheader("Key terms")
st.markdown(
    f"""
    <table class="home-table">
      <thead>
        <tr>
          <th>Term</th>
          <th>Meaning in this dashboard</th>
        </tr>
      </thead>
      <tbody>
        {rows_html}
      </tbody>
    </table>
    """,
    unsafe_allow_html=True,
)
