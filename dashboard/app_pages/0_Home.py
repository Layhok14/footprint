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
            height: 138px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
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
        .kpi-note {{
            color: {INK2};
            font-size: 0.82rem;
            line-height: 1.35;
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


def _kpi_box(label: str, value: str, note: str) -> str:
    return (
        f'<div class="kpi-box">'
        f'  <div class="kpi-label">{label}</div>'
        f'  <div class="kpi-value">{value}</div>'
        f'  <div class="kpi-note">{note}</div>'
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
          <th class="num">Rows</th>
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

st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Overview information (4 equal-height boxes, single-line numbers)
# --------------------------------------------------------------------------- #
st.subheader("Overview information")
st.caption("Unfiltered totals for 2018 and 2019 combined across all 3 GPS track files.")

c1, c2, c3, c4 = st.columns(4, gap="medium")
c1.markdown(
    _kpi_box(
        "Total movement segments",
        f"{total_segments:,}",
        "All rows across the 3 GPS track files",
    ),
    unsafe_allow_html=True,
)
c2.markdown(
    _kpi_box(
        "Total tracked IDs",
        f"{total_ids:,}",
        f"{ids_2018} in 2018 + {ids_2019} in 2019 (no overlap)",
    ),
    unsafe_allow_html=True,
)
c3.markdown(
    _kpi_box(
        "Total recorded hours",
        f"{total_hours:,.0f} h",
        "Sum of Duration_h across all rows",
    ),
    unsafe_allow_html=True,
)
c4.markdown(
    _kpi_box(
        "Total recorded distance",
        f"{total_distance:,.0f} km",
        "Sum of Length_km across all rows",
    ),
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
# Context (combines scope, measurement focus, categories, and key terms)
# --------------------------------------------------------------------------- #
st.subheader("Context")
st.markdown(
    "Reference: Pepey A. et al. (2022). Mobility evaluation by GPS tracking in a rural, low-income "
    "population in Cambodia. PLoS ONE 17(5): e0266460. Supplementary tables S1 to S4. "
    "Each row is one movement segment, not a person, a full trip, or a raw GPS point. "
    "This dashboard describes recorded movement and data quality; it does not estimate disease risk."
)
st.markdown(
    "Across the four objectives, this dashboard focuses on **segment counts**, "
    "**duration (`Duration_h`)**, **distance (`Length_km`)**, **speed (`Speed_km_h`)**, "
    "**time of day (`DayNight`)**, **land use (`LU`)**, and **location (`x__geo_`, `y__geo_`)**. "
    "Data quality checks also use static GPS accuracy tests (`Environment`) and two follow-up "
    "questionnaires (declared device removals and reported land visits)."
)

context_items = [
    (
        "Movement segment (row)",
        "One recorded interval from Start to End with duration, distance, speed, day/night label, land use, and coordinates. Not a full trip or a person.",
    ),
    (
        "Tracked ID",
        "Anonymous label for one tracked participant in a release (e.g. G001 in 2018, G_II_001 in 2019). The 151 and 197 IDs do not overlap and may not link to the same person across years.",
    ),
    (
        "Study period",
        "The two collection rounds: 2018 (rainy season, Apr to Sep 2018) and 2019 (dry season, Feb to Apr 2019).",
    ),
    (
        "Day / Night (DayNight)",
        "Time-of-day label assigned to each segment: Day (1,827,605 rows) or Night (798,813 rows).",
    ),
    (
        "Land-use category (LU)",
        "Where movement occurred in the GPS track files: fields (1,143,429 rows), built-up areas (1,033,815), plantations (240,903), forest (204,427), or 0 unclassified (3,844).",
    ),
    (
        "Environment category",
        "Used only in the separate GPS accuracy test file (42,377 static fixes, not movement tracks): House, Forest, Plantation, and Open Space. These test how canopy or walls affect positional error (m).",
    ),
    (
        "Measurements",
        "Duration_h is segment time (h), Length_km is distance traveled (km), and Speed_km_h is average speed (km/h). Medians are used alongside totals so extreme values do not dominate.",
    ),
    (
        "Exposure normalization",
        "Adjusting totals by recorded time (for example, km per hour or share of time) so participants tracked longer do not dominate comparisons.",
    ),
    (
        "Data quality context",
        "Positional error from static tests, untracked gaps in recording, unclassified rows (LU = 0), declared device removals, and self-reported land visits.",
    ),
]
rows_html = "".join(
    f'<tr><td class="term-cell">{term}</td><td>{meaning}</td></tr>'
    for term, meaning in context_items
)
st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Key terms, fields, and categories (plain visible table, no wrapper/expander)
# --------------------------------------------------------------------------- #
st.subheader("Key terms, fields, and categories")
st.markdown(
    f"""
    <table class="home-table">
      <thead>
        <tr>
          <th>Term or category</th>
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

st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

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
