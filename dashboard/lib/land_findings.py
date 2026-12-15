"""Selection-aware conclusions for the land-use page."""

import streamlit as st

from .land_use import ALL_LAND_USES, MIN_PARTICIPANTS, composition, map_cells, participant_shares
from .transitions import selected_pairs


def render_findings(periods, day_night, summary):
    st.subheader("What do the recordings tell us?")
    st.caption("Uses the study period and day/night filters above. Comparisons use all categories, "
               "a five-ID map minimum and a 24-hour participant minimum, independent of settings in other tabs.")
    time = summary.loc[summary.hours.idxmax()]
    distance = summary.loc[summary.km.idxmax()]
    records = summary.loc[summary.records.idxmax()]
    with st.container(border=True):
        st.markdown("#### Time, distance and location")
        st.write(f"**{time.land_use.capitalize()}** accounts for the most recorded time ({time.hours_pct:.1f}%). "
                 f"**{distance.land_use.capitalize()}** leads in distance ({distance.km_pct:.1f}%). "
                 f"The most segment records appear in **{records.land_use}** ({records.records_pct:.1f}%).")
        cells, coverage = map_cells(periods, day_night, ALL_LAND_USES, MIN_PARTICIPANTS)
        if not cells.empty:
            leaders = cells.land_use.value_counts()
            st.write(f"**{leaders.index[0].capitalize()}** leads by hours in {leaders.iloc[0]:,} of "
                     f"{len(cells):,} visible cells. A category can lead in many cells and still account "
                     "for less total time than one concentrated in a few cells.")
        total = coverage["hidden_hours"] + coverage["shown_hours"]
        if total:
            st.caption(f"The map hides {coverage['hidden_cells']:,} cells containing "
                       f"{coverage['hidden_hours']/total:.1%} of mapped hours. These hours remain in the totals. "
                       "The grid measures observation coverage. It cannot establish physical land-use boundaries.")

    with st.container(border=True):
        st.markdown("#### How representative is the pooled share?")
        people = participant_shares(periods, day_night, 24)
        if not people.empty:
            by_category = people.groupby("land_use", observed=True)
            hours = by_category.recorded_hours.sum()
            pooled = hours / hours.sum() * 100
            median = by_category.share_pct.median()
            label = (pooled - median).abs().idxmax()
            st.write(f"Among {people.participant.nunique():,} eligible year × ID pairs, **{label}** shows "
                     f"the largest difference. It accounts for **{pooled[label]:.1f}%** of combined hours. "
                     f"The median individual share is **{median[label]:.1f}%**.")
            st.caption("Longer recordings have more influence on the pooled share. Differences can also reflect "
                       "variation across individuals. See Participants for the spread.")
        else:
            st.write("No IDs reach the 24-hour minimum.")
        mix = composition(periods, day_night)
        matched = mix.pivot(index=["period", "land_use"], columns="day_night",
                            values="share_pct").reindex(columns=["Day", "Night"]).dropna()
        if not matched.empty:
            gap = (matched.Day - matched.Night).abs()
            year, category = gap.idxmax()
            row = matched.loc[(year, category)]
            st.write(f"The largest within-period difference occurs in **{category}** in {year}. "
                     f"It accounts for {row.Day:.1f}% of daytime hours and {row.Night:.1f}% of nighttime hours.")
        else:
            st.caption("Select both Day and Night to compare their shares.")

    with st.container(border=True):
        st.markdown("#### Connections and GPS uncertainty")
        pairs, skipped = selected_pairs(periods, day_night)
        changes = pairs.loc[pairs.previous != pairs.following]
        counts = changes.groupby(["previous", "following"]).pairs.sum()
        if not counts.empty:
            origin, target = counts.idxmax()
            st.write(f"**{origin.capitalize()} → {target}** is the most frequent recorded change "
                     f"({counts.max():,} of {counts.sum():,}). Across all directions, "
                     f"{changes.reversals.sum():,} changes ({changes.reversals.sum()/counts.sum():.1%}) "
                     "complete an immediate return to the earlier label.")
        st.caption(f"Sequence checks excluded {skipped:,} discontinuities in the selected years before day/night filtering. "
                   "A quick return can reflect GPS error near a boundary or actual movement. "
                   "Consecutive labels cannot establish trips, destinations or intent.")
        unknown = summary.loc[summary.land_use.isin(["Unclassified (0)", "Missing LU"]), "records"]
        st.write(f"**{unknown.sum():,} segments** ({unknown.sum()/summary.records.sum():.2%}) lack a known land use. "
                 "They remain in the analysis. Participant groups and tracking coverage differ by year.")
