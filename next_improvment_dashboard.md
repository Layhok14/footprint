# Objective 2 dashboard improvements

## Research question

Where do processed GPS segments cluster in Kaev Seima, and how does land use differ when we count segments, add time or add distance?

The same journey can produce many intervals. Logging frequency changes row counts, and participants contribute unequal recording time. Read all three measures together before drawing conclusions.

## Page design

The page lives in [dashboard/app_pages/2_Land_Use_Map.py](dashboard/app_pages/2_Land_Use_Map.py), and its charts are in [dashboard/lib/land_dashboard.py](dashboard/lib/land_dashboard.py). It is a single BI-style screen with no tabs and no scrolling, following the team feedback:

- Keep only two controls: **Study period** (All, 2018, 2019) and **Day / night** (All, Day, Night). Both apply to every chart. There is no reset button, map control, measure toggle, drop-down or expander.
- Show one horizontal stacked bar and one map side by side, with the three box plots in one row underneath both.
- Keep text to chart titles, axis titles and one legend line. Exact values are in the tooltips.
- Use the Objective 1 page as the colour baseline.

```
┌ Title ───────────────────────────── [All|2018|2019]   [All|Day|Night] ┐
│ [Segments]   [Year × ID pairs]   [Recorded hours]   [Recorded distance] │
│ Land use ■ ■ ■ ■ ■                          Box plots: key on the right │
│ ┌ Stacked bar ───────────┐  ┌ Map ─────────────────────────────────┐ │
│ └────────────────────────┘  └──────────────────────────────────────┘ │
│ ┌ Duration ─────┐ ┌ Distance ────┐ ┌ Speed ───────┐                   │
└──────────────────────────────────────────────────────────────────────┘
```

| Block | What it shows | How to read it |
|---|---|---|
| Title row | Page title and the two filters | The filters have no visible labels because their options name themselves. Every number and chart follows them. |
| KPI strip | Segments, year × ID pairs, recorded hours, recorded distance | Hover a tile for its definition. IDs are counted separately in each study period. |
| Legend line | One land-use legend for all charts, plus the box-plot key | Each land use keeps the same colour on every chart and under every filter. |
| Stacked bar (left) | Each land use's share of segments, recorded time and distance | Each bar sums to 100% of its own measure. Labels appear inside segments of at least 7%. |
| Map (right) | One bubble per 0.005° cell with at least 5 contributing IDs | Colour shows the land use with the most hours in the cell. Size shows recorded hours in fixed bands: <1, 1–10, 10–100, 100–1,000 and ≥1,000 h. The size key is a vertical list to the right of the map, so it never covers bubbles. Hover a bubble to see its breakdown. |
| Three box plots (bottom) | Segment duration (minutes), distance (metres) and speed (km/h) by land use | The box spans P25–P75 and the whiskers reach P5 and P95. The dark line and the number after each whisker give the median, with its unit and two decimals on all three charts. Only the first panel prints land-use names, because all three share the same row order. Each x-axis ends just past the largest P95. |

Every chart has a short centred title that names what it shows by land use: **Time and distance share by land use**, **Where movement clusters by land use**, and **Duration**, **Distance** and **Speed by land use**. Units follow one pattern. The stacked-bar rows read Segments (count), Time (hours) and Distance (km). The box-plot axes read "Duration per segment (min)", "Distance per segment (m)" and "Speed per segment (km/h)". The y axes are titled "Measure" on the stacked bar and "Land use" on the first box plot; the other two box plots share its rows, so they show no y labels. Tick labels use 13 px, axis titles 14 px and chart titles 16 px.

### Sizing

The charts grow with the browser window, and the page uses the full width with small side margins. CSS in the page splits the height left after the header, KPIs and legend (`100vh - 270px`) evenly between the top row and the box plots. The bar and box charts use `height="stretch"` inside keyed containers (`lu_share`, `lu_box_0`–`lu_box_2`). Streamlit lays these out with flexbox, so the CSS sets `flex-basis` rather than `height`. The charts use `theme=None` so that Streamlit's chart theme does not add extra padding.

The map frame (`lu_map`) is sized the same way. st_folium gives Leaflet a fixed pixel height, so a small `_FitToFrame` element in `lib/land_dashboard.py` resizes the map to its frame and re-fits the fixed extent. This keeps the OpenStreetMap credit visible. st_folium only runs scripts attached to the map's children, which is why the code is a map child.

Screenshots at 1366 × 682, 1440 × 734 and 1920 × 874 px of visible area fit without scrolling.

### Colour

The page uses the Objective 1 inks and grid colours: text `#191919`, secondary text `#666666` and gridlines `#e6e6e6`. In night mode these become `#fafafa`, `#b0b8c4` and `#30363d`. The theme in `.streamlit/config.toml` uses the Objective 1 primary colour `#257de0`.

Land-use colours follow the category and never its rank:

| Land use | Colour |
|---|---|
| Built-up areas | red `#ec4647` |
| Fields | yellow `#f2a600` (Objective 1 yellow) |
| Forest | green `#008a17` |
| Plantations | blue `#257de0` (Objective 1 blue) |
| Unclassified (0) and missing | neutral greys `#8a8a8a` and `#c4c4c4` |

The four hues pass the palette validator for every pair (worst colour-blind ΔE 8.3, worst normal-vision ΔE 21.8). Objective 1 orange `#f47230` was tested for built-up areas but failed against fields (ΔE 3.6 colour-blind, 12.4 normal vision), so built-up areas stay red. Yellow has low contrast on white, so the percentage labels, legend and tooltips carry the values.

### Map rules

Cells with fewer than 5 contributing IDs are hidden, but page totals still include them. The map extent is fixed across filters, so places stay in the same position. Coordinates must be finite and within longitude ±180° and latitude ±90°. WGS84 is assumed for display. Each 0.005° cell covers about 0.3 km². Bubble radius is a screen symbol with no geographic scale. A cell cannot establish a destination, route or area of physical land cover.

## Calculation and findings

One row represents a processed interval. Sum `Duration_h` for hours and `Length_km` for distance. For example, a difference of 0.01 days between End and Start corresponds to 0.24 hours. Calculate percentages from unrounded totals.

| Land use | Segment share | Hour share | Distance share | Hour share − distance share |
|---|---:|---:|---:|---:|
| Built-up areas | 39.36% | 48.25% | 32.65% | +15.60 pp |
| Fields | 43.54% | 35.57% | 47.54% | −11.96 pp |
| Plantations | 9.17% | 8.34% | 11.53% | −3.19 pp |
| Forest | 7.78% | 7.57% | 8.03% | −0.46 pp |
| Unclassified (0) | 0.15% | 0.27% | 0.25% | +0.02 pp |

With all three files selected, fields lead in segments and distance. Built-up areas account for the most time. Fields accumulate 1.16 km per recorded hour, compared with 0.59 in built-up areas. This ratio includes intervals with little movement, and the data cannot establish what people were doing.

In 2018, fields account for 46.2% of daytime hours. Objective 1 provides the temporal comparison. Check GPS accuracy and missing tracking in Objective 4 before generalising across periods.

The participant-level shares, land-use transitions and day/night heatmap are no longer on the page. They remain in `src/objective2.ipynb`, which still imports `lib/transitions.py`, `lib/movement_distributions.py` and `lib/land_use.py`. Keep those modules.

## Test the page

Run `.venv/bin/streamlit run dashboard/app.py` from the repository root and open **Land-use map**.

1. Confirm that the only controls are the two filters, that the page has no tabs or expanders, and that it fits one screen without scrolling.
2. With All / All, confirm 2,626,418 segments, 348 year × ID pairs, 64,247 h and 55,643 km.
3. In the stacked bar, built-up areas should lead on recorded time (48%) and fields on segments (44%) and distance (48%). Each bar should reach 100%.
4. On the map, expect 622 visible cells, with 959 hidden below the 5-ID minimum. Fields should colour 354 cells. Hover a mixed cell and check that its share is below 100%.
5. Check that each box plot has a title and units on the x-axis, and that every row shows a median number.
6. Select 2019 and Night. The KPIs should show 463,288 segments and 197 pairs, and the map should show 201 cells. Land-use colours must not change.
7. Switch back to All / All and confirm the totals from step 2.

To verify the calculations in a fresh kernel without saving local output to the repository, run the following from the repository root.

```bash
.venv/bin/jupyter-nbconvert --to notebook --execute src/objective2.ipynb --output /tmp/foot_verified.ipynb --ExecutePreprocessor.timeout=300 --ExecutePreprocessor.kernel_name=python3
```
