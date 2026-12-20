# Data description

Reference descriptions for the CSV datasets in `datasets/` and the published tables from Pepey et al. (2022), *PLOS ONE*.

Each row in the GPS track CSV files represents one processed movement segment, not a person, a full trip, or a raw GPS point.

## Movement track CSV files

Files sharing this schema:
- `GPStracks2018.csv` (2018 rainy season, 1,044,335 rows, 151 tracked IDs `G001` to `G160`)
- `GPStracks2019-part1.csv` and `GPStracks2019-part2.csv` (2019 dry season, 1,582,083 rows combined, 197 tracked IDs `G_II_001` to `G_II_200`)
- `gps_2018_sample.csv` (small 629-row sample from 2018 for quick testing)

| Column | Type | Description |
|---|---|---|
| `N` | Integer | Sequential row identifier for the GPS segments. |
| `Start` | Float | Segment start time, expressed as a fraction of a day. |
| `End` | Float | Segment end time, expressed as a fraction of a day. |
| `ID` | String | Tracked ID for one participant within a study year (for example `G001` in 2018 or `G_II_001` in 2019). IDs do not overlap across years and should not be assumed to match the same person. |
| `Duration_h` | Float | Segment duration in hours (`h`). |
| `Length_km` | Float | Segment distance traveled in kilometers (`km`). |
| `Speed_km_h` | Float | Average transit speed for the segment in kilometers per hour (`km/h`). |
| `DayNight` | String | Time-of-day label: `Day` or `Night`. |
| `LU` | String | Land-use category: `built-up areas`, `fields`, `plantations`, `forest`, or `0` (unclassified). |
| `x__geo_` | Float | Longitude coordinate (WGS84 assumed for display). |
| `y__geo_` | Float | Latitude coordinate (WGS84 assumed for display). |

## Static GPS accuracy test CSV

File: `GPS_tests_AllEnvironments.csv` (42,377 static fixes, separate from the movement tracks).

| Column | Type | Description |
|---|---|---|
| `Environment` | String | Physical test setting: `Forest`, `House`, `Open Space`, or `Plantation`. |
| `Longitude`, `Latitude` | Float | Observed GPS fix coordinates. |
| `Longitude_ref`, `Latitude_ref` | Float | Known reference point coordinates. |
| `Longitude_centroid`, `Latitude_centroid` | Float | Centroid coordinates of observed fixes per test. |

## Follow-up questionnaire CSV files

- **`Questionnaire_GPS_FollowUp_DeclaredRemovals.csv`**: Contains `ID`, `Removals` (integer count of declared device removals), and `Avg_removal_length_min` (average removal duration in minutes).
- **`Questionnaire_GPS_FollowUp_Visits.csv`**: Contains `ID`, `Round`, `RoundNb`, and `Visit*_2weeks` flags indicating whether the participant reported visiting each land-use category in the past two weeks.

## Published paper tables (`docs/pone.0266460.pdf`)

| Table | Contents |
|---|---|
| **Table 1** | Distance and duration logged: summary statistics (Min, Q1, Median, Q3, Max) for distance, time, and distance/day across rainy and dry seasons. |
| **Table 2** | Participants' available GPS tracks: counts who logged 2 weeks, 1 week, or none, separated by season. |
| **Table 3** | Missing GPS tracks: counts and percentages by cause (lost device, damaged device, withdrawal, out of reach, death). |

## Supplementary appendix tables (`datasets/appendix/`)

| File | Table | Contents |
|---|---|---|
| `pone.0266460.s001` | **S1 Table** | Counts of GPS points logged versus analyzed by season and overall. |
| `pone.0266460.s002` | **S2 Table** | Static GPS accuracy by environment: average error (`m`), standard deviation (`m`), and share within 5 m, 10 m, and 20 m. |
| `pone.0266460.s003` | **S3 Table** | Static GPS precision by environment: average distance to centroid (`m`), standard deviation (`m`), and share within 5 m, 10 m, and 20 m. |
| `pone.0266460.s004` | **S4 Table** | Counts and shares of optimal versus suboptimal tracks for distance, duration, distance/day, and track. |
| `pone.0266460.s005` | **S5 Table** | Time shares across land use, speed, and day/night for optimal versus suboptimal datasets, with p-values. |
| `pone.0266460.s006` | **S6 Table** | Counts of questionnaire responses (visiting / not visiting) versus GPS detections for forest, plantations, and fields. |
| `pone.0266460.s007` | **S7 Table** | Concordant and discordant counts and percentages between questionnaire and GPS data by land-use category. |
