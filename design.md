# Footprints Dashboard Design Guide

Rules for keeping every page in the Footprints dashboard clear, consistent, and readable for humans.

## Core principles

- **Keep it plain.** Use whitespace, headings, and typography instead of extra boxes, borders, or colored accents.
- **One control rule.** Only expose **Study period** (`All`, `2018`, `2019`) and **Time of day** (`All`, `Day`, `Night`) buttons where filtering is needed. Do not add extra search boxes, toggles, or nested tabs unless a task genuinely requires them.
- **No cards inside cards.** Never put bordered boxes inside another bordered container.
- **No visual clutter.** No emojis in headings or icons, no colored top or left border strips, no ALL-CAPS kickers above headings, and no divider line between every paragraph.
- **Equal heights, single-line numbers.** Summary KPI boxes in a row must share one fixed height, and their main numbers must stay on one line (`white-space: nowrap`, `font-variant-numeric: tabular-nums`).
- **No filler KPI subtitles.** Only include a third note line inside a KPI box if it adds new information (e.g., `151 in 2018 + 197 in 2019, no overlap`, a median, a raw `X of Y` count, or a data-quality flag). Do not repeat the section caption or raw column names like `Sum of Duration_h`.
- **Wrap table text.** Use plain HTML tables (not `st.dataframe`) for glossary or text-heavy tables so sentences wrap cleanly without getting cut off on the right.
- **Keep tables visible and unboxed.** Do not hide tables inside `st.expander` or wrap them in bordered box containers (like `.table-wrap`). Place each table directly under a clear section heading using horizontal rules only.

## Writing rules

- **No em-dashes or en-dashes.** Use a period, colon, comma, or parentheses instead.
- **Short and specific.** Say what the data shows in plain words a classmate or teacher can scan in five seconds.
- **Define jargon.** Use **Tracked ID** (with a brief note explaining `151 in 2018 + 197 in 2019, no overlap`) instead of `Year x ID pairs`.
- **Be explicit about totals.** Wrap unfiltered KPI boxes under an **Overview information** section and state which study years are included (`2018 and 2019 combined`, `2018`, or `2019`). Use `Total` prefixes for sums (`Total movement segments`, `Total tracked IDs`, `Total recorded hours`, `Total recorded distance`).
- **Consistent unit note.** Always remember that one row is one processed movement segment, not a person, a full trip, or a raw GPS point.

## Colors (Objective 1 baseline)

Use Objective 1 (`dashboard/app_pages/1_Day_Night_Mobility.py`) as the baseline palette across all pages. Reserve data colors for charts and legends; do not paint headings, cards, or body words in accent colors.

| Meaning | Hex |
|---|---|
| `2018` / `Night` | `#257de0` (blue) |
| `2019` | `#f47230` (orange) |
| `Day` | `#f2a600` (yellow) |
| `Forest` (4th category, where needed) | `#008a17` light / `#0aac23` night (green) |

Light and dark theme neutrals follow `st.session_state.get("night_mode")`:

| Token | Light mode | Night mode |
|---|---|---|
| `INK` (primary text) | `#191919` | `#fafafa` |
| `INK2` (secondary text) | `#5c646c` | `#b0b8c4` |
| `GRID` (chart gridlines) | `#e4e7ea` | `#30363d` |
| `CARD_BG` | `#ffffff` | `#161b22` |
| `CARD_BORDER` | `#d8dde3` | `#30363d` |

## Chart and axis label format

Always use **sentence case** and always label **both** axes. Do not leave an axis blank (`title=None`) or use bare labels like `"Rows"` or `"%"`.

| Axis type | Format | Examples |
|---|---|---|
| Counts | `Number of <items> (count)` | `Number of movement segments (count)`, `Number of tracked IDs (count)` |
| Measurements | `<Measure> (<unit>)` | `Duration (h)`, `Distance (km)`, `Speed (km/h)`, `Positional error (m)` |
| Shares | `Share of <items> (%)` | `Share of movement segments (%)`, `Share of recorded hours (%)` |
| Scaled values | `Number of <items> (<scale>)` | `Number of GPS points (millions)` |
| Categories | `<Category>` or `<Category> (<detail>)` | `Study period (season)`, `Source CSV file`, `Land-use category`, `Time of day` |
| Legends | Short noun in sentence case | `Study year`, `Day or night`, `Land-use category` |

Other chart checks:

- **Five chart elements.** Check every plot for: title (or caption), labeled axes, units, legend/key (when color or shape encodes a variable not already on an axis), and useful annotations (direct labels, medians, or threshold rules).
- **Uniform chart title formula.** Use **`<What is measured> by <group> [context phrase] [using log scale]`** in plain sentence case with no units or double parentheses in the title (units live on the axes). Examples: `Segments by study period`, `Segment duration by time of day using log scale`, `Share of segments by speed during the day using log scale`, `Share of segments by speed at night using log scale`, `Segment speed by land-use category`.
- **Log-scale axes.** Match the axis title to the tick values. On a log-spaced axis showing raw units (`0.01`, `0.1`, `1`, `10`), label the axis `Measure (unit)` (e.g., `Duration (h)`) and write `using log scale` in the **chart title** (not the axis title, and avoid extra parentheses). Never stack parentheses like `Duration (h) (log scale)` or `Median (Duration (h))`. Only use `log10(Measure / unit)` if values themselves are pre-transformed.
- **Readable font sizes and centered titles.** Center every chart title (`anchor = "middle"`). Prefer one concise title instead of a separate subtitle so side-by-side charts stay aligned. Use one scale across all pages: title `15 px`, axis titles `13 px`, tick and legend labels `12 px`, direct annotations `12 px` (secondary labels like Q1/Q3 `11 px`).
- **Prevent clipping and label overlap (including with sidebar open).** Use uniform spacing across every plot:

| Element spacing | Rule | Purpose |
|---|---|---|
| Outer chart padding | `left: 8`, `right: 16`, `top: 16`, `bottom: 8` | Keeps edge labels, titles, and ticks inside the frame |
| Title to plot / legend | `offset = 12` | Clear separation between title/subtitle and chart area |
| Axis title to tick labels | `titlePadding = 8` (x-axis), `10` (y-axis) | Keeps axis titles visually separate from tick numbers |
| Bar value labels | `dx = 8` (horizontal), `dy = -8` (vertical) | Prevents text from touching the bar edge |
| Axis headroom for labels | `1.15x` to `1.20x` (vertical); `1.45x` to `1.65x` (horizontal) | Prevents direct labels from clipping at the axis end |
| Gap between bars / boxes | `paddingInner = 0.30` to `0.55`, `paddingOuter = 0.25` to `0.50` | Keeps adjacent categories clearly separated |
| 2-row box plots with top + bottom labels | `height = alt.Step(115)`, `dy = -25` (above), `dy = 26` (below) | Prevents Day lower labels from colliding with Night median labels |
| Stacked bar labels | Label only slices `>= 6%` | Avoids crowded or overflowing text in thin segments |
| Narrow side-by-side line / area charts | `height >= 260`, legend `orient = "top"` | Keeps vertical y-axis titles from clipping |
- **Bar label contrast.** Use dark ink (`#191919`) for text drawn on light fills such as yellow (`#f2a600`) or light grey.
- Match tooltip labels to the same `Measure (unit)` format as the axes.
- Use standard SI abbreviations (`m`, `km`, `h`, `km/h`, `%`).

## Page structure

- **Home (`0_Home.py`)**: About the dataset (top, with 2018 vs 2019 table using clear column names), **Objectives**, **Key terms** (wrapped table), **Overview information** (equal-height 2-line KPI boxes), and **Overview visualization** (2-column rows of equal-height charts with identical padding, `offset = 12`, and no redundant legends that misalign rows).
- **Objective pages (`1_` to `4_`)**: Follow the same palette, axis labels, and writing rules above, and build each page with the pattern in the next section.

## Objective page pattern (from Objectives 1 and 2)

Objective 1 (`1_Day_Night_Mobility.py`) and Objective 2 (`2_Land_Use_Map.py`) are the reference pages. Every objective page uses the same order of blocks, the same helpers, and the same chart style, so a reader who learns one page can read them all.

### Block order

Build the page top to bottom in this order. Leave out a block only if the page has nothing for it.

| # | Block | How Objectives 1 and 2 do it |
|---|---|---|
| 1 | Page setup | `st.set_page_config(page_title="Objective N: <title>", layout="wide")`, then `sidebar_status()` so the Night mode switch is on every page. |
| 2 | Header | `page_header("N", "<Short title>", "<Research question ending in ?>")` from `lib/ui.py`. It prints `Objective N` as a caption, the title, and **Question.** with the question. Do not write a custom HTML title. |
| 3 | Data check | `require_datasets()` right after the header, so a missing CSV shows the setup message and stops the page. |
| 4 | Filters | One bordered container with two equal columns: **Study period** (`All`, `2018`, `2019`) and **Time of day** (`All`, `Day`, `Night`). See the code below. |
| 5 | Scope line | One `st.caption` that says what the filters selected and the totals behind the charts, for example `Showing 2018 and 2019 combined (day and night): 2,626,418 movement segments, 64,247 recorded hours.` Objective 2 does this; add it to new pages. |
| 6 | Shared key | When several charts color by the same variable, show one key above them (Objective 2 `legend()`) and set `legend=None` on each chart. Otherwise put the legend on the chart. |
| 7 | Overview chart | The chart that answers the question at a glance, full width. Objective 1: segment counts by time of day and study year. Objective 2: 100% stacked share of segments, duration, and distance. |
| 8 | Detail charts | Distributions of `Duration`, `Distance`, and `Speed`, in that order. Objective 1 gives each measure a `st.subheader` with a box plot and Day / Night histograms. Objective 2 puts three box plots side by side under one subheader. |
| 9 | Method caption | Under the chart it explains, one `st.caption` with the reading rule and limits: what the box and whiskers mean, the privacy threshold, the CRS, and that points are processed segments, not destinations or routes. |

Do not add KPI boxes to objective pages. Totals belong on Home or in the scope line.

### Filter row

Objectives 1 and 2 use the same filter row. Every page with filters must match it.

| Rule | What it means | Why |
|---|---|---|
| Two controls only | **Study period** (`All`, `2018`, `2019`) and **Time of day** (`All`, `Day`, `Night`), side by side in one bordered box, in that order | Same controls in the same place on every page |
| `All` by default | The page opens on `All` / `All` | The first view is the full picture |
| One button always lit | `required=True` on both controls | Without it, clicking the active button turns it off: no button is lit, but the page silently shows `All` |
| Pinned while scrolling | `sticky_filters("<key>")` from `lib/ui.py`, with the same key on the container | The presenter can switch year or day / night while looking at a chart further down, without scrolling back up |
| Applies to every chart | Each chart on the page uses the filtered data | Clicking a filter changes the whole page, never part of it |
| Scope line under it | `st.caption("Showing <period> (<day / night>): <totals>.")` | Every screenshot says which filter it shows |

Keys in use: `dn_filters` (Objective 1), `lu_filters` (Objective 2). Pick a new short key for each page.

Copy this block, changing only the key:

```python
from lib.ui import sticky_filters

sticky_filters("lu_filters")  # one key per page
with st.container(border=True, key="lu_filters"):
    col_year, col_day = st.columns(2, vertical_alignment="bottom")
    with col_year:
        period = st.segmented_control(
            "Study period", ["All", "2018", "2019"], default="All", required=True, width="stretch",
            help="2018 and 2019 are separate study years; tracked IDs are not linked across years.",
        )
    with col_day:
        day = st.segmented_control("Time of day", ["All", "Day", "Night"], default="All", required=True, width="stretch")
period = period or "All"  # required=True keeps one button lit; this is only a fallback
day = day or "All"
```

- `All` means both values. Build the selection from the values in the data.
- If the filters select nothing, show `st.info("No movement segments match these filters.")` and `st.stop()`.
- A page whose data has no day or night split (Objective 4) shows **Study period** only, with the same box, `required=True` and pinning.
- **How pinning works.** Streamlit wraps the keyed box in a `stLayoutWrapper` that is exactly its height, so the box cannot stick by itself. `sticky_filters()` pins that wrapper instead, 3.75 rem from the top (below the Streamlit header), with the page background behind it in light and night mode. Do not set `position: sticky` on the box directly.
- **Present with the filters.** Explain a chart at `All` / `All` first, then click **Night** or **2018** / **2019** and describe only what changes. Name the filter in every insight ("In 2018, fields lead on time"), because some findings hold only under one filter.
- **Map-only exception (Objective 2).** The map box has its own **Land-use category (map only)** pills under the map title: **All** (default) or one category at a time, with one always selected (`required=True`). Picking a category shows only the cells it leads; **All** brings every cell back. It changes nothing else on the page. The map starts with the grid layer on and the bubble layer off; the layer menu turns bubbles on.

### Chart style

- **Theme tokens.** Read `st.session_state.get("night_mode")` once and use `INK`, `INK2` and `GRID` from the table above. Objective 2 wraps this in `tokens()`; reuse that pattern instead of hard-coding light colors.
- **One style function.** Apply fonts, colors, and padding in one place (Objective 2 `_style()`): transparent background, no view border, title `15 px` weight 600 anchored left, subtitle `12 px`, axis titles `13 px`, labels `12 px`.
- **Fixed category colors.** A category keeps its color under every filter. Year: 2018 blue, 2019 orange. Time of day: Day yellow, Night blue. Land use: built-up red `#ec4647`, fields yellow `#f2a600`, forest green `#008a17`, plantations blue `#257de0`, unclassified grey `#8a8a8a`.
- **Titles say what is plotted.** Objective 1: `Segments by time of day and study year`, `Duration (h) distribution`. Objective 2: `Share of movement by land-use category`, `Segment duration`. Put the reading rule in the subtitle, such as `Log scale (each step is 10x larger)`.
- **Box plots.** Box = 25th to 75th percentile, dark tick = median, whiskers as stated in the caption. Put the category on the y axis and the measure on the x axis. List every percentile in the tooltip with its unit, for example `Median (km/h)`.
- **Direct labels.** Bar values go above or inside the bar in `INK`. In stacked bars, label only slices of 6% or more, using dark ink on yellow and light grey.
- **Interaction.** Use hover highlighting and legend click-to-filter (Objective 1), or tooltips (Objective 2). Do not add widgets for chart interaction.
- **Accessibility.** Pass `alt="<chart type> of <measure> by <group>."` to `st.altair_chart`.

### Data and speed

- Load data with the shared loaders (`load_tracks()`, `load_records()`) and cache every aggregation with `@st.cache_data`. Plot aggregated tables, not millions of raw rows.
- Keep source field names (`Duration_h`, `Length_km`, `Speed_km_h`, `DayNight`, `LU`) in code. Convert units only for display, and name the unit on the axis (`Duration (min)`).
- Keep IDs separate by study year (`2018:G001`, `2019:G_II_001`).

### Differences still open between Objectives 1 and 2

Both pages follow the pattern above, but these details still differ. Pick one before copying to a new page.

| Detail | Objective 1 | Objective 2 | Use on new pages |
|---|---|---|---|
| Chart frame | No border | Each chart in `st.container(border=True)` | Choose one for all pages |
| Box plot whiskers | 1.5 × IQR, log x axis, mean diamond | 5th to 95th percentile, linear x axis | State the rule in the caption either way |
| Chart styling | Set on each chart | One `_style()` function | One function |

## Teammate page checklist

Apply the general rules above to every page, plus these page-specific changes:

- **1. Day and night mobility (`1_Day_Night_Mobility.py`)**
  - Remove the search box and combine into one page.
  - Remove cumulative charts and per-person averages.
- **2. Land-use map (`2_Land_Use_Map.py`)**
  - Align colors with the baseline palette (dark ink on yellow stacked bar labels).
  - Use `page_header()`, `caveat()`, and `require_datasets()`, with **Study period** and **Time of day** filters only.
  - Responsive scrollable layout (no `100vh` CSS lock): full-width share bar, full-width map with wrapping horizontal key, and 3 box plots.
- **3. Participant profiles (`3_Participants.py`)**
  - Keep the 2 cohort distribution plots by study period.
  - Update the section *Why exposure normalization matters for cross-participant comparisons* to strengthen the research explanation.
- **4. Data quality (`4_Data_Quality.py`)**
  - Use **Study period** only (no **Time of day** filter, since accuracy tests, questionnaires, and cross-day tracking gaps are not split by day or night).
  - Keep positional accuracy plots.
  - Replace the tracking coverage plot with a clearer view of untracked duration.
  - Revise questionnaire wording for clarity.

## Before merging a page

- Only **Study period** and **Time of day** filters remain (no extra buttons), except the map-only category pills on Objective 2.
- The filter row matches the **Filter row** rules: `required=True` on both controls, pinned with `sticky_filters()`, and checked by scrolling to the last chart and clicking a filter.
- Colors match the Objective 1 baseline palette and adapt to `night_mode`.
- Both axes are labeled in sentence case using `Measure (unit)` with no clipped titles or labels (check with the sidebar open).
- No double parentheses in chart titles, axis titles, or tooltips; log-spaced axes note `using log scale` in the chart title.
- No nested cards, no filler KPI subtitles, no em-dashes or en-dashes, no emojis in headings, and KPI boxes share one height with single-line numbers.
- Text-heavy tables are visible under a clear heading, unboxed (no `.table-wrap` or `st.expander`), and wrap cleanly without cut-off sentences.
