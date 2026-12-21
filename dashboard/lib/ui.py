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


def planned(items: list[str]) -> None:
    st.subheader("Planned for this page")
    for item in items:
        st.markdown(f"- {item}")
    st.info("This page is scaffolded. Charts are added in the next pass.")
