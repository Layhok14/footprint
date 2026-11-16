# Data Description

## gps_2018_sample.csv
- ### N: Integer (1-629). Sequential row identifier for the GPS segments.
- ### Start: Float (0.746 to 1.684). The start time of the segment, represented as a fraction of a day.
- ### End: Float (0.747 to 1.685). The end time of the segment, represented as a fraction of a day.
- ### ID: String (e.g., G001). Unique identifier for the participant being tracked.
- ### Duration_h: Float (0.003 to 8.98). The duration of the segment in hours.
- ### Length_km: Float (0.0002 to 0.339). The distance traveled during the segment in kilometers.
- ### Speed_km_h: Float (0.002 to 49.68). The calculated transit speed for the segment in kilometers per hour.
- ### DayNight: String ("Day" or "Night"). Categorization of the segment based on the time of day.
- ### LU: String (e.g., "built-up areas", "fields", "plantations"). Land-use classification for the segment location.
- ### x__geo_: Float (106.86 to 106.87). Longitude coordinate of the segment.
- ### y__geo_: Float (12.18). Latitude coordinate of the segment.

## pone.0266460.pdf (Main Text Tables)
- ### Table 1 (Distance and duration logged): Summary statistics (Min, Q1, Median, Q3, Max) for Distance, Time, and Distance/day across rainy and dry seasons.
- ### Table 2 (Participants' available GPS tracks): Counts of participants who logged 2 weeks, 1 week, or none, separated by season.
- ### Table 3 (Missing GPS tracks): Counts and percentages of missing tracks due to lost device, damaged device, withdrawal, out of reach, and death.

## pone.0266460.s001.docx (S1 Table)
- ### Summary/Rainy season/Dry season/All: Integer counts. Represents the number of GPS points logged versus the number of points analyzed.

## pone.0266460.s002.docx (S2 Table)
- ### Environment: String ("Forest", "House", "Open Space", "Plantation"). The physical setting tested.
- ### Average accuracy: Float (5.6 to 17.2). Mean error distance in meters.
- ### Accuracy standard deviation: Float (3.1 to 13.3). Standard deviation of the accuracy error.
- ### % included in 5m/10m/20m radius: Float (6.6% to 99.8%). Percentage of points falling within specific accuracy thresholds.

## pone.0266460.s003.docx (S3 Table)
- ### Environment: String ("Forest", "House", "Open Space", "Plantation"). The physical setting tested.
- ### Average precision: Float (5.0 to 15.4). Mean distance in meters between recorded points and their centroid.
- ### Precision standard deviation: Float (3.1 to 10.9). Standard deviation of the precision error.
- ### % included in 5m/10m/20m radius: Float (9.3% to 99.9%). Percentage of points falling within specific precision thresholds.

## pone.0266460.s004.docx (S4 Table)
- ### Variable: String ("Distance", "Duration", "Distance/day", "Track"). The metric being evaluated.
- ### Category: String ("suboptimal", "optimal"). The classification of the track quality.
- ### Rainy season/Dry season/All: Integer and Float (N and %). Counts and proportions of tracks in each category.

## pone.0266460.s005.docx (S5 Table)
- ### Dataset: String ("Suboptimal", "Optimal"). The grouping of the data.
- ### built-up areas/fields/plantations/forest/slow/fast/night/day: Float (7.3 to 85.5). Percentages of time attributed to each land use, speed, and day/night category.
- ### p-value: Float. Statistical significance of the difference between optimal and suboptimal datasets.

## pone.0266460.s006.docx (S6 Table)
- ### Land use category: String ("forest", "plantations", "fields"). The environment being queried.
- ### Questionnaire (visiting/not visiting): Integer counts. What participants reported doing.
- ### GPS data (visiting/not visiting): Integer counts. What the GPS actually recorded.

## pone.0266460.s007.docx (S7 Table)
- ### Land use category: String ("forest", "plantations", "fields"). The environment being compared.
- ### Discordant data (N/%): Integer/Float. Counts and percentages where questionnaire and GPS did not match.
- ### Concordant data (N/%): Integer/Float. Counts and percentages where questionnaire and GPS matched.