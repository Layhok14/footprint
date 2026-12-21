# Objective 2 dashboard improvements

## Research question

Where do processed GPS segments cluster in Kaev Seima, and how does land use differ when we count segments, add time or add distance?

The same journey can produce many intervals. Logging frequency changes row counts, and participants contribute unequal recording time. Read all three measures together before drawing conclusions.

## Page design

The page lives in [dashboard/app_pages/2_Land_Use_Map.py](dashboard/app_pages/2_Land_Use_Map.py), and its charts are in [dashboard/lib/land_dashboard.py](dashboard/lib/land_dashboard.py). It uses the shared `page_header()`, `caveat()`, and `require_datasets()` helpers, with **Study period** and **Day / night** filters only (matching `design.md`). It scrolls naturally with no `100vh` CSS lock so components do not squeeze or clip when the sidebar is open.

```
Objective 2: Land-use map
Question. How is recorded movement distributed across land-use categories ...
[ Study period: All | 2018 | 2019 ]   [ Day / night: All | Day | Night ]
Scope & privacy caption (segments, hours, shown/hidden map cells)
Land-use category ■ ■ ■ ■ ■ (wrapping key)
[ Share of movement by land-use category (full width, 230 px) ]
[ Movement clusters map (full width, 440 px) + horizontal key below ]
[ Segment duration ] [ Segment distance ] [ Segment speed ]
```

| Block | What it shows | How to read it |
|---|---|---|
| Header & caveat | `page_header()` and `caveat()` | Matches Objectives 1, 3, and 4. States the unit of analysis (one row = one processed movement segment). |
| Filter row | Study period and Day / night | Visible labels, full-width segmented controls. Matches `design.md` ("One control rule"). |
| Scope caption | Active totals and map privacy count | Shows segments, recorded hours, shown cells, and cells hidden with fewer than 5 tracked IDs. |
| Colour key | One wrapping key for all charts | "Unclassified" is LU code 0 (no class), not a count of zero. Wraps cleanly when the sidebar is open. |
| Share of movement by land-use category | Full-width 100% stacked bars of segments (count), duration (h), and distance (km) | Dark ink (`#191919`) on yellow/light grey fills for contrast. Tooltips include formatted totals with units. |
| Movement clusters by land-use category | Full-width grid + bubble map of 0.005° cells (approx. 0.55 km) with at least 5 IDs | Cells shaded by dominant category (hours); bubbles sized by hours. Compact horizontal key sits underneath. |
| Segment duration / distance / speed | 3-column box plots in `min`, `m`, and `km/h` | Box = 25th to 75th percentile, dark line = median, whiskers = 5th to 95th percentile (in tooltips). Compact padding (`labelLimit=95`, `tickCount=4`) keeps axes readable with the sidebar open. |

Chart titles are left-aligned (`anchor="start"`) to match the other pages. Labels follow `design.md` (`Land-use category`, `Duration (h)`, `Distance (km)`, `Duration (min)`, `Distance (m)`, `Speed (km/h)`), with no em-dashes or en-dashes.

### Sizing

Each major block uses explicit pixel heights (`share_bar`: 230 px, map: 440 px, box plots: 260 px) rather than `height="container"` or `100vh` flex overrides, so the layout adapts smoothly with the sidebar open or closed.

### Speed and caching

- Data loading and every aggregation are cached (`load_records`, `land_use_shares`, `map_cells`, `box_stats`).
- The map is a finished HTML page cached per filter choice (`map_html`) and shown with `st.iframe`. Cells are drawn by one script loop over a compact data array (`_CellLayers`).
- On visit, `warm_caches` pre-computes all 9 Study period x Day / night choices for the active light/night theme in a background thread.

### Night mode

The page calls the shared `sidebar_status()` from `lib/ui.py`, so it has the same Night mode switch as the other pages. Chart inks switch to `#fafafa`, `#b0b8c4` and `#30363d`, and the basemap is dimmed so the cell colours stand out.

### Colour

The page uses the Objective 1 baseline neutrals from `design.md`: text `#191919`, secondary text `#5c646c`, and gridlines `#e4e7ea`. In night mode these become `#fafafa`, `#b0b8c4`, and `#30363d`. The theme in `.streamlit/config.toml` uses the Objective 1 primary colour `#257de0`.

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

1. Confirm the page uses the standard header (`Objective 2` / `Land-use map` / `Question.`) and caveat, with **Study period** and **Day / night** filters only, and lays out cleanly with the sidebar open or closed.
2. With both filters on All, the full-width stacked bar should show built-up areas leading on duration (48%) and fields on segments (44%) and distance (48%), with dark text on the yellow Fields slices.
3. On the full-width map, expect 622 cells, with fields leading 354, and the horizontal map key sitting cleanly underneath. Use the layer button to hide the grid, then the bubbles.
4. Check that all three box plots name the land-use categories on the y axis and that no title or label is clipped with the sidebar open.
5. Select 2019 and Night. The map should show 201 cells, and category colours must not change.

To verify the calculations in a fresh kernel without saving local output to the repository, run the following from the repository root.

```bash
.venv/bin/jupyter-nbconvert --to notebook --execute notebooks/objective2.ipynb --output /tmp/foot_verified.ipynb --ExecutePreprocessor.timeout=300 --ExecutePreprocessor.kernel_name=python3
```
