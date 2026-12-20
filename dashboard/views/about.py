"""About the data view: source, contents, expectations and limitations.

The title and lead text stay visible. Each section below them sits in an
expander, so the page opens compact and the user unfolds the parts they
want to read.
"""

import pandas as pd
import streamlit as st

import ui


def render(c: dict) -> None:
    """Draw facts about the dataset and how to read the results."""
    st.header(c["about_header"], anchor=False)
    st.markdown(c["about_lead"])

    with st.expander(c["source_header"], icon=":material/description:"):
        st.markdown(c["source_text"])

    with st.expander(c["facts_header"], icon=":material/table_chart:"):
        st.dataframe(
            pd.DataFrame(c["dataset_facts"], columns=c["facts_cols"]),
            hide_index=True,
            width="stretch",
        )

    with st.expander(c["entity_header"], icon=":material/account_balance:"):
        st.dataframe(
            pd.DataFrame(c["entity_types"], columns=c["entity_cols"]),
            hide_index=True,
            width="stretch",
        )

    with st.expander(c["expectations_header"], icon=":material/lightbulb:"):
        ui.card_grid(c["expectations"], columns=2)

    with st.expander(c["limitations_header"], icon=":material/warning:"):
        ui.card_grid(c["limitations"], columns=3)