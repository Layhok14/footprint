"""Small shared UI helpers: page headers and sticky filters."""

from __future__ import annotations

import streamlit as st


def page_header(objective: str, title: str, question: str) -> None:
    st.caption(f"Objective {objective}")
    st.title(title)
    st.markdown(f"**Question.** {question}")


def sticky_filters(key: str) -> None:
    """Pin the filter container with this key below the Streamlit header while the page scrolls.

    Use with ``st.container(border=True, key=key)`` around the Study period and Time of day buttons.
    """
    st.markdown(
        f"""<style>
        /* Pin the layout wrapper: the keyed block is exactly as tall as its wrapper, so it cannot stick itself. */
        [data-testid="stLayoutWrapper"]:has(> .st-key-{key}) {{
            position: sticky;
            top: 3.75rem;  /* height of the Streamlit header bar */
            z-index: 990;
            background-color: #ffffff;
        }}
        </style>""",
        unsafe_allow_html=True,
    )


def box_legend_html(whiskers: str = "", show_mean: bool = False) -> str:
    """Compact visual shape legend for box plots, shared across objective pages."""
    ink, ink2 = "#191919", "#5c646c"
    mean_item = (
        f'<span style="display:inline-flex;align-items:center;gap:6px">'
        f'<svg width="14" height="14"><polygon points="7,1 13,7 7,13 1,7" '
        f'fill="#ffffff" stroke="{ink}" stroke-width="1.4"/></svg>Mean</span>'
        if show_mean
        else ""
    )
    return (
        f'<div style="display:flex;flex-wrap:wrap;align-items:center;gap:6px 18px;'
        f'font-size:12px;color:{ink2};margin:0 0 8px 4px">'
        f'<span style="display:inline-flex;align-items:center;gap:6px">'
        f'<svg width="12" height="14"><line x1="6" y1="1" x2="6" y2="13" '
        f'stroke="{ink}" stroke-width="2.8"/></svg>Median</span>'
        f'{mean_item}'
        f'</div>'
    )


def planned(items: list[str]) -> None:
    st.subheader("Planned for this page")
    for item in items:
        st.markdown(f"- {item}")
    st.info("This page is scaffolded. Charts are added in the next pass.")
