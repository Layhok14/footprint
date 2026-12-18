"""Small shared UI helpers: page headers, caveats and dataset status."""

from __future__ import annotations

import streamlit as st

from lib.data import file_status, missing_files


def page_header(objective: str, title: str, question: str) -> None:
    st.caption(f"Objective {objective}")
    st.title(title)
    st.markdown(f"**Question.** {question}")


def caveat() -> None:
    st.caption(
        "Unit of analysis: each row is one processed movement segment — "
        "not a person, not a trip, and not a raw GPS fix."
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
        .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
            background-color: #0e1117 !important;
            color: #fafafa !important;
        }
        [data-testid="stSidebar"], [data-testid="stSidebar"] > div {
            background-color: #161b22 !important;
            color: #fafafa !important;
        }
        [data-testid="stMetric"],
        [data-testid="stVerticalBlockBorderWrapper"],
        [data-testid="stExpander"] {
            background-color: #161b22 !important;
            border-color: #30363d !important;
        }
        input, textarea, [data-baseweb="input"] > div, [data-baseweb="select"] > div {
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
        .vega-embed, .vega-embed svg, .vega-embed canvas {
            background-color: transparent !important;
        }
        .stMarkdown, .stCaption, h1, h2, h3, h4, p, label, span {
            color: #fafafa;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def sidebar_status() -> None:
    with st.sidebar:
        night_mode = st.toggle("🌙 Night mode", key="night_mode")
        if night_mode:
            _apply_night_mode_css()
        st.divider()

        st.subheader("Dataset status")
        status = file_status()
        for _, row in status.iterrows():
            icon = "✅" if row["available"] else "❌"
            st.markdown(f"{icon} `{row['file']}`")

        missing = missing_files()
        if missing:
            st.warning(
                "Some files are missing. See **Dataset setup** on the home page.",
                icon="⚠️",
            )
        else:
            st.success("All dataset files found.", icon="✅")
