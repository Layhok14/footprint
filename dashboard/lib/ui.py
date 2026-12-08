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


def sidebar_status() -> None:
    with st.sidebar:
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
