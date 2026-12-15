"""Data access for the Footprints dashboard.

Loaders mirror the parsing conventions used in the project notebooks so the
dashboard and the notebooks always describe the same records:

- the three track files are concatenated and tagged with ``file``, ``year`` and
  ``row`` so every record can be traced back to its source;
- the positional-accuracy test file has spaces after its header commas and
  needs ``skipinitialspace`` plus header stripping.

The full datasets are not committed to git. When ``datasets/`` is absent the
app must say so clearly instead of crashing.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "datasets"

TRACK_FILES: dict[str, str] = {
    "GPStracks2018.csv": "2018",
    "GPStracks2019-part1.csv": "2019",
    "GPStracks2019-part2.csv": "2019",
}
TEST_FILE = "GPS_tests_AllEnvironments.csv"
REMOVALS_FILE = "Questionnaire_GPS_FollowUp_DeclaredRemovals.csv"
VISITS_FILE = "Questionnaire_GPS_FollowUp_Visits.csv"

REQUIRED_FILES = [*TRACK_FILES, TEST_FILE, REMOVALS_FILE, VISITS_FILE]

DATASET_DOWNLOAD_URL = (
    "https://cadtedu-my.sharepoint.com/:f:/g/personal/layhok_leng_student_cadt_edu_kh/"
    "IgBHhhzjpMe-S55oqXV6-EG1Aefc9EBQSCIcFq4OhGsyh3M?e=SBrHaa"
)


# --------------------------------------------------------------------------- #
# Availability
# --------------------------------------------------------------------------- #
def missing_files() -> list[str]:
    """Required files that are not present under ``datasets/``."""
    return [name for name in REQUIRED_FILES if not (DATA_DIR / name).exists()]


def datasets_available() -> bool:
    return not missing_files()


def file_status() -> pd.DataFrame:
    """One row per expected file with its availability and size on disk."""
    rows = []
    for name in REQUIRED_FILES:
        path = DATA_DIR / name
        size = path.stat().st_size / 1e6 if path.exists() else None
        rows.append({"file": name, "available": path.exists(), "size (MB)": size})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- #
# Loaders
# --------------------------------------------------------------------------- #
@st.cache_data(show_spinner=False)
def load_track_file(fname: str, year: str) -> pd.DataFrame:
    """One track file, tagged with its source file, year label and row index."""
    df = pd.read_csv(DATA_DIR / fname)
    df["file"] = fname
    df["year"] = year
    df["row"] = range(len(df))
    return df


@st.cache_data(show_spinner="Loading movement segments…")
def load_tracks() -> pd.DataFrame:
    """All movement-segment records from the three released track files."""
    cache_path = DATA_DIR / ".tracks_cache.parquet"
    source_paths = [DATA_DIR / fname for fname in TRACK_FILES]
    if cache_path.exists() and all(cache_path.stat().st_mtime >= p.stat().st_mtime for p in source_paths):
        return pd.read_parquet(cache_path)

    frames = [load_track_file(fname, year) for fname, year in TRACK_FILES.items()]
    df = pd.concat(frames, ignore_index=True)
    for col in ("DayNight", "LU", "file", "year"):
        if col in df.columns:
            df[col] = df[col].astype("category")
    df.to_parquet(cache_path, index=False)
    return df


@st.cache_data(show_spinner="Loading positional-accuracy tests…")
def load_tests() -> pd.DataFrame:
    """GPS positional-accuracy test fixes (header has spaces after commas)."""
    df = pd.read_csv(DATA_DIR / TEST_FILE, skipinitialspace=True)
    df.columns = [c.strip() for c in df.columns]
    return df


@st.cache_data(show_spinner=False)
def load_removals() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / REMOVALS_FILE)


@st.cache_data(show_spinner=False)
def load_visits() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / VISITS_FILE)


# --------------------------------------------------------------------------- #
# Guards and summaries
# --------------------------------------------------------------------------- #
def require_datasets() -> None:
    """Stop the page with setup instructions when datasets are missing."""
    missing = missing_files()
    if not missing:
        return

    st.error(
        "The `datasets/` folder is missing or incomplete, so this page cannot load data."
    )
    st.markdown(
        f"""
**One-time setup**

1. Create the folder: `mkdir datasets`
2. Download the dataset zip: [Google/SharePoint link]({DATASET_DOWNLOAD_URL})
3. Unzip it into `datasets/`:
   ```bash
   unzip <downloaded-file>.zip -d datasets
   ```
4. Refresh this page.

Missing file(s): {", ".join(f"`{name}`" for name in missing)}
"""
    )
    st.stop()


def inventory() -> pd.DataFrame:
    """File-level inventory: rows, columns, unique IDs and size."""
    rows = []
    for fname, year in TRACK_FILES.items():
        df = load_track_file(fname, year)
        rows.append(
            {
                "file": fname,
                "kind": "movement segments",
                "rows": len(df),
                "columns": df.shape[1] - 3,  # file/year/row are added by the loader
                "unique IDs": df["ID"].nunique(),
                "size (MB)": (DATA_DIR / fname).stat().st_size / 1e6,
            }
        )

    extra = [
        (TEST_FILE, "positional-accuracy fixes", load_tests, None),
        (REMOVALS_FILE, "declared removals", load_removals, "ID"),
        (VISITS_FILE, "questionnaire visits", load_visits, "ID"),
    ]
    for fname, kind, loader, id_col in extra:
        df = loader()
        rows.append(
            {
                "file": fname,
                "kind": kind,
                "rows": len(df),
                "columns": df.shape[1],
                "unique IDs": df[id_col].nunique() if id_col else None,
                "size (MB)": (DATA_DIR / fname).stat().st_size / 1e6,
            }
        )

    return pd.DataFrame(rows)
