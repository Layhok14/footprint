"""Aggregated Objective 4 data: positional accuracy, completeness and coverage.

Everything here mirrors ``notebooks/objective4.ipynb`` so the dashboard and
the notebook report the same numbers. Rules shared with the notebook:

- **Nothing is filtered.** No record and no test fix is dropped; quality
  problems are counted and flagged, never removed.
- **Recalculated vs published.** Functions in this module only compute from the
  released CSV files ("recalculated"). Numbers copied from the supplementary
  tables of Pepey et al. (2022) live in the ``PUBLISHED_*`` constants and are
  used only as a validation reference.
- **Privacy.** Only aggregates leave this module. No individual track
  coordinate is returned; the unclassified-land-use analysis uses distance
  bands, not positions.

The track files hold 2.6 million records, so the heavy work is done once in
``track_quality()`` and cached; pages only receive small summary tables.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from .data import DATA_DIR, TRACK_FILES, load_removals, load_tests, load_visits

EARTH_RADIUS_M = 6_371_008.8  # mean Earth radius
HOLE_HOURS = 5 / 60  # a "hole" = more than 5 minutes with no record inside a track

ENV_ORDER = ["Open Space", "House", "Forest", "Plantation"]
YEARS = ["2018", "2019"]
LU_ORDER = ["fields", "built-up areas", "plantations", "forest", "0"]
LU_LABEL = {"0": "unclassified (LU '0')"}
DURATION_EDGES = [0, 15 / 3600, 1 / 60, 5 / 60, 1, 25]
DURATION_LABELS = ["under 15 s", "15 s to 1 min", "1 to 5 min", "5 min to 1 h", "over 1 h"]
CENTRE_EDGES = [0, 2, 5, 10, 15, 100]
CENTRE_LABELS = ["0 to 2 km", "2 to 5 km", "5 to 10 km", "10 to 15 km", "over 15 km"]
VALUE_COLUMNS = ["N", "Start", "End", "ID", "Duration_h", "Length_km", "Speed_km_h",
                 "DayNight", "LU", "x__geo_", "y__geo_"]
ERROR_COLUMNS = ["mean (m)", "SD (m)", "% within 5 m", "% within 10 m", "% within 20 m"]

# --------------------------------------------------------------------------- #
# PUBLISHED reference values - Pepey et al. (2022), PLoS ONE 17(5): e0266460.
# Copied from the supplementary tables; never recomputed here.
# --------------------------------------------------------------------------- #
_ROWS = ["Forest", "House", "Open Space", "Plantation", "All"]
PUBLISHED_ACCURACY = pd.DataFrame(  # S2 Table
    [[11.9, 9.2, 22.4, 50.8, 88.2], [6.1, 3.1, 37.9, 89.0, 99.8], [5.6, 6.9, 51.1, 95.9, 99.4],
     [17.2, 13.3, 6.6, 31.1, 74.8], [10.3, 10.2, 28.8, 65.8, 90.3]], index=_ROWS, columns=ERROR_COLUMNS)
PUBLISHED_PRECISION = pd.DataFrame(  # S3 Table
    [[10.7, 8.5, 23.0, 59.1, 88.7], [5.9, 3.1, 37.2, 88.6, 99.9], [5.0, 7.0, 60.2, 94.6, 99.4],
     [15.4, 10.9, 9.3, 36.4, 77.5], [9.4, 8.9, 31.5, 68.9, 91.1]], index=_ROWS, columns=ERROR_COLUMNS)
PUBLISHED_POINTS = pd.DataFrame(  # S1 Table: rainy season = 2018 file, dry season = 2019 files
    {"season": {"2018": "Rainy", "2019": "Dry"},
     "logged": {"2018": 1_280_050, "2019": 3_103_532},
     "analysed": {"2018": 1_044_335, "2019": 1_582_083}})
PUBLISHED_TRACKS = {"2018": 249, "2019": 360}  # S4 Table: optimal + suboptimal tracks
PUBLISHED_OPTIMAL_TRACKS = {"2018": 164, "2019": 229}  # S4 Table: tracks classed "optimal"


def haversine_m(lon1, lat1, lon2, lat2):
    """Great-circle distance in metres between points given in decimal degrees."""
    lon1, lat1, lon2, lat2 = map(np.radians, (lon1, lat1, lon2, lat2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_M * np.arcsin(np.sqrt(a))


def _error_summary(values: pd.Series) -> pd.Series:
    return pd.Series({
        "fixes": len(values),
        "mean (m)": values.mean(),
        "SD (m)": values.std(),
        "median (m)": values.median(),
        "95th pct (m)": values.quantile(0.95),
        "max (m)": values.max(),
        "% within 5 m": (values <= 5).mean() * 100,
        "% within 10 m": (values <= 10).mean() * 100,
        "% within 20 m": (values <= 20).mean() * 100,
    })


# --------------------------------------------------------------------------- #
# Part A - positional accuracy test
# --------------------------------------------------------------------------- #
@st.cache_data(show_spinner="Recalculating positional accuracy…")
def accuracy_data() -> dict:
    """Recalculated accuracy and precision of the stationary GPS test, by environment."""
    tests = load_tests().copy()
    tests["accuracy_m"] = haversine_m(tests["Longitude"], tests["Latitude"],
                                      tests["Longitude_ref"], tests["Latitude_ref"])
    tests["precision_m"] = haversine_m(tests["Longitude"], tests["Latitude"],
                                       tests["Longitude_centroid"], tests["Latitude_centroid"])
    # East / north offsets from the reference point (local flat-earth approximation).
    tests["east_m"] = (np.radians(tests["Longitude"] - tests["Longitude_ref"]) * EARTH_RADIUS_M
                       * np.cos(np.radians(tests["Latitude_ref"])))
    tests["north_m"] = np.radians(tests["Latitude"] - tests["Latitude_ref"]) * EARTH_RADIUS_M
    flat_gap = float((np.hypot(tests["east_m"], tests["north_m"]) - tests["accuracy_m"]).abs().max())

    def by_environment(column: str) -> pd.DataFrame:
        out = tests.groupby("Environment")[column].apply(_error_summary).unstack().reindex(ENV_ORDER)
        out.loc["All"] = _error_summary(tests[column])
        out["fixes"] = out["fixes"].astype(int)
        return out.rename_axis("Environment")

    summary = {"Accuracy": by_environment("accuracy_m"), "Precision": by_environment("precision_m")}

    structure = tests.groupby("Environment").agg(
        code=("EnvironmentCode", "first"), fixes=("N", "size"), devices=("Device", "nunique"),
        reference_points=("Longitude_ref", "nunique"), centroid_points=("Longitude_centroid", "nunique"),
    ).reindex(ENV_ORDER).reset_index()

    device = tests.groupby(["Environment", "Device"]).agg(
        fixes=("N", "size"), accuracy_mean_m=("accuracy_m", "mean"), precision_mean_m=("precision_m", "mean"),
    ).reset_index()
    device["Device"] = device["Device"].astype(str)

    # Share of fixes within each distance (empirical cumulative distribution), on a 0.5 m grid.
    grid = np.arange(0, 60.5, 0.5)
    ecdf_rows = []
    for measure, column in (("Accuracy", "accuracy_m"), ("Precision", "precision_m")):
        for env in ENV_ORDER:
            values = np.sort(tests.loc[tests["Environment"] == env, column].to_numpy())
            share = np.searchsorted(values, grid, side="right") / len(values) * 100
            ecdf_rows.append(pd.DataFrame({"measure": measure, "Environment": env, "distance_m": grid,
                                           "share_pct": share}))
    ecdf = pd.concat(ecdf_rows, ignore_index=True)

    # A fixed random sample of fixes for the scatter panels (all fixes are used in every statistic).
    sample = pd.concat([
        tests.loc[tests["Environment"] == env, ["Environment", "east_m", "north_m", "accuracy_m"]]
        .sample(n=min(1500, int((tests["Environment"] == env).sum())), random_state=0)
        for env in ENV_ORDER], ignore_index=True)

    stamps = pd.to_datetime(tests["Date"] + " " + tests["Time"], format="%d/%m/%Y %H:%M:%S")
    step = (tests.assign(stamp=stamps).sort_values(["Environment", "Device", "stamp"])
            .groupby(["Environment", "Device"])["stamp"].diff().dt.total_seconds())
    facts = {
        "fixes": len(tests),
        "missing_values": int(tests.isna().sum().sum()),
        "lon_range": (float(tests["Longitude"].min()), float(tests["Longitude"].max())),
        "lat_range": (float(tests["Latitude"].min()), float(tests["Latitude"].max())),
        "first_date": stamps.dt.date.min(), "last_date": stamps.dt.date.max(),
        "median_step_s": float(step.median()),
        "flat_vs_haversine_m": flat_gap,
        "max_error_m": float(tests["accuracy_m"].max()),
        "device_tests": len(device),
    }
    return {"summary": summary, "structure": structure, "device": device, "ecdf": ecdf,
            "sample": sample, "facts": facts}


def compare_with_published(recalculated: pd.DataFrame, measure: str) -> pd.DataFrame:
    """Long table: recalculated, published and their difference, per environment and statistic."""
    published = PUBLISHED_ACCURACY if measure == "Accuracy" else PUBLISHED_PRECISION
    order = [*ENV_ORDER, "All"]
    ours = recalculated.loc[order, ERROR_COLUMNS].round(1)
    theirs = published.loc[order, ERROR_COLUMNS]
    table = pd.concat({"Recalculated": ours, "Published": theirs, "Difference": (ours - theirs).round(1)}, axis=1)
    return table.swaplevel(axis=1).sort_index(axis=1, level=0, sort_remaining=False)[ERROR_COLUMNS]


# --------------------------------------------------------------------------- #
# Parts B to D - the movement-segment files
# --------------------------------------------------------------------------- #
def _read_tracks() -> pd.DataFrame:
    frames = []
    for fname, year in TRACK_FILES.items():
        frame = pd.read_csv(DATA_DIR / fname, dtype={"ID": "string", "DayNight": "string", "LU": "string"})
        frame["file"], frame["year"] = fname, year
        frame["row"] = np.arange(len(frame))
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)  # original file order is kept


def _shares(gps: pd.DataFrame, column: str, order: list[str]) -> pd.DataFrame:
    """Records and recorded hours per category and year (long format)."""
    out = (gps.groupby(["year", column], observed=False)
           .agg(records=("row", "size"), hours=("Duration_h", "sum")).reset_index()
           .rename(columns={column: "category"}))
    out["category"] = pd.Categorical(out["category"].astype(str), order, ordered=True)
    return out.sort_values(["year", "category"]).reset_index(drop=True)


@st.cache_data(show_spinner="Checking 2.6 million movement-segment records (first load takes about 20 seconds)…")
def track_quality() -> dict:
    """Every completeness and coverage aggregate of the three track files, computed once."""
    gps = _read_tracks()
    n_loaded = len(gps)

    # ---- B1: missing values and internal consistency ------------------------ #
    columns = pd.DataFrame({
        "column": VALUE_COLUMNS,
        "type": [str(gps[c].dtype) for c in VALUE_COLUMNS],
        "missing": [int(gps[c].isna().sum()) for c in VALUE_COLUMNS],
    })
    columns["missing %"] = columns["missing"] / n_loaded * 100
    duplicates = int(gps.duplicated(["ID", "Start", "End", "Duration_h", "Length_km", "Speed_km_h",
                                     "x__geo_", "y__geo_"]).sum())
    with np.errstate(divide="ignore", invalid="ignore"):
        speed_gap = (gps["Length_km"] / gps["Duration_h"] - gps["Speed_km_h"]).abs().max()
    checks = {
        "records": n_loaded,
        "duplicates": duplicates,
        "end_before_start": int((gps["End"] <= gps["Start"]).sum()),
        "negative_measures": int((gps[["Duration_h", "Length_km", "Speed_km_h"]] < 0).any(axis=1).sum()),
        "duration_gap_h": float(((gps["End"] - gps["Start"]) * 24 - gps["Duration_h"]).abs().max()),
        "speed_gap_kmh": float(speed_gap),
        "zero_length": int((gps["Length_km"] == 0).sum()),
        "median_length_m": float(gps["Length_km"].median() * 1000),
        "max_speed_kmh": float(gps["Speed_km_h"].max()),
        "outside_region": int((~gps["x__geo_"].between(106, 108) | ~gps["y__geo_"].between(11.5, 13)).sum()),
        "lon_range": (float(gps["x__geo_"].min()), float(gps["x__geo_"].max())),
        "lat_range": (float(gps["y__geo_"].min()), float(gps["y__geo_"].max())),
        "over_5min": int((gps["Duration_h"] > HOLE_HOURS).sum()),
        "max_start_days": float(gps["Start"].max()),
    }
    files = gps.groupby(["file", "year"], sort=False).agg(records=("row", "size"), ids=("ID", "nunique")).reset_index()

    # ---- B2: how time is encoded -------------------------------------------- #
    gps["hour"] = np.floor((gps["Start"] % 1) * 24).astype(int)
    hourly = gps.groupby(["year", "hour", "DayNight"]).size().rename("records").reset_index()

    # ---- B3: unclassified land use ------------------------------------------ #
    gps["km_from_centre"] = haversine_m(gps["x__geo_"], gps["y__geo_"],
                                        gps["x__geo_"].median(), gps["y__geo_"].median()) / 1000
    gps["centre_band"] = pd.cut(gps["km_from_centre"], CENTRE_EDGES, labels=CENTRE_LABELS, include_lowest=True)
    unclassified = gps["LU"] == "0"
    centre = (gps.assign(group=np.where(unclassified, "Unclassified (LU '0')", "All records"))
              .groupby(["year", "group", "centre_band"], observed=False).size().rename("records").reset_index())
    all_rows = gps.groupby(["year", "centre_band"], observed=False).size().rename("records").reset_index()
    centre = pd.concat([centre[centre["group"] != "All records"], all_rows.assign(group="All records")],
                       ignore_index=True)
    un = gps[unclassified]
    unclassified_facts = {
        "ids_with": {y: int(un.loc[un["year"] == y, "ID"].nunique()) for y in YEARS},
        "median_km": float(un["km_from_centre"].median()),
        "median_km_all": float(gps["km_from_centre"].median()),
        "min_km": float(un["km_from_centre"].min()),
        "top5_share": float(un["ID"].value_counts().head(5).sum() / len(un) * 100) if len(un) else 0.0,
    }

    # ---- B4: tracks inside a participant ID (clock resets) ------------------- #
    contiguous = int(gps["ID"].ne(gps["ID"].shift()).fillna(True).sum()) == int(gps["ID"].nunique())
    prev_end = gps.groupby("ID")["End"].shift()
    gps["clock_reset"] = gps["Start"] < prev_end  # time went backwards: a new tracking period
    gps["track"] = gps.groupby("ID")["clock_reset"].cumsum() + 1
    gps["track_id"] = gps["ID"] + "#" + gps["track"].astype(str)

    # ---- B5: tracking coverage ------------------------------------------------ #
    gps["gap_before_h"] = (gps["Start"] - gps.groupby("track_id")["End"].shift()) * 24
    track = gps.groupby(["year", "ID", "track_id"]).agg(
        records=("row", "size"), first_start=("Start", "min"), last_end=("End", "max"),
        recorded_h=("Duration_h", "sum"), length_km=("Length_km", "sum")).reset_index()
    track["span_days"] = track["last_end"] - track["first_start"]
    track["recorded_days"] = track["recorded_h"] / 24
    track["coverage_pct"] = track["recorded_days"] / track["span_days"] * 100

    positive = gps["gap_before_h"] > 0
    is_hole = gps["gap_before_h"] > HOLE_HOURS
    holes = gps.loc[is_hole, ["year", "ID", "track_id", "Start", "gap_before_h"]].rename(
        columns={"Start": "resume_day", "gap_before_h": "hole_h"}).reset_index(drop=True)
    track = track.merge(holes.groupby("track_id").agg(holes=("hole_h", "size"), hole_h=("hole_h", "sum")),
                        on="track_id", how="left").fillna({"holes": 0, "hole_h": 0.0})
    track["holes"] = track["holes"].astype(int)
    gap_totals = gps.assign(positive=positive, tiny=positive & ~is_hole).groupby("year").agg(
        unrecorded_h=("gap_before_h", lambda s: float(s[s > 0].sum())),
        tiny_gaps=("tiny", "sum"), recorded_h=("Duration_h", "sum")).reset_index()

    # Continuous recorded blocks of each track: a new block starts after every gap.
    gps["block"] = (gps["gap_before_h"].fillna(1) > 0).groupby(gps["track_id"]).cumsum()
    blocks = gps.groupby(["year", "ID", "track_id", "block"]).agg(
        start=("Start", "min"), end=("End", "max")).reset_index()

    person = gps.groupby(["year", "ID"]).agg(
        records=("row", "size"), recorded_h=("Duration_h", "sum"), length_km=("Length_km", "sum"),
        tracks=("track", "max"), unclassified=("LU", lambda s: int((s == "0").sum())),
        unrecorded_h=("gap_before_h", lambda s: float(s[s > 0].sum())),
        holes=("gap_before_h", lambda s: int((s > HOLE_HOURS).sum()))).reset_index()
    person["recorded_days"] = person["recorded_h"] / 24
    span = track.groupby("ID")["span_days"].sum().rename("span_days")
    person = person.merge(span, on="ID")
    person["coverage_pct"] = person["recorded_days"] / person["span_days"] * 100

    # ---- B6: records vs recorded time ----------------------------------------- #
    gps["duration_class"] = pd.cut(gps["Duration_h"], DURATION_EDGES, labels=DURATION_LABELS)
    shares = {
        "Length of the record": _shares(gps, "duration_class", DURATION_LABELS),
        "Day / night": _shares(gps, "DayNight", ["Day", "Night"]),
        "Land use": _shares(gps, "LU", LU_ORDER),
    }
    long_median_m = float(gps.loc[gps["Duration_h"] > HOLE_HOURS, "Length_km"].median() * 1000)

    return {
        "columns": columns, "checks": checks, "files": files, "hourly": hourly, "centre": centre,
        "unclassified_facts": unclassified_facts, "contiguous": contiguous, "track": track,
        "holes": holes, "gap_totals": gap_totals, "blocks": blocks, "person": person,
        "shares": shares, "long_median_m": long_median_m,
        "ids": {y: sorted(gps.loc[gps["year"] == y, "ID"].unique().tolist()) for y in YEARS},
    }


# --------------------------------------------------------------------------- #
# Part C - questionnaire follow-up and declared removals
# --------------------------------------------------------------------------- #
QUESTION_LABELS = {
    "VisitForest_2weeks": "Forest",
    "VisitNearbyForest_2weeks": "Nearby forest",
    "VisitDeepForest_2weeks": "Deep forest",
    "VisitPlantations_2weeks": "Plantations",
    "VisitRubber_2weeks": "Rubber plantation",
    "VisitCashew_2weeks": "Cashew plantation",
    "VisitFields_2weeks": "Fields",
    "VisitCassava_2weeks": "Cassava field",
    "VisitRice_2weeks": "Rice field",
    "VisitBanana_2weeks": "Banana plantation",
    "VisitCorn_2weeks": "Corn field",
}


@st.cache_data(show_spinner=False)
def questionnaire_data(years: tuple[str, ...] = tuple(YEARS)) -> dict:
    """Linkage, missing answers and declared removals; needs ``track_quality()`` for the track IDs."""
    tq = track_quality()
    years = tuple(years)
    visits, removals = load_visits().copy(), load_removals().copy()
    round_of_year = {"2018": "Rainy", "2019": "Dry"}  # validated by the ID series and by the S1 counts
    rounds_in_scope = [round_of_year[year] for year in years]
    visits_scope = visits[visits["Round"].isin(rounds_in_scope)]

    link_rows = []
    for year in years:
        tracked = set(tq["ids"][year])
        asked = set(visits.loc[visits["Round"] == round_of_year[year], "ID"])
        link_rows.append({"Study period": f"{year} ({round_of_year[year].lower()} round)",
                          "IDs with tracks": len(tracked), "IDs with a questionnaire row": len(asked),
                          "IDs with both": len(tracked & asked),
                          "Tracks but no questionnaire row": len(tracked - asked),
                          "Questionnaire row but no tracks": len(asked - tracked)})
    link = pd.DataFrame(link_rows)

    questions = [c for c in visits.columns if c.startswith("Visit")]
    missing = visits_scope.groupby("Round")[questions].agg(lambda s: s.isna().mean() * 100).T
    missing.index = missing.index.map(QUESTION_LABELS)
    missing = missing.rename_axis("question").reset_index().melt("question", var_name="Round", value_name="missing_pct")
    rounds = visits_scope["Round"].value_counts().to_dict()

    odd = visits_scope[(visits_scope["Round"] == "Rainy") & (visits_scope["RoundNb"] != 1)]
    series = pd.crosstab(visits["ID"].str.startswith("G_II_").map({True: "G_II_… IDs", False: "G… IDs"}),
                         visits["Round"]).rename_axis("ID series").reset_index()

    removals["declared_h"] = (removals["Removals"] * removals["Avg_removal_length_min"]).fillna(0) / 60
    id_year = (visits[["ID", "Round"]].drop_duplicates().set_index("ID")["Round"]
               .map({"Rainy": "2018", "Dry": "2019"}))
    removals_scope = removals[removals["ID"].map(id_year).isin(years)].copy()
    both = removals_scope.merge(tq["person"][["ID", "year", "unrecorded_h"]], on="ID", how="inner")
    both = both[both["year"].isin(years)].copy()
    both["group"] = np.where(both["Removals"] > 0, "Declared a removal", "Declared none")
    declared = removals_scope.loc[removals_scope["Removals"] > 0, "declared_h"]
    removal_facts = {
        "participants": len(removals_scope), "with_removal": int((removals_scope["Removals"] > 0).sum()),
        "median_declared_h": float(declared.median()), "max_declared_h": float(declared.max()),
        "counts": removals_scope["Removals"].value_counts().sort_index().to_dict(),
        "none_over_24h": int(((both["Removals"] == 0) & (both["unrecorded_h"] > 24)).sum()),
        "none_total": int((both["Removals"] == 0).sum()),
    }
    return {"link": link, "missing": missing, "rounds": rounds, "odd_roundnb": len(odd), "series": series,
            "removals": both, "removal_facts": removal_facts,
            "same_ids": set(removals["ID"]) == set(visits["ID"])}
