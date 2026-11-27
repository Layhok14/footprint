# Dataset Guide

This guide maps the datasets to the four project objectives defined in the proposal. The project is descriptive and exploratory: it describes and explores the data without estimating disease risk. All outputs should be reproducible from the documented data-cleaning script or notebook.

**Unit of analysis:** processed movement-segment records. Avoid interpreting segment counts as counts of people or complete trips. Coordinates represent processed track records rather than unique destinations or complete travel routes.

## Objective 1: Explore day/night and study-period patterns in recorded mobility

### GPStracks2018.csv / GPStracks2019-part1.csv / GPStracks2019-part2.csv (and gps_2018_sample.csv)
- #### Start / End: Fraction-of-day timestamps for the segment. Used to assess day/night distribution and segment counts. Only make study-period comparisons where the released metadata reliably supports a valid comparison; avoid unsupported calendar-time claims (hourly, daily, weekday cycles) unless timestamp fields are verified.
- #### DayNight: String ("Day" or "Night"). Used to compare movement measures across day and night periods.
- #### Duration_h: Float. Duration of the segment in hours. Used to compare movement characteristics between day/night and across study periods.
- #### Length_km: Float. Distance traveled during the segment in kilometers. Used to compare movement characteristics between day/night and across study periods.
- #### Speed_km_h: Float. Calculated transit speed in km/h. Used to compare movement characteristics between day/night and across study periods.
- #### ID: String (e.g., G001, G_II_001). Participant identifier. Note: IDs from 2018 and 2019 files should not be assumed to identify the same individual unless proven by metadata.

Acceptance criteria: clearly labelled comparative charts showing record counts and movement measures (duration, distance, speed) by DayNight; state the unit of analysis explicitly; avoid unsupported calendar-time claims; reproducible from the cleaning pipeline.

## Objective 2: Visualize the spatial distribution of recorded movement across land-use categories

### GPStracks2018.csv / GPStracks2019-part1.csv / GPStracks2019-part2.csv
- #### x__geo_ / y__geo_: Float. Longitude / latitude coordinates of the segment. Used to plot processed movement-segment coordinates on a map with a documented CRS, map extent, legend, and land-use categories.
- #### LU: String (e.g., "built-up areas", "fields", "plantations", "forest"). Land-use classification. Compare segment distributions across all available LU categories, including unclassified records (LU category '0' where present).
- #### Duration_h / Length_km: Used to build a summary chart of record counts or movement measures broken down by land-use category.

Acceptance criteria: interactive or static map with documented CRS, extent, legend, and LU categories; summary chart by land-use category; document coordinate validation and spatial filtering rules; explain mapped coordinates are processed track records, not unique destinations.

## Objective 3: Compare movement characteristics across participants

### GPStracks2018.csv / GPStracks2019-part1.csv / GPStracks2019-part2.csv
- #### ID: String. Participant identifier. Used to build participant-level distributions/profiles. Handle participant-ID across 2018 and 2019 files without assuming IDs from different periods identify the same individual unless proven by metadata.
- #### Speed_km_h: Float. Used for robust summaries such as median speed per participant.
- #### Length_km: Float. Used to compute total recorded segment length per participant.
- #### Duration_h: Float. Used to compute recorded duration per participant.
- #### N: Integer. Sequential row identifier / record count per participant.

Acceptance criteria: participant-level profiles (median speed, total segment length, recorded duration, record counts); visualize distribution across participant IDs alongside record-level summaries so high-record participants do not dominate; illustrate how unequal tracking coverage and observation periods affect cross-participant comparisons; avoid ranking participants without an explicit exposure-time denominator.

## Objective 4: Examine data quality and completeness as context for interpreting mobility patterns

### GPS_tests_AllEnvironments.csv
- #### Environment: String ("Forest", "House", "Open Space", "Plantation"). Categorical x-axis for positional-accuracy comparison.
- #### Longitude / Latitude: Observed GPS coordinates.
- #### Longitude_ref / Latitude_ref: Reference coordinates.
- #### Longitude_centroid / Latitude_centroid: Centroid coordinates. Used to calculate positional error (observed vs. reference/centroid) after verifying coordinate units and distance calculation method.

### Questionnaire_GPS_FollowUp_DeclaredRemovals.csv
- #### ID: Participant identifier.
- #### Removals: Integer count of declared device removals.
- #### Avg_removal_length_min: Float. Average removal length in minutes. Summarize declared device removals only where a defensible comparison is validated during data preparation.

### Questionnaire_GPS_FollowUp_Visits.csv
- #### ID / Round / RoundNb: Participant and questionnaire round identifiers.
- #### Visit*_2weeks: Integer flags (visiting/not visiting) for each land use. Summarize questionnaire follow-up coverage only where a specific, defensible comparison is validated during data preparation.

### pone.0266460.pdf (Main Text Tables)
- #### Table 3 (Missing GPS tracks): Counts and percentages of missing tracks due to lost device, damaged device, withdrawal, out of reach, and death. Used for data-completeness summary.

Acceptance criteria: environment-level GPS positional-accuracy comparison using observed and reference/centroid coordinates; concise data-quality and completeness summary covering missingness, unclassified records (LU '0'), and file/tracking coverage limitations; clearly distinguish the group's recalculations/visualizations from published summary results in Pepey et al. (2022) used as a validation reference; reconcile filtered vs unfiltered record counts and document every exclusion or quality-filtering rule.

## Appendix usage: when to use markdown vs docx

The appendix holds the published supplementary files from Pepey et al. (2022) in two formats.

### Use the markdown files (`datasets/appendix/markdown/`)
- For quick reference when reading table contents in a text editor, terminal, or GitHub.
- When you need to copy-paste values into a script or notebook without opening Word.
- For reviewing S1–S7 tables (logged/analysed counts, accuracy, precision, track quality, land-use percentages, questionnaire-vs-GPS concordance).

### Use the docx files (`datasets/appendix/docx/`)
- As the authoritative source when verifying values against the published paper (formatting, footnotes, and table structure are preserved).
- When you need to cite or reproduce the original supplementary material exactly.
- For S8 (cover letter / response letter), which is narrative text and is only meaningful as the original document.

**Rule of thumb:** read in markdown, verify/cite in docx. Do not edit either; treat them as read-only references.
