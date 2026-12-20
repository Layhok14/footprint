# Objective 2 dashboard improvements

## Research question

Where do processed GPS segments cluster in Kaev Seima, and how does land use differ when we count segments, add time or add distance?

The same journey can produce many intervals. Logging frequency changes row counts, and participants contribute unequal recording time. Start with all three measures, then check the spatial pattern and individual variation before drawing conclusions.

## Page design

Follow the [Objective 1 design](design.md) from `origin/feat/obj1` at `d17eff6`. The guide describes that branch. On this branch the page lives in [dashboard/app_pages](dashboard/app_pages/2_Land_Use_Map.py). Use its inline toolbar, four bordered metrics and analysis tabs. Keep participant IDs out of the map and scatter plot. The land-use category serves as the detail selection.

Study period and Day / night affect every tab. Reset filters restores both to All. Read the segment count, distinct year × ID count, recorded hours and kilometres together. Open **Data sources, fields and calculations** for definitions.

| Tab | What to inspect | How to interpret it |
|---|---|---|
| Overview | Grouped bars, gap chart, time donut and downloadable table | Each percentage uses its own selected total. Select a bar to open that category on the map. |
| Map | Bubbles, grid or both | A bubble marks the centre of a 0.005° cell. Colour identifies the category with the most hours. Size or shading shows hours, distance, records or IDs. Metric bands stay fixed across filters. |
| Distributions | Duration in minutes, length in metres or speed in km/h | Box whiskers show the 5th and 95th percentiles. Violin widths show relative density within each category up to a shared cutoff. The scatter sums hours and km per year × ID for one land use. |
| Participants | Individual time shares and pooled share | The median gives each eligible ID equal weight. The pooled share gives longer recordings more weight. Include zero shares for categories without observations. |
| Transitions | Sankey and row-percentage heatmap | Read left to right. Width represents adjacent pairs or distinct year × ID contributors per connection. The heatmap divides each connection by the displayed total from its previous category. |
| Day and night | Heatmap and five most frequent directions | The heatmap divides hours within each group. Bars divide changes by all within-group changes, including directions outside the top five. |
| Findings | Conclusions and limitations | Uses the global filters with all categories, a five-ID map minimum and a 24-hour participant minimum. |

Map focus limits hours and contributors to the selected category. Its percentage still uses all hours in that cell. The map hides cells below 5–20 contributing IDs, with 5 as the default. Hidden cells remain in page totals. Coordinates must be finite and within longitude ±180° and latitude ±90°. WGS84 is assumed for display. A cell cannot establish a destination, route or area of physical land cover.

Each rectangle spans 0.005° in both dimensions. The dashboard estimates its area on a sphere of radius 6,371.0088 km at the cell latitude. At the default settings, 622 visible rectangles cover about 187.9 km² including space between observations. This footprint depends on grid size and the privacy threshold. Bubble radius has no geographic scale.

The participant minimum applies after global filtering. It ranges from 0 to 96 hours in six-hour steps and defaults to 24. IDs with zero total duration have no defined time share. The scatter uses IDs with observations in the selected category independently of this minimum.

## Calculation and findings

One row represents a processed interval. Sum `Duration_h` for hours and `Length_km` for distance. For example, a difference of 0.01 days between End and Start corresponds to 0.24 hours. Calculate the percentage-point gap from unrounded shares.

| Land use | Segment share | Hour share | Distance share | Hour share − distance share |
|---|---:|---:|---:|---:|
| Built-up areas | 39.36% | 48.25% | 32.65% | +15.60 pp |
| Fields | 43.54% | 35.57% | 47.54% | −11.96 pp |
| Plantations | 9.17% | 8.34% | 11.53% | −3.19 pp |
| Forest | 7.78% | 7.57% | 8.03% | −0.46 pp |
| Unclassified (0) | 0.15% | 0.27% | 0.25% | +0.02 pp |

With all three files selected, fields lead in records and distance. Built-up areas account for the most time. Fields accumulate 1.16 km per recorded hour compared with 0.59 in built-up areas. This ratio includes intervals with little movement. The data cannot establish what people were doing.

At the 24-hour minimum, fields account for 35.5% of pooled time versus a median individual share of 22.1%. Use Objective 3 to investigate variation in coverage. In 2018, fields account for 46.2% of daytime hours and 37.6% of nighttime hours. Objective 1 provides the temporal comparison. Check GPS accuracy and missing tracking in Objective 4 before generalizing across periods.

## Observed transitions

Within each file, pair adjacent rows only when ID matches, N advances by one, both intervals have positive finite duration and the earlier End equals the next Start. This excludes 1,118 discontinuities. Apply filters after pairing. Day and Night each require both intervals to match. All also includes 192 pairs that change both time-of-day and land-use labels.

The 93,711 label changes include 17,156 immediate returns to the previous category. GPS uncertainty near boundaries can produce this pattern. A link describes adjacent classifications and cannot establish a journey or destination. An ID can contribute to multiple connections, so shares in IDs mode use the sum of connection-level counts.

## Test the page

Run `.venv/bin/streamlit run dashboard/app.py` from the repository root and open **Land-use map**.

1. Confirm 2,626,418 segments, 348 year × ID pairs, 64,247.1 h and 55,643.1 km. Download the CSV and check that each share column sums to 100% within rounding tolerance.
2. Switch to **Time minus distance** and compare fields with built-up areas. The signs should differ.
3. Open **Map** with all categories. Expect 622 visible and 959 hidden cells. Fields lead in 354 visible cells. Focus on forest and inspect a mixed cell. Its share can be below 100%. Raise the threshold and verify that page totals stay fixed.
4. Compare the side-by-side plots in **Box & violin** for all three measures. Toggle P99 to see the longer tails. Compare the medians with the percentile table. Open **Time vs distance** and change the scatter category independently.
5. In **Participants**, raise the minimum from 24 to 96 hours. The eligible count should drop from 335 to 281.
6. Select 2019 and Night. Check that the heatmap has one column and avoids a day/night comparison. Reset the global filters and verify the original totals.
7. In **Transitions**, confirm 93,711 changes from 343 year × ID pairs and 20 connections. Built-up areas → fields leads with 19,984 changes. Include unchanged labels to see 2,624,952 adjacent pairs.
8. Compare Grid and Bubbles + grid using Distance, Segments and Participants. Switching metrics must preserve the visible cell count and the time-based land-use colours.
9. Open **Findings**. Under the default selection, check that fields lead in 354 visible cells and built-up areas lead in total hours. Choose Night to check that no day-versus-night claim remains.

To verify the calculations in a fresh kernel without saving local output to the repository, run the following from the repository root.

```bash
.venv/bin/jupyter-nbconvert --to notebook --execute notebooks/objective2.ipynb --output /tmp/foot_verified.ipynb --ExecutePreprocessor.timeout=300 --ExecutePreprocessor.kernel_name=python3
```
