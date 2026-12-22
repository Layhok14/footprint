"""Footprints dashboard Home page: dataset background, overview, and key terms."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from lib.data import (
    DATASET_DOWNLOAD_URL,
    datasets_available,
    inventory,
    load_removals,
    load_tests,
    load_tracks,
    load_visits,
    missing_files,
)

st.set_page_config(
    page_title="Footprints: Human Movement, Mondulkiri",
    layout="wide",
)

# Baseline palette from Objective 1 (1_Day_Night_Mobility.py)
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
            axis=alt.Axis(labelAngle=0, labelFontSize=12, grid=False, titlePadding=8),
        ),
        y=alt.Y(
            "rows:Q",
            title="Segments (count)",
            scale=alt.Scale(domain=[0, max_rows * 1.18]),
            axis=alt.Axis(format="~s", tickCount=5, gridColor=GRID, titlePadding=10),
        ),
        color=alt.Color(
            "year_str:N",
            scale=alt.Scale(domain=YEAR_ORDER, range=[YEAR_COLOR[y] for y in YEAR_ORDER]),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip("season:N", title="Study period"),
            alt.Tooltip("rows:Q", title="Number of segments (count)", format=","),
            alt.Tooltip("share_pct:Q", title="Share of segments (%)", format=".1f"),
            alt.Tooltip("ids:Q", title="Tracked IDs (count)", format=","),
            alt.Tooltip("hours:Q", title="Recorded duration (h)", format=",.1f"),
        ],
    )
    bars = base.mark_bar(size=84)
    labels = base.mark_text(
        dy=-8, baseline="bottom", align="center", fontSize=12, fontWeight="bold"
    ).encode(text="label:N", color=alt.value(INK))

    return (
        (bars + labels)
        .properties(
            height=260,
            padding={"left": 8, "right": 16, "top": 16, "bottom": 8},
            title=alt.TitleParams(
                "Segments by study period",
                anchor="middle",
                offset=12,
                fontSize=15,
                color=INK,
            ),
        )
        .configure_axis(labelColor=INK, titleColor=INK2, domainColor=GRID, tickColor=GRID, labelFontSize=12, titleFontSize=13)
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
            scale=alt.Scale(paddingInner=0.35, paddingOuter=0.25),
            axis=alt.Axis(labelFontSize=12, labelLimit=140, grid=False, titlePadding=10),
        ),
        x=alt.X(
            "rows:Q",
            title="Segments (count)",
            scale=alt.Scale(domain=[0, max_rows * 1.65]),
            axis=alt.Axis(format="~s", tickCount=5, gridColor=GRID, titlePadding=8),
        ),
        color=alt.Color(
            "year_str:N",
            scale=alt.Scale(domain=YEAR_ORDER, range=[YEAR_COLOR[y] for y in YEAR_ORDER]),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip("file:N", title="Source CSV file"),
            alt.Tooltip("year_str:N", title="Study year"),
            alt.Tooltip("rows:Q", title="Number of segments (count)", format=","),
            alt.Tooltip("ids:Q", title="Tracked IDs (count)", format=","),
        ],
    )
    bars = base.mark_bar(height={"band": 0.68})
    labels = base.mark_text(
        dx=8, align="left", baseline="middle", fontSize=12, fontWeight="bold"
    ).encode(text="label:N", color=alt.value(INK))

    return (
        (bars + labels)
        .properties(
            height=260,
            padding={"left": 8, "right": 16, "top": 16, "bottom": 8},
            title=alt.TitleParams(
                "Segments by source file",
                anchor="middle",
                offset=12,
                fontSize=15,
                color=INK,
            ),
        )
        .configure_axis(labelColor=INK, titleColor=INK2, domainColor=GRID, tickColor=GRID, labelFontSize=12, titleFontSize=13)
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
            title="Segments (count)",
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
                anchor="middle",
                offset=12,
                fontSize=15,
                color=INK,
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
            title="Segments (count)",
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
                anchor="middle",
                offset=12,
                fontSize=15,
                color=INK,
            ),
        )
        .configure_axis(labelColor=INK, titleColor=INK2, domainColor=GRID, tickColor=GRID, labelFontSize=12, titleFontSize=13)
        .configure_view(stroke=None)
    )


def _recorded_hours_by_id_chart(df: pd.DataFrame) -> alt.Chart:
    """Preview of Objective 3: spread of recorded hours across tracked IDs."""
    by_id = (
        df.groupby(["year", "ID"], observed=True, as_index=False)
        .agg(hours=("Duration_h", "sum"), rows=("ID", "size"))
    )
    band_order = ["Under 24 h", "24 to 72 h", "3 to 7 d", "1 to 2 wk", "Over 2 wk"]
    by_id["band"] = pd.cut(
        by_id["hours"],
        bins=[0, 24, 72, 168, 336, np.inf],
        labels=band_order,
    ).astype(str)
    summary = (
        by_id.groupby("band", observed=False)
        .size()
        .reindex(band_order, fill_value=0)
        .rename("ids")
        .reset_index()
    )
    total = int(summary["ids"].sum())
    summary["share_pct"] = summary["ids"] / total * 100.0
    summary["low_cov"] = summary["band"] == "Under 24 h"
    summary["label"] = summary.apply(
        lambda r: f"{int(r['ids'])} ({r['share_pct']:.0f}%)", axis=1
    )
    max_ids = int(summary["ids"].max())

    base = alt.Chart(summary).encode(
        x=alt.X(
            "band:N",
            title="Recorded hours per tracked ID",
            sort=band_order,
            axis=alt.Axis(labelAngle=0, labelFontSize=12, grid=False, titlePadding=8),
        ),
        y=alt.Y(
            "ids:Q",
            title="Number of tracked IDs (count)",
            scale=alt.Scale(domain=[0, max_ids * 1.2]),
            axis=alt.Axis(tickCount=5, gridColor=GRID, titlePadding=10),
        ),
        color=alt.condition(
            alt.datum.low_cov,
            alt.value(ORANGE),
            alt.value(BLUE),
        ),
        tooltip=[
            alt.Tooltip("band:N", title="Recorded hours band"),
            alt.Tooltip("ids:Q", title="Number of tracked IDs (count)", format=","),
            alt.Tooltip("share_pct:Q", title="Share of tracked IDs (%)", format=".1f"),
        ],
    )
    bars = base.mark_bar(width={"band": 0.65})
    labels = base.mark_text(
        dy=-8, baseline="bottom", align="center", fontSize=12, fontWeight="bold"
    ).encode(text="label:N", color=alt.value(INK))

    return (
        (bars + labels)
        .properties(
            height=260,
            padding={"left": 8, "right": 16, "top": 16, "bottom": 8},
            title=alt.TitleParams(
                "Tracked IDs by recorded hours",
                anchor="middle",
                offset=12,
                fontSize=15,
                color=INK,
            ),
        )
        .configure_axis(labelColor=INK, titleColor=INK2, domainColor=GRID, tickColor=GRID, labelFontSize=12, titleFontSize=13)
        .configure_view(stroke=None)
    )


def _test_fixes_by_env_chart(tests: pd.DataFrame) -> alt.Chart:
    """Preview of Objective 4: static GPS test fixes by environment."""
    env_order = ["House", "Forest", "Plantation", "Open Space"]
    env_colors = {
        "Open Space": "#f2a600",
        "House": ORANGE,
        "Forest": "#008a17",
        "Plantation": BLUE,
    }
    summary = (
        tests.groupby("Environment", observed=True, as_index=False)
        .agg(fixes=("N", "size"), devices=("Device", "nunique"))
    )
    total = int(summary["fixes"].sum())
    summary["share_pct"] = summary["fixes"] / total * 100.0
    summary["label"] = summary.apply(
        lambda r: f"{int(r['fixes']):,} ({r['share_pct']:.0f}%)", axis=1
    )
    max_fixes = int(summary["fixes"].max())

    base = alt.Chart(summary).encode(
        y=alt.Y(
            "Environment:N",
            title="Test environment",
            sort=env_order,
            scale=alt.Scale(paddingInner=0.35, paddingOuter=0.25),
            axis=alt.Axis(labelFontSize=12, labelLimit=130, grid=False, titlePadding=10),
        ),
        x=alt.X(
            "fixes:Q",
            title="Number of test fixes (count)",
            scale=alt.Scale(domain=[0, max_fixes * 1.55]),
            axis=alt.Axis(format="~s", tickCount=5, gridColor=GRID, titlePadding=8),
        ),
        color=alt.Color(
            "Environment:N",
            scale=alt.Scale(
                domain=env_order,
                range=[env_colors[e] for e in env_order],
            ),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip("Environment:N", title="Test environment"),
            alt.Tooltip("fixes:Q", title="Number of test fixes (count)", format=","),
            alt.Tooltip("share_pct:Q", title="Share of test fixes (%)", format=".1f"),
            alt.Tooltip("devices:Q", title="GPS devices tested (count)", format=","),
        ],
    )
    bars = base.mark_bar(height={"band": 0.68})
    labels = base.mark_text(
        dx=8, align="left", baseline="middle", fontSize=12, fontWeight="bold"
    ).encode(text="label:N", color=alt.value(INK))

    return (
        (bars + labels)
        .properties(
            height=260,
            padding={"left": 8, "right": 16, "top": 16, "bottom": 8},
            title=alt.TitleParams(
                "Static GPS test fixes by environment",
                anchor="middle",
                offset=12,
                fontSize=15,
                color=INK,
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
    "A guide to the GPS movement data collected in Kaev Seima, Mondulkiri, Cambodia (2018 and 2019)."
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
# Load tracks and supporting tables
# --------------------------------------------------------------------------- #
tracks = load_tracks()
tests = load_tests()
visits = load_visits()
removals = load_removals()
file_inv = inventory()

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

id_stats = tracks.groupby(["year", "ID"], observed=True).agg(
    hours=("Duration_h", "sum"), rows=("ID", "size")
)
min_id_h = float(id_stats["hours"].min())
median_id_h = float(id_stats["hours"].median())
max_id_h = float(id_stats["hours"].max())
low_cov_ids = int(((id_stats["hours"] < 24) | (id_stats["rows"] < 500)).sum())
survey_ids_total = int(visits["ID"].nunique())
matched_survey_ids = int(
    len(
        (set(tracks.loc[tracks["year"] == "2018", "ID"]) & set(visits.loc[visits["Round"] == "Rainy", "ID"]))
        | (set(tracks.loc[tracks["year"] == "2019", "ID"]) & set(visits.loc[visits["Round"] == "Dry", "ID"]))
    )
)

# --------------------------------------------------------------------------- #
# About the dataset (top section)
# --------------------------------------------------------------------------- #
st.subheader("About the dataset")
st.markdown(
    "Researchers in **Kaev Seima district, Mondulkiri** gave GPS loggers to men aged **13 to 60** "
    "for about **two weeks** to record daily movement through fields, plantations, and forests."
)

st.markdown(
    f"""
    <table class="home-table">
      <thead>
        <tr>
          <th>Study year</th>
          <th>Season</th>
          <th>Dates</th>
          <th class="num">Enrolled</th>
          <th>With GPS tracks</th>
          <th class="num">Segments</th>
          <th class="num">Recorded time (h)</th>
          <th>Files</th>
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
          <td class="num">{hours_2018:,.0f}</td>
          <td>GPStracks2018.csv</td>
        </tr>
        <tr>
          <td><strong>2019</strong></td>
          <td>Dry</td>
          <td>Feb to Apr 2019</td>
          <td class="num">200</td>
          <td>{ids_2019} (G_II_001 to G_II_200)</td>
          <td class="num">{rows_2019:,}</td>
          <td class="num">{hours_2019:,.0f}</td>
          <td>GPStracks2019-part1.csv, part2.csv</td>
        </tr>
      </tbody>
    </table>
    """,
    unsafe_allow_html=True,
)

st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Released data files (connects all 6 CSVs to Objectives 1 to 4)
# --------------------------------------------------------------------------- #
st.subheader("Released data files")

content_labels = {
    "GPStracks2018.csv": "Participant GPS tracks",
    "GPStracks2019-part1.csv": "Participant GPS tracks",
    "GPStracks2019-part2.csv": "Participant GPS tracks",
    "GPS_tests_AllEnvironments.csv": "Device accuracy test",
    "Questionnaire_GPS_FollowUp_DeclaredRemovals.csv": "Survey: times device was taken off",
    "Questionnaire_GPS_FollowUp_Visits.csv": "Survey: places visited in 2 weeks",
}

inv_rows_html = []
for row in file_inv.to_dict(orient="records"):
    uid_val = row["unique IDs"]
    uid = (
        f"{int(uid_val):,}"
        if pd.notna(uid_val)
        else f"{tests['Device'].nunique()} devices"
    )
    size_mb = float(row["size (MB)"])
    size_txt = f"{size_mb:.1f} MB" if size_mb >= 0.1 else f"{size_mb * 1000:.1f} KB"
    inv_rows_html.append(
        "<tr>"
        f"<td><strong>{row['file']}</strong></td>"
        f"<td>{content_labels.get(row['file'], row['kind'].capitalize())}</td>"
        f'<td class="num">{int(row["rows"]):,}</td>'
        f'<td class="num">{int(row["columns"])}</td>'
        f'<td class="num">{uid}</td>'
        f'<td class="num">{size_txt}</td>'
        "</tr>"
    )

st.markdown(
    f"""
    <table class="home-table">
      <thead>
        <tr>
          <th>File</th>
          <th>What it contains</th>
          <th class="num">Rows</th>
          <th class="num">Columns</th>
          <th class="num">Tracked IDs</th>
          <th class="num">Size</th>
        </tr>
      </thead>
      <tbody>
        {"".join(inv_rows_html)}
      </tbody>
    </table>
    """,
    unsafe_allow_html=True,
)

st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Questionnaire and GPS track linkage (context for Objective 4)
# --------------------------------------------------------------------------- #
st.subheader("Questionnaire and GPS track linkage")

link_rows_html = []
tot_tracked = tot_asked = tot_both = tot_tr_only = tot_q_only = 0
for yr, rnd_label, rnd_key in [("2018", "2018 (Rainy)", "Rainy"), ("2019", "2019 (Dry)", "Dry")]:
    tr_ids = set(tracks.loc[tracks["year"] == yr, "ID"])
    q_ids = set(visits.loc[visits["Round"] == rnd_key, "ID"])
    both = len(tr_ids & q_ids)
    tr_only = len(tr_ids - q_ids)
    q_only = len(q_ids - tr_ids)
    tot_tracked += len(tr_ids)
    tot_asked += len(q_ids)
    tot_both += both
    tot_tr_only += tr_only
    tot_q_only += q_only
    link_rows_html.append(
        "<tr>"
        f"<td><strong>{rnd_label}</strong></td>"
        f'<td class="num">{len(tr_ids):,}</td>'
        f'<td class="num">{len(q_ids):,}</td>'
        f'<td class="num">{both:,}</td>'
        f'<td class="num">{tr_only:,}</td>'
        f'<td class="num">{q_only:,}</td>'
        "</tr>"
    )
link_rows_html.append(
    "<tr>"
    "<td><strong>Total</strong></td>"
    f'<td class="num"><strong>{tot_tracked:,}</strong></td>'
    f'<td class="num"><strong>{tot_asked:,}</strong></td>'
    f'<td class="num"><strong>{tot_both:,}</strong></td>'
    f'<td class="num"><strong>{tot_tr_only:,}</strong></td>'
    f'<td class="num"><strong>{tot_q_only:,}</strong></td>'
    "</tr>"
)

st.markdown(
    f"""
    <table class="home-table">
      <thead>
        <tr>
          <th>Study round</th>
          <th class="num">Has GPS tracks</th>
          <th class="num">Has survey</th>
          <th class="num">Has both</th>
          <th class="num">GPS only</th>
          <th class="num">Survey only</th>
        </tr>
      </thead>
      <tbody>
        {"".join(link_rows_html)}
      </tbody>
    </table>
    """,
    unsafe_allow_html=True,
)

st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Objectives
# --------------------------------------------------------------------------- #
st.subheader("Objectives")
st.markdown(
    """
- **Objective 1: Day and night mobility.** Compare how often, how long, how far, and how fast people moved during the day versus at night.
- **Objective 2: Land-use map.** Show where movement happened and compare shares across fields, built-up areas, plantations, and forest.
- **Objective 3: Participant profiles.** Compare individuals fairly by dividing distance by recorded time, so longer tracking does not inflate totals.
- **Objective 4: Data quality.** Check GPS accuracy across environments, missing time gaps in tracks, and follow-up survey answers.
"""
)

st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

context_items = [
    (
        "Movement segment (one row)",
        "One short interval between two GPS points, recording time, distance, speed, day or night, land use, and location. It is not a full trip or a single person.",
    ),
    (
        "Tracked ID",
        "An anonymous code for one participant in one year (G001 in 2018, G_II_001 in 2019). The 151 IDs in 2018 and 197 IDs in 2019 do not overlap.",
    ),
    (
        "Key measurements",
        "Duration (h), distance (km), and speed (km/h). Medians are shown beside totals so extreme values do not skew the picture.",
    ),
    (
        "Adjusting for tracking time",
        "Also called exposure normalization: dividing totals by recorded hours (for example, km per hour) so people tracked longer do not look more active.",
    ),
    (
        "GPS fix",
        "One single location reading recorded by a GPS device at a moment in time. Used in the static accuracy test to measure how far a reading lands from the true fixed spot.",
    ),
    (
        "Static GPS accuracy test",
        f"A separate test of {len(tests):,} readings from {tests['Device'].nunique()} devices placed at fixed spots in House, Forest, Plantation, and Open Space. Used in Objective 4 to measure GPS error (m).",
    ),
    (
        "Low coverage",
        "A tracked ID with under 24 recorded hours or under 500 segments. Flagged in Objective 3 to check if results change, never deleted.",
    ),
    (
        "Untracked period",
        "A gap longer than 5 minutes inside a track. It means no GPS signal was saved, not that the person stayed still (Objective 4).",
    ),
]
rows_html = "".join(
    f'<tr><td class="term-cell">{term}</td><td>{meaning}</td></tr>'
    for term, meaning in context_items
)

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

st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Overview information (4 equal-height boxes, single-line numbers)
# --------------------------------------------------------------------------- #
st.subheader("Overview information")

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

st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

d1, d2, d3, d4 = st.columns(4, gap="medium")
d1.markdown(
    _kpi_box("Median time per ID", f"{median_id_h:.0f} h"),
    unsafe_allow_html=True,
)
d2.markdown(
    _kpi_box("Low-coverage IDs", f"{low_cov_ids:,}"),
    unsafe_allow_html=True,
)
d3.markdown(
    _kpi_box("Static accuracy fixes", f"{len(tests):,}"),
    unsafe_allow_html=True,
)
d4.markdown(
    _kpi_box("Survey participants", f"{survey_ids_total:,}"),
    unsafe_allow_html=True,
)

st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Overview visualization (side-by-side aligned rows)
# --------------------------------------------------------------------------- #
st.subheader("Overview visualization")
chart_left, chart_right = st.columns([1, 1], gap="large")
with chart_left:
    st.altair_chart(_rows_by_year_chart(tracks), width="stretch")
with chart_right:
    st.altair_chart(_rows_by_file_chart(tracks), width="stretch")

st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Time of day and land-use breakdown (previews of Objectives 1 and 2)
# --------------------------------------------------------------------------- #
preview_left, preview_right = st.columns([1, 1], gap="large")
with preview_left:
    st.altair_chart(_segments_by_daynight_chart(tracks), width="stretch")
with preview_right:
    st.altair_chart(_segments_by_land_use_chart(tracks), width="stretch")

st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Recorded hours and static GPS test fixes (previews of Objectives 3 and 4)
# --------------------------------------------------------------------------- #
obj34_left, obj34_right = st.columns([1, 1], gap="large")
with obj34_left:
    st.altair_chart(_recorded_hours_by_id_chart(tracks), width="stretch")
with obj34_right:
    st.altair_chart(_test_fixes_by_env_chart(tests), width="stretch")
