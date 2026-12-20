# Objective 2 dashboard improvements

## Research question

Where do processed GPS segments cluster in Kaev Seima, and how does land use differ when we count segments, add time or add distance?

The same journey can produce many intervals. Logging frequency changes row counts, and participants contribute unequal recording time. Read all three measures together before drawing conclusions.

## Page design

The page lives in [dashboard/app_pages/2_Land_Use_Map.py](dashboard/app_pages/2_Land_Use_Map.py), and its charts are in [dashboard/lib/land_dashboard.py](dashboard/lib/land_dashboard.py). It is one fixed BI screen with no tabs and no scrolling. It follows the team feedback and the review on PR #8. There are no overview or KPI boxes; totals belong on the Home page. The parts that would force scrolling (full-row map, two charts per row, Sankey, insights box) are left out.

```
Objective 2
Visualize the spatial distribution of recorded movement …
┌ [All|2018|2019]   [All|Day|Night]   (Built-up areas)(Fields)(Forest)(Plantations)(Unclassified) ┐
Land use category ■ ■ ■ ■ ■
┌ Focus measure share ───┐ ┌ Movement clusters map ──── key ┐
┌ Travel duration ┐ ┌ Travel distance ┐ ┌ Travel speed ┐
```

| Block | What it shows | How to read it |
|---|---|---|
| Title | **Objective 2**, with the objective statement under it in black | The filters are not on the title line. |
| Filter row | Study period, Day / night, Land use category | One row under the title, at the top of the chart section. All three apply to every chart. Labels are hidden because the options name themselves. The left sidebar holds only the page links. |
| Colour key | One key for all charts | "Unclassified" is LU code 0 (no class), not a count of zero. The dataset guide asks for it to be included. |
| Focus measure share by land use category | 100% stacked bars of segments (count), time (h) and distance (km) | Each bar sums to 100% within the selected categories. A stacked bar is used instead of three pies because all measures share one 0–100% axis. |
| Distribution of movement clusters by land use category | Grid + bubble map of 0.005° cells (≈ 0.55 km) with at least 5 IDs | Cells are shaded by the category with most hours; bubbles are sized by hours. The layer button turns grid or bubbles off. The key is to the right. |
| Travel duration / distance / speed per segment | Box plots in min, m and km/h | Box = 25th–75th percentile, dark line = median, whiskers = 5th–95th percentile (shown in the tooltip). Every plot names the categories on its y axis. No median numbers are printed, because they read as upper bounds. |

Naming follows one pattern: **Land use category** on the key, filter and y axes, and **Travel** on the box plots, so speed is the person's, not the device's. Tick labels and axis titles use 14 px, chart titles 17 px.

### Sizing

The two chart rows share the height left after the title, filter row and key (`100vh - 292px`), half each, using keyed containers sized with `flex-basis`. The map frame and its wrapper are sized the same way (the wrapper uses `flex-basis`, so `height` alone does not work). The charts use `theme=None` so Streamlit's chart theme adds no padding. Screenshots at 1366 × 682, 1440 × 734 and 1920 × 874 px of visible area fit without scrolling, in day and night mode.

### Speed and caching

- Data loading and every aggregation are cached (`load_records`, `land_use_shares`, `map_cells`, `box_stats`).
- The map is a finished HTML page cached per filter choice (`map_html`) and shown with `st.iframe`. Cells are drawn by one script loop over a compact data array (`_CellLayers`), so the page is 128 KB instead of 1.1 MB. When the map has not changed, the browser keeps it as it is.
- On the first visit, `warm_caches` pre-computes all 9 Study period × Day / night choices in a background thread, once per server.
- Measured in a browser, a filter click went from 1.1–2.4 s to about 0.4 s.

### Night mode

The page calls the shared `sidebar_status()` from `lib/ui.py`, so it has the same Night mode switch as the other pages. Chart inks switch to `#fafafa`, `#b0b8c4` and `#30363d`, and the basemap is dimmed so the cell colours stand out.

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

The participant-level shares, the transitions Sankey and the day/night heatmap are not on the page. They remain in `notebooks/objective2.ipynb`, which still imports `lib/transitions.py`, `lib/movement_distributions.py` and `lib/land_use.py`. Keep those modules.

## Test the page

Run `.venv/bin/streamlit run dashboard/app.py` from the repository root and open **Land-use map**.

1. Confirm the title reads **Objective 2** with the statement under it, the filters sit in one row below it, there are no overview boxes, and the page fits one screen without scrolling.
2. With all filters on All, the stacked bar should show built-up areas leading on time (48%) and fields on segments (44%) and distance (48%).
3. On the map, expect 622 cells, with fields leading 354. Use the layer button to hide the grid, then the bubbles.
4. Check that all three box plots name the categories on the y axis and that no title or label is cut off.
5. Select 2019 and Night. The map should show 201 cells, and category colours must not change.
6. Keep only Forest selected. The share bars should be 100% forest, and the map and box plots should show forest only.

To verify the calculations in a fresh kernel without saving local output to the repository, run the following from the repository root.

```bash
.venv/bin/jupyter-nbconvert --to notebook --execute notebooks/objective2.ipynb --output /tmp/foot_verified.ipynb --ExecutePreprocessor.timeout=300 --ExecutePreprocessor.kernel_name=python3
```
