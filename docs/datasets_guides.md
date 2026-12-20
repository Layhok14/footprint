# Dataset guide

This guide maps the datasets in `datasets/` to the four project objectives. The project is descriptive and exploratory: it describes recorded movement and data quality without estimating disease risk. All outputs should be reproducible from the documented notebooks in `notebooks/` and reflected consistently in `dashboard/`.

**Unit of analysis:** each row in the GPS track files is one processed movement segment, not a person, a full trip, or a raw GPS point. Mapped coordinates represent processed track records rather than unique destinations or complete travel routes.

**Tracked ID note:** 2018 contains 151 tracked IDs (`G001` to `G160`) and 2019 contains 197 tracked IDs (`G_II_001` to `G_II_200`). There is no overlap, and IDs across years must not be assumed to identify the same individual.

## Objective 1: Day and night mobility

- **Notebook:** `notebooks/objective1.ipynb`
- **Dashboard page:** `dashboard/app_pages/1_Day_Night_Mobility.py`
- **Files:** `GPStracks2018.csv`, `GPStracks2019-part1.csv`, `GPStracks2019-part2.csv` (and `gps_2018_sample.csv` for quick checks)

| Field | Role |
|---|---|
| `Start`, `End` | Fraction-of-day timestamps for each segment. Avoid unsupported calendar-time claims (hourly, daily, weekday cycles) unless timestamps are verified. |
| `DayNight` | Groups records into `Day` and `Night` for comparison. |
| `Duration_h` | Segment duration (`h`). |
| `Length_km` | Segment distance (`km`). |
| `Speed_km_h` | Average segment speed (`km/h`). |
| `ID` | Tracked ID within a study year (do not link across 2018 and 2019). |

**Acceptance criteria:** clearly labeled comparisons of segment counts and movement measures (`Duration (h)`, `Distance (km)`, `Speed (km/h)`) by `DayNight`; state the unit of analysis explicitly; avoid unsupported calendar-time claims.

## Objective 2: Land-use and spatial distribution

- **Notebook:** `notebooks/objective2.ipynb`
- **Dashboard page:** `dashboard/app_pages/2_Land_Use_Map.py`
- **Files:** `GPStracks2018.csv`, `GPStracks2019-part1.csv`, `GPStracks2019-part2.csv`

| Field | Role |
|---|---|
| `x__geo_`, `y__geo_` | Longitude and latitude coordinates for map display (CRS, extent, legend, and land-use colors documented). |
| `LU` | Land-use category: `built-up areas`, `fields`, `plantations`, `forest`, and `0` (unclassified). |
| `Duration_h`, `Length_km` | Used alongside segment counts to compare shares across land-use categories. |

**Acceptance criteria:** map with documented CRS, extent, legend, and privacy threshold (cells with fewer than 5 contributing tracked IDs hidden); summary charts by land-use category; document coordinate validation and filtering rules; note that coordinates are processed track records, not unique destinations.

## Objective 3: Participant profiles

- **Notebook:** `notebooks/objective3.ipynb`
- **Dashboard page:** `dashboard/app_pages/3_Participants.py`
- **Files:** `GPStracks2018.csv`, `GPStracks2019-part1.csv`, `GPStracks2019-part2.csv`

| Field | Role |
|---|---|
| `ID` | Tracked ID for per-participant distributions (kept separate by study year). |
| `Speed_km_h` | Robust participant summaries (such as median speed). |
| `Length_km` | Total recorded distance (`km`) per tracked ID. |
| `Duration_h` | Total recorded duration (`h`) per tracked ID. |
| `N` | Sequential row identifier / record count per tracked ID. |

**Acceptance criteria:** participant-level distributions alongside record-level summaries so high-record IDs do not dominate; show how unequal tracking coverage affects cross-participant comparisons; avoid ranking tracked IDs without an explicit exposure-time denominator.

## Objective 4: Data quality and completeness

- **Notebook:** `notebooks/objective4.ipynb`
- **Dashboard page:** `dashboard/app_pages/4_Data_Quality.py`
- **Files:** `GPS_tests_AllEnvironments.csv`, `Questionnaire_GPS_FollowUp_DeclaredRemovals.csv`, `Questionnaire_GPS_FollowUp_Visits.csv`, and `docs/pone.0266460.pdf` (Table 3)

| Source and fields | Role |
|---|---|
| `GPS_tests_AllEnvironments.csv`: `Environment`, `Longitude`, `Latitude`, `Longitude_ref`, `Latitude_ref`, `Longitude_centroid`, `Latitude_centroid` | Positional accuracy and precision comparison across environments (`Forest`, `House`, `Open Space`, `Plantation`) using verified distance calculations (`m`). |
| `Questionnaire_GPS_FollowUp_DeclaredRemovals.csv`: `ID`, `Removals`, `Avg_removal_length_min` | Summary of declared device removals and average removal length (`min`). |
| `Questionnaire_GPS_FollowUp_Visits.csv`: `ID`, `Round`, `RoundNb`, `Visit*_2weeks` | Summary of self-reported land-use visits over the previous two weeks. |
| `pone.0266460.pdf` (Table 3) | Counts and shares of missing GPS tracks by cause. |

**Acceptance criteria:** environment-level GPS positional accuracy comparison; concise data-quality summary covering missingness, unclassified rows (`LU = 0`), and coverage limits; clearly distinguish project recalculations from published values in Pepey et al. (2022); reconcile filtered versus unfiltered counts and document every exclusion rule.

## Appendix usage: markdown versus docx

The published supplementary files from Pepey et al. (2022) are stored in `datasets/appendix/` in two formats. Treat both as read-only references.

- **Markdown (`datasets/appendix/markdown/`):** Use for quick reading in an editor, terminal, or GitHub, and for reviewing S1 to S7 tables.
- **DOCX (`datasets/appendix/docx/`):** Use as the authoritative source when verifying values, footnotes, and formatting against the published paper, or when reading S8 (cover letter / response letter).

Rule of thumb: read in markdown, verify and cite in docx.
