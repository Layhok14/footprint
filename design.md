# Footprints Dashboard Design

## Overview
The **Footprints** Streamlit dashboard visualizes processed GPS movement segments from the Pepey et al. (2022) Mondulkiri, Cambodia follow-up dataset across four project objectives.

## Page 1: Day and Night Mobility (`dashboard/pages/1_Day_Night_Mobility.py`)
Page 1 follows an enterprise **accounts-style** master-detail layout:

1. **Inline Filter Toolbar**
   - Bordered container at the top of the page.
   - **Participant ID search** (`st.text_input` with substring matching).
   - **Study period** (`st.segmented_control`: `All`, `2018`, `2019`).
   - **Day / night** (`st.segmented_control`: `All`, `Day`, `Night`).

2. **KPI Metric Row**
   - Four bordered `st.metric` cards: **Movement segments** (with participant count delta), **Median duration**, **Median length**, and **Median speed**.

3. **Master-Detail Participant Directory**
   - Interactive `st.dataframe` (`on_select="rerun"`, `selection_mode="single-row"`) summarizing each participant-release pair (`ID`, `year`, `segments`, `day_segments`, `day_share_pct` as a `ProgressColumn`, and median duration/length/speed).
   - Selecting a row opens a **Selected participant** detail card below with participant-specific KPIs and a day/night summary table.

4. **Analytical Tabs**
   - **Overview**: Grouped bar chart of record counts by day/night and release, plus a crosstab and methodological notes.
   - **Day vs night**: Horizontal log-scale box-and-whisker plots for duration, length, and speed with whisker end-caps, rounded IQR boxes, bold median ticks with direct value labels, and dashed vertical gridlines, paired with a summary statistics table.
   - **Study period**: ECDF curves by release within each day/night period and a median comparison table.

## Theming & Night Mode (`dashboard/lib/ui.py` & `.streamlit/config.toml`)
- **Base Theme**: Configured in `.streamlit/config.toml` (`base = "light"`, primary `#257de0`).
- **Night Mode Toggle**: `st.toggle("🌙 Night mode", key="night_mode")` in `sidebar_status()` applies dark-mode CSS (`#0e1117` app background, `#161b22` cards/sidebar, `#30363d` borders, `#fafafa` text) across containers, inputs, segmented controls, tabs, expanders, and `.vega-embed` chart backgrounds.
- **Chart Palette Adaptation**: `1_Day_Night_Mobility.py` switches `INK`, `INK2`, and `GRID` to light ink and dark gridlines when `night_mode` is active.
