"""Aggregated Objective 2 data for the interactive land-use dashboard.

Design rules shared with ``src/objective2.ipynb``:

- Colour follows the land-use category, never its rank. The four land-use hues
  were checked with the dataviz palette validator (light mode, all pairs, as a
  map needs): worst colour-blind separation dE 8.3, worst normal-vision dE 21.8.
  Yellow sits below 3:1 contrast on white, so every chart also carries direct
  labels or a table view. Unclassified and missing labels use neutral greys
  because they mean "no land-use information", not another category.
- The main measure is recorded time (``Duration_h``), matching the
  "proportion of time spent" measure in Pepey et al. (2022). Segment counts and
  distance are shown beside it, never instead of it.
- Map cells are only published when at least ``MIN_PARTICIPANTS`` distinct
  participants contributed to them, so no cell describes one person's places.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from .data import DATA_DIR, TRACK_FILES

CELL_DEGREES = 0.005  # about 0.55 km x 0.54 km at 12 degrees N
MIN_PARTICIPANTS = 5  # privacy floor for any published map cell
ALL_LAND_USES = "All land uses"

LAND_USE_ORDER = ["built-up areas", "fields", "forest", "plantations", "Unclassified (0)", "Missing LU"]
COLORS = {
    "built-up areas": "#ec4647",  # red    - settlements
    "fields": "#f2a600",          # yellow - agriculture
    "forest": "#008a17",          # green  - forest
    "plantations": "#257de0",     # blue   - plantations
    "Unclassified (0)": "#8a8a8a",  # neutral grey - no land-use label
    "Missing LU": "#c4c4c4",        # light grey   - blank label
}
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e6e6e6"

MEASURES = {
    "hours": "Recorded time",
    "records": "Segment records",
    "km": "Recorded distance",
}
COLUMNS = ["ID", "DayNight", "LU", "x__geo_", "y__geo_", "Duration_h", "Length_km"]


@st.cache_resource(show_spinner="Loading movement segments…")
def load_records() -> pd.DataFrame:
    """Read the needed fields once; callers must treat the shared frame as read-only."""
    frames = []
    for filename, period in TRACK_FILES.items():
        frame = pd.read_csv(DATA_DIR / filename, usecols=COLUMNS)
        frame["period"] = period
        frames.append(frame)
    records = pd.concat(frames, ignore_index=True)

    labels = records["LU"].astype("string").str.strip().fillna("")
    labels = labels.replace({"": "Missing LU", "0": "Unclassified (0)"})
    records["land_use"] = pd.Categorical(labels, categories=_ordered(labels.unique()))
    day_night = records["DayNight"].astype("string").str.strip().fillna("").replace({"": "Missing"})
    records["day_night"] = day_night.astype("category")
    records["period"] = records["period"].astype("category")
    # IDs are only unique within a study period: 2018 and 2019 IDs are never linked.
    records["participant"] = (records["period"].astype(str) + ":" + records["ID"].astype(str)).astype("category")

    lon = pd.to_numeric(records["x__geo_"], errors="coerce")
    lat = pd.to_numeric(records["y__geo_"], errors="coerce")
    records["map_eligible"] = (np.isfinite(lon) & lon.between(-180, 180)
                               & np.isfinite(lat) & lat.between(-90, 90))
    records["lon_bin"] = np.floor(lon.where(records["map_eligible"], 0) / CELL_DEGREES).astype(np.int32)
    records["lat_bin"] = np.floor(lat.where(records["map_eligible"], 0) / CELL_DEGREES).astype(np.int32)
    for column in ("Duration_h", "Length_km"):
        metric = pd.to_numeric(records[column], errors="coerce")
        records[column] = metric.where(np.isfinite(metric) & metric.ge(0))
    return records.drop(columns=["ID", "LU", "DayNight", "x__geo_", "y__geo_"])


def _ordered(labels) -> list[str]:
    known = [label for label in LAND_USE_ORDER if label in set(labels)]
    return known + sorted(set(labels) - set(LAND_USE_ORDER))


def color_of(label: str) -> str:
    return COLORS.get(label, COLORS["Missing LU"])


def select(periods: tuple[str, ...], day_night: tuple[str, ...]) -> pd.DataFrame:
    records = load_records()
    mask = records["period"].isin(periods) & records["day_night"].isin(day_night)
    return records.loc[mask]


@st.cache_data(show_spinner=False)
def land_use_shares(periods: tuple[str, ...], day_night: tuple[str, ...]) -> pd.DataFrame:
    """One row per land use: totals and percentage shares of time, records and distance."""
    selected = select(periods, day_night)
    summary = selected.groupby("land_use", observed=True).agg(
        records=("land_use", "size"),
        hours=("Duration_h", "sum"),
        km=("Length_km", "sum"),
        participants=("participant", "nunique"),
    )
    for measure in MEASURES:
        summary[f"{measure}_pct"] = summary[measure] / summary[measure].sum() * 100
    return summary.reset_index().assign(land_use=lambda d: d["land_use"].astype(str))


def shares_long(summary: pd.DataFrame) -> pd.DataFrame:
    """Long format for the side-by-side share chart."""
    rows = []
    for measure, title in MEASURES.items():
        part = summary[["land_use", measure, f"{measure}_pct"]].rename(
            columns={measure: "total", f"{measure}_pct": "share_pct"})
        rows.append(part.assign(measure=title))
    return pd.concat(rows, ignore_index=True)


@st.cache_data(show_spinner=False)
def participant_shares(periods: tuple[str, ...], day_night: tuple[str, ...], min_hours: float) -> pd.DataFrame:
    """Each participant's share of their own recorded time in each land use."""
    selected = select(periods, day_night)
    hours = selected.pivot_table(index="participant", columns="land_use", values="Duration_h",
                                 aggfunc="sum", observed=True, fill_value=0)
    total = hours.sum(axis=1)
    hours = hours.loc[(total >= min_hours) & (total > 0)]
    shares = hours.div(hours.sum(axis=1), axis=0) * 100
    shares.columns = shares.columns.astype(str)
    hours.columns = hours.columns.astype(str)
    long = shares.reset_index().melt(id_vars="participant", var_name="land_use", value_name="share_pct")
    hour_long = hours.reset_index().melt(id_vars="participant", var_name="land_use", value_name="recorded_hours")
    return long.merge(hour_long, on=["participant", "land_use"]).assign(
        participant=lambda d: d["participant"].astype(str))


@st.cache_data(show_spinner=False)
def composition(periods: tuple[str, ...], day_night: tuple[str, ...]) -> pd.DataFrame:
    """Share of recorded time by land use within each study period x day/night group."""
    selected = select(periods, day_night)
    table = selected.groupby(["period", "day_night", "land_use"], observed=True)["Duration_h"].sum().rename("hours").reset_index()
    table["group"] = table["period"].astype(str) + " · " + table["day_night"].astype(str)
    table["share_pct"] = table["hours"] / table.groupby("group")["hours"].transform("sum") * 100
    table["land_use"] = table["land_use"].astype(str)
    table["stack_order"] = table["land_use"].map({label: i for i, label in enumerate(LAND_USE_ORDER)})
    return table


@st.cache_data(show_spinner=False)
def map_cells(periods: tuple[str, ...], day_night: tuple[str, ...], focus: str, min_participants: int) -> tuple[pd.DataFrame, dict]:
    """Grid cells for the map plus a record of what the privacy floor removed.

    ``focus == ALL_LAND_USES`` colours each cell by the land use with the most
    recorded time in it; otherwise only that land use's records are counted.
    """
    min_participants = max(int(min_participants), MIN_PARTICIPANTS)
    selected = select(periods, day_night)
    eligible = selected.loc[selected["map_eligible"]]
    if focus != ALL_LAND_USES:
        eligible = eligible.loc[eligible["land_use"] == focus]
    stats = {"eligible_records": len(eligible), "excluded_coordinates": int((~selected["map_eligible"]).sum())}
    if eligible.empty:
        return pd.DataFrame(), stats | {"cells": 0, "hidden_cells": 0, "hidden_hours": 0.0, "shown_hours": 0.0}

    keys = ["lon_bin", "lat_bin"]
    cells = eligible.groupby(keys).agg(
        hours=("Duration_h", "sum"),
        records=("Duration_h", "size"),
        participants=("participant", "nunique"),
    )
    by_land_use = eligible.pivot_table(index=keys, columns="land_use", values="Duration_h",
                                       aggfunc="sum", observed=True, fill_value=0)
    by_land_use.columns = by_land_use.columns.astype(str)
    shares = by_land_use.div(by_land_use.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
    cells["land_use"] = by_land_use.idxmax(axis=1)
    cells["dominant_pct"] = shares.max(axis=1) * 100
    cells["breakdown"] = [
        " · ".join(f"{label} {share:.0%}" for label, share in row.sort_values(ascending=False).items() if share >= 0.005)
        for _, row in shares.iterrows()
    ]

    visible = cells["participants"] >= min_participants
    stats |= {
        "cells": int(visible.sum()),
        "hidden_cells": int((~visible).sum()),
        "hidden_hours": float(cells.loc[~visible, "hours"].sum()),
        "shown_hours": float(cells.loc[visible, "hours"].sum()),
    }
    cells = cells.loc[visible].reset_index()
    if cells.empty:
        return cells, stats

    cells["longitude"] = (cells["lon_bin"] + 0.5) * CELL_DEGREES
    cells["latitude"] = (cells["lat_bin"] + 0.5) * CELL_DEGREES
    # Circle area grows with sqrt(hours) (radius with the fourth root): a few village cells hold
    # thousands of hours and would otherwise shrink every other cell to a dot.
    # The largest circle stays inside its ~550 m cell.
    cells["radius_m"] = 30 + 240 * (cells["hours"] / cells["hours"].max()) ** 0.25
    cells["color"] = cells["land_use"].map(lambda label: _rgba(color_of(label), 215))
    cells["hours_label"] = cells["hours"].map(lambda v: f"{v:,.1f}")
    cells["records_label"] = cells["records"].map(lambda v: f"{v:,}")
    cells["dominant_label"] = cells["dominant_pct"].map(lambda v: f"{v:.0f}%")
    return cells.drop(columns=keys), stats


def _rgba(color: str, alpha: int) -> list[int]:
    return [int(color[index:index + 2], 16) for index in (1, 3, 5)] + [alpha]
