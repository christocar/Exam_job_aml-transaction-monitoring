"""Session state, callbacks and sidebar filters for the AML dashboard.

Widget state is kept in session state. This lets the filters survive
views where they are hidden (Streamlit otherwise drops the state of
widgets that are not drawn in a run) and lets the language be read
before the language control is drawn. Defaults are set here instead of
on the widgets, because a widget may not have both a default and a
value set through session state.
"""

import pandas as pd
import streamlit as st

import formatting as fmt

STATE_DEFAULTS = {
    "language": "Svenska",
    "last_language": "Svenska",
    "view": "start",
    "filter_levels": list(fmt.RISK_LEVEL_LABELS["sv"]),
    "filter_rules": list(fmt.RULES),
    "filter_entities": [],
    "filter_bank": "",
    "selected_account": None,
    "table_version": 0,
}

# Views that use the sidebar filters.
FILTERED_VIEWS = ("accounts", "detail")


def init_state() -> None:
    """Set defaults and keep existing values alive for this run."""
    for key, default in STATE_DEFAULTS.items():
        st.session_state[key] = st.session_state.get(key, default)


def keep_language() -> None:
    """Callback that stops the language control from being deselected."""
    if st.session_state["language"] is None:
        st.session_state["language"] = st.session_state["last_language"]
    st.session_state["last_language"] = st.session_state["language"]


def sync_entity_pills() -> None:
    """Callback for the type buttons in the account review.

    Copies their value to the sidebar filter, so that both controls show
    the same selection. Runs before the next script run, when the sidebar
    widget has not been drawn yet, so its value may be set.
    """
    st.session_state["filter_entities"] = st.session_state["entity_pills"]


def go_to(view: str) -> None:
    """Callback for buttons that switch view."""
    st.session_state["view"] = view


def open_selected_account(table_key: str) -> None:
    """Callback for a row click in the account list: open that account for review.

    The table key gets a new suffix so that the list starts without a
    selected row the next time it is shown.
    """
    rows = st.session_state[table_key].selection.rows
    if rows:
        st.session_state["selected_account"] = st.session_state["account_order"][rows[0]]
        st.session_state["view"] = "detail"
        st.session_state["table_version"] += 1


def sidebar_filters(risk: pd.DataFrame, c: dict, lang: str) -> pd.DataFrame:
    """Draw the filters in the sidebar and return the filtered, sorted accounts."""
    levels = fmt.RISK_LEVEL_LABELS[lang]
    st.sidebar.header(c["filter_header"])
    st.sidebar.caption(c["filter_caption"])
    # Options are language-independent codes, so selections survive a language switch.
    selected_levels = st.sidebar.multiselect(
        c["filter_level"], list(levels),
        format_func=levels.get, key="filter_levels", placeholder=c["filter_placeholder"],
    )
    selected_rules = st.sidebar.multiselect(
        c["filter_rule"], list(fmt.RULES),
        format_func=lambda col: fmt.RULES[col]["label"][lang], key="filter_rules",
        placeholder=c["filter_placeholder"],
    )
    entity_types = st.sidebar.multiselect(
        c["filter_entity"], sorted(risk["entity_type"].unique()),
        format_func=lambda value: fmt.entity_type_label(value, lang),
        help=c["filter_entity_help"], key="filter_entities",
        placeholder=c["filter_entity_placeholder"],
    )
    bank_search = st.sidebar.text_input(c["filter_bank"], key="filter_bank")

    filtered = risk[risk["risk_level"].isin(selected_levels)]
    filtered = filtered[filtered[selected_rules].any(axis=1)] if selected_rules else filtered.iloc[0:0]
    if entity_types:
        filtered = filtered[filtered["entity_type"].isin(entity_types)]
    if bank_search:
        filtered = filtered[filtered["bank_name"].str.contains(bank_search, case=False, na=False)]
    # priority_rank comes from dbt: highest expected hit rate first, then the strongest signal.
    return filtered.sort_values("priority_rank")
    