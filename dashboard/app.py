"""AML transaction monitoring dashboard: entry point.

Streamlit app for business users without a technical background.
Shows flagged accounts, why they were flagged and how good each
detection rule is. All account holders are pseudonymized and all
account numbers are masked.

This file only wires the app together: state, page config, header,
navigation, filters and which view to draw. The pieces live in:

- content.py      all texts in Swedish and English
- formatting.py   pure formatting helpers (unit tested)
- data.py         BigQuery access with caching
- state.py        session state, callbacks and sidebar filters
- ui.py           colours, CSS, header and layout helpers
- views/          one module per view, each with a render() function

Run from the repository root: uv run streamlit run dashboard/app.py
"""

import streamlit as st

import content
import data
import formatting as fmt
import state
import ui
from views import about, accounts, detail, overview, start

state.init_state()
lang = fmt.LANGUAGES[st.session_state["language"]]
c = content.CONTENT[lang]

# Must be the first call that draws anything.
st.set_page_config(page_title=c["page_title"], layout="wide")

risk = data.load_account_risk()
combinations = data.load_rule_combinations()
sensitivity = data.load_threshold_sensitivity()

ui.app_header(c["title"], c["caption"])

view = st.segmented_control(
    "Navigation",
    list(c["views"]),
    format_func=lambda key: c["views"][key],
    key="view",
    label_visibility="collapsed",
    width="stretch",
)
view = view or "start"

# The sidebar is only drawn on views with filters, so Streamlit hides it elsewhere.
filtered = state.sidebar_filters(risk, c, lang) if view in state.FILTERED_VIEWS else risk
entity_types = sorted(risk["entity_type"].unique())

if view == "start":
    start.render(c)
elif view == "overview":
    overview.render(c, lang, risk, combinations, sensitivity)
elif view == "accounts":
    accounts.render(c, lang, filtered, entity_types)
elif view == "detail":
    detail.render(c, lang, filtered, entity_types)
elif view == "about":
    about.render(c)
    