"""About the data view: source, contents, expectations and limitations."""

import pandas as pd
import streamlit as st

import ui


def render(c: dict) -> None:
    """Draw facts about the dataset and how to read the results."""
    st.subheader(c["source_header"])
    st.markdown(c["source_text"])

    st.subheader(c["facts_header"])
    st.dataframe(
        pd.DataFrame(c["dataset_facts"], columns=c["facts_cols"]),
        hide_index=True,
        width="stretch",
    )

    st.subheader(c["entity_header"])
    st.dataframe(
        pd.DataFrame(c["entity_types"], columns=c["entity_cols"]),
        hide_index=True,
        width="stretch",
    )

    st.subheader(f":material/lightbulb: {c['expectations_header']}", anchor=False, divider="gray")
    ui.card_grid(c["expectations"], columns=2)

    st.subheader(f":material/warning: {c['limitations_header']}", anchor=False, divider="gray")
    ui.card_grid(c["limitations"], columns=3)
    