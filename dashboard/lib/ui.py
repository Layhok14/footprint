"""Small shared UI helpers: page headers, caveats and sidebar controls."""

from __future__ import annotations

import streamlit as st


def page_header(objective: str, title: str, question: str) -> None:
    st.caption(f"Objective {objective}")
    st.title(title)
    st.markdown(f"**Question.** {question}")


def sticky_filters(key: str) -> None:
    """Pin the filter container with this key below the Streamlit header while the page scrolls.

    Use with ``st.container(border=True, key=key)`` around the Study period and Day / night buttons.
    """
    background = "#0e1117" if st.session_state.get("night_mode") else "#ffffff"
    st.markdown(
        f"""<style>
        /* Pin the layout wrapper: the keyed block is exactly as tall as its wrapper, so it cannot stick itself. */
        [data-testid="stLayoutWrapper"]:has(> .st-key-{key}) {{
            position: sticky;
            top: 3.75rem;  /* height of the Streamlit header bar */
            z-index: 990;
            background-color: {background};
        }}
        </style>""",
        unsafe_allow_html=True,
    )


def planned(items: list[str]) -> None:
    st.subheader("Planned for this page")
    for item in items:
        st.markdown(f"- {item}")
    st.info("This page is scaffolded. Charts are added in the next pass.")


def _apply_night_mode_css() -> None:
    st.markdown(
        """
        <style>
        :root {
            color-scheme: dark;
            --text-color: #fafafa;
            --background-color: #0e1117;
            --secondary-background-color: #161b22;
            --border-color: #30363d;
        }
        html, body, .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        [data-testid="stMainBlockContainer"],
        [data-testid="stHeader"],
        [data-testid="stToolbar"],
        [data-testid="stBottom"] {
            background-color: #0e1117 !important;
            color: #fafafa !important;
        }
        [data-testid="stSidebar"],
        [data-testid="stSidebar"] > div,
        [data-testid="stSidebarContent"] {
            background-color: #161b22 !important;
            border-right: 1px solid #30363d !important;
            color: #fafafa !important;
        }
        [data-testid="stSidebarNavLink"] {
            color: #b0b8c4 !important;
            border-radius: 6px !important;
            text-decoration: none !important;
        }
        [data-testid="stSidebarNavLink"]:hover,
        [data-testid="stSidebarNavLink"][aria-current="page"] {
            background-color: #21262d !important;
            color: #fafafa !important;
            text-decoration: none !important;
        }
        [data-testid="stSidebarNavLink"] span,
        [data-testid="stSidebarNavLink"] a {
            color: inherit !important;
            text-decoration: none !important;
        }
        [data-testid="stSidebarCollapseButton"],
        [data-testid="stSidebarCollapseButton"] button,
        [data-testid="stExpandSidebarButton"],
        [data-testid="stExpandSidebarButton"] button,
        [data-testid="collapsedControl"],
        [data-testid="collapsedControl"] button,
        header button[data-testid="stBaseButton-headerNoPadding"],
        [data-testid="stHeader"] button[data-testid="stBaseButton-headerNoPadding"] {
            background-color: #21262d !important;
            border: 1px solid #4d5661 !important;
            border-radius: 6px !important;
            color: #fafafa !important;
            opacity: 1 !important;
        }
        [data-testid="stSidebarCollapseButton"]:hover,
        [data-testid="stSidebarCollapseButton"] button:hover,
        [data-testid="stExpandSidebarButton"]:hover,
        [data-testid="stExpandSidebarButton"] button:hover,
        [data-testid="collapsedControl"]:hover,
        [data-testid="collapsedControl"] button:hover,
        header button[data-testid="stBaseButton-headerNoPadding"]:hover,
        [data-testid="stHeader"] button[data-testid="stBaseButton-headerNoPadding"]:hover {
            background-color: #30363d !important;
            border-color: #8b949e !important;
            color: #ffffff !important;
        }
        [data-testid="stSidebarCollapseButton"] *,
        [data-testid="stExpandSidebarButton"] *,
        [data-testid="collapsedControl"] *,
        header button[data-testid="stBaseButton-headerNoPadding"] *,
        [data-testid="stHeader"] button[data-testid="stBaseButton-headerNoPadding"] *,
        [data-testid="stHeader"] [data-testid="stIconMaterial"],
        [data-testid="stSidebar"] [data-testid="stIconMaterial"] {
            color: #fafafa !important;
            fill: #fafafa !important;
            stroke: #fafafa !important;
            opacity: 1 !important;
        }
        [data-testid="stMetric"],
        [data-testid="stVerticalBlockBorderWrapper"],
        [data-testid="stExpander"] {
            background-color: #161b22 !important;
            border-color: #30363d !important;
        }
        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary span {
            color: #fafafa !important;
        }
        [data-testid="stPageLink-NavLink"] {
            background-color: #161b22 !important;
            border: 1px solid #30363d !important;
            border-radius: 6px !important;
            color: #fafafa !important;
        }
        [data-testid="stPageLink-NavLink"]:hover {
            background-color: #21262d !important;
            border-color: #5c646c !important;
        }
        [data-testid="stPageLink-NavLink"] p,
        [data-testid="stPageLink-NavLink"] span {
            color: #fafafa !important;
        }
        code, pre {
            background-color: #21262d !important;
            color: #e6edf3 !important;
            border: 1px solid #30363d !important;
            border-radius: 4px !important;
        }
        a, .stMarkdown a {
            color: #6eb2ff !important;
        }
        [data-testid="stAlert"] {
            background-color: #161b22 !important;
            border: 1px solid #30363d !important;
            color: #fafafa !important;
        }
        [data-testid="stAlert"] p,
        [data-testid="stAlert"] span {
            color: #fafafa !important;
        }
        input, textarea,
        [data-baseweb="input"] > div,
        [data-baseweb="select"] > div {
            background-color: #0d1117 !important;
            color: #fafafa !important;
            border-color: #30363d !important;
        }
        [data-baseweb="button-group"] button {
            background-color: #161b22 !important;
            color: #fafafa !important;
            border-color: #30363d !important;
        }
        [data-baseweb="button-group"] button[aria-pressed="true"],
        [data-baseweb="button-group"] button[kind="primary"] {
            background-color: #257de0 !important;
            border-color: #257de0 !important;
            color: #ffffff !important;
        }
        [data-baseweb="tab-list"] {
            background-color: transparent !important;
        }
        [data-baseweb="tab"] {
            color: #b0b8c4 !important;
        }
        [data-baseweb="tab"][aria-selected="true"] {
            color: #fafafa !important;
        }
        .stMarkdown, .stMarkdown p, .stMarkdown li, .stMarkdown strong,
        h1, h2, h3, h4, h5, h6, label {
            color: #fafafa !important;
        }
        .stCaption, [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {
            color: #b0b8c4 !important;
        }
        [data-testid="stToolbar"] button,
        [data-testid="stHeader"] button {
            color: #fafafa !important;
        }
        .vega-embed, .vega-embed svg, .vega-embed canvas {
            background-color: transparent !important;
        }
        #vg-tooltip-element {
            background-color: #161b22 !important;
            color: #fafafa !important;
            border: 1px solid #30363d !important;
        }
        #vg-tooltip-element table td.key {
            color: #b0b8c4 !important;
        }
        #vg-tooltip-element table td.value {
            color: #fafafa !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def sidebar_status() -> None:
    with st.sidebar:
        night_mode = st.toggle("Night mode", key="night_mode")
        if night_mode:
            _apply_night_mode_css()
