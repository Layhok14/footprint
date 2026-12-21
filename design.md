# Footprints Dashboard Design Guide

Rules for keeping every page in the Footprints dashboard clear, consistent, and readable for humans.

## Core principles

- **Keep it plain.** Use whitespace, headings, and typography instead of extra boxes, borders, or colored accents.
- **One control rule.** Only expose **Study period** (`All`, `2018`, `2019`) and **Day / night** (`All`, `Day`, `Night`) buttons where filtering is needed. Do not add extra search boxes, toggles, or nested tabs unless a task genuinely requires them.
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
- **Log-scale axes.** Match the axis title to the tick values. On a log-spaced axis showing raw units (`0.01`, `0.1`, `1`, `10`), label the axis `Measure (unit)` (e.g., `Duration (h)`) and explain the scale in plain words in the chart subtitle or caption: `"Log scale (each step is 10x larger)"`. Never stack parentheses like `Duration (h) (log scale)` or `Median (Duration (h))`. Only use `log10(Measure / unit)` if values themselves are pre-transformed.
- **Readable font sizes.** Use one scale across charts: title `15 px`, subtitle `12 px`, axis titles `13 px`, tick and legend labels `12 px`, direct annotations `12 px` (secondary labels like Q1/Q3 `11 px`).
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

- **Home (`0_Home.py`)**: About the dataset (top, with 2018 vs 2019 table), Overview information (4 equal-height KPI boxes), movement segment count charts (aligned titles/subtitles with `padding.top = 20`), Context (scope, measurements, categories, and key terms in a wrapped table), and Objectives list.
- **Objective pages (`1_` to `4_`)**: Follow the same palette, axis labels, and writing rules above. Keep controls minimal and group related visuals cleanly on one screen where possible.

## Teammate page checklist

Apply the general rules above to every page, plus these page-specific changes:

- **1. Day and night mobility (`1_Day_Night_Mobility.py`)**
  - Remove the search box and combine into one page.
  - Remove cumulative charts and per-person averages.
- **2. Land-use map (`2_Land_Use_Map.py`)**
  - Align colors with the baseline palette (dark ink on yellow stacked bar labels).
  - Use `page_header()`, `caveat()`, and `require_datasets()`, with **Study period** and **Day / night** filters only.
  - Responsive scrollable layout (no `100vh` CSS lock): full-width share bar, full-width map with wrapping horizontal key, and 3 box plots.
- **3. Participant profiles (`3_Participants.py`)**
  - Keep the 2 cohort distribution plots by study period.
  - Update the section *Why exposure normalization matters for cross-participant comparisons* to strengthen the research explanation.
- **4. Data quality (`4_Data_Quality.py`)**
  - Use **Study period** only (no **Day / night** filter, since accuracy tests, questionnaires, and cross-day tracking gaps are not split by day or night).
  - Keep positional accuracy plots.
  - Replace the tracking coverage plot with a clearer view of untracked duration.
  - Revise questionnaire wording for clarity.

## Before merging a page

- Only **Study period** and **Day / night** filters remain (no extra buttons).
- Colors match the Objective 1 baseline palette and adapt to `night_mode`.
- Both axes are labeled in sentence case using `Measure (unit)` with no clipped titles or labels (check with the sidebar open).
- No stacked parentheses in axis titles or tooltips; log-spaced axes note the scale in the subtitle or caption.
- No nested cards, no filler KPI subtitles, no em-dashes or en-dashes, no emojis in headings, and KPI boxes share one height with single-line numbers.
- Text-heavy tables are visible under a clear heading, unboxed (no `.table-wrap` or `st.expander`), and wrap cleanly without cut-off sentences.
