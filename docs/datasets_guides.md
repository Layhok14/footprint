# Dataset Guide

## Objective 1: Analyze human patterns, active hours, transit speeds, and day-night mobility cycles.
### gps_2018_sample.csv
- #### Start / End: Used to plot the temporal distribution of movement and identify active hours.
- #### Duration_h: Used to visualize how long specific movement segments last.
- #### Length_km: Used to quantify the distance traveled per segment.
- #### Speed_km_h: Used to calculate and visualize transit speeds and differentiate walking vs. vehicle transit.
- #### DayNight: Used to group and compare mobility metrics between daytime and nighttime.

## Objective 2: Visualize the overlap between human movement and high-risk ecological zones.
### gps_2018_sample.csv
- #### x__geo_ / y__geo_: Used to plot the spatial coordinates of human movement on a map.
- #### LU: Used to color-code or filter the movement paths by land-use classification (e.g., forests, fields).
- #### Duration_h: Used to calculate the dwell time spent within specific land-use zones.
### pone.0266460.s005.docx
- #### built-up areas / fields / plantations / forest: Used as reference aggregate percentages to validate or compare against the spatial overlap visualized from the CSV.

## Objective 3: Visualize GPS accuracy and precision across different physical environments.
### pone.0266460.s002.docx
- #### Environment: Provides the categorical x-axis for the accuracy charts.
- #### Average accuracy / Accuracy standard deviation: Used to plot the mean error and variance (error bars) per environment.
- #### % included in 5m/10m/20m radius: Used to create stacked bar charts or heatmaps showing reliability thresholds.
### pone.0266460.s003.docx
- #### Environment: Provides the categorical x-axis for the precision charts.
- #### Average precision / Precision standard deviation: Used to plot the mean precision error and variance per environment.
- #### % included in 5m/10m/20m radius: Used to create stacked bar charts or heatmaps showing precision thresholds.

## Objective 4: Build diagnostic dashboards of data completeness and device performance.
### gps_2018_sample.csv
- #### Start / End / Speed_km_h: Used to calculate and visualize tracking gaps (time differences) and stationary periods (speeds < 1 km/h).
### pone.0266460.s001.docx
- #### Number of points logged / Number of points analysed: Used to create a funnel chart or bar chart showing data loss during curation.
### pone.0266460.s004.docx
- #### Variable / Category (optimal/suboptimal) / All: Used to visualize the proportion of usable vs. unusable tracks.
### pone.0266460.pdf (Table 3)
- #### Missing GPS tracks (Lost device, Damaged device, Withdrawal, etc.): Used to create pie charts or bar charts showing the reasons for missing data and water damage impacts.

## Objective 5: Compare questionnaire-reported visits with GPS-derived visits.
### pone.0266460.s006.docx
- #### Questionnaire visiting/not visiting vs. GPS data visiting/not visiting: Used to build confusion matrices or grouped bar charts showing exact concordant/discordant counts per land use.
### pone.0266460.s007.docx
- #### Discordant data (%) / Concordant data (%): Used to create summary bar charts highlighting the discrepancy rates (reporting bias) for forests, plantations, and fields.