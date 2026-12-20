"""Start view: why transaction monitoring is needed.

Each section sits in an expander, so the page opens compact and the user
unfolds the parts they want to read. The page title, the lead text and
the key figures stay visible.
"""

import streamlit as st

import content
import state
import ui


def render(c: dict) -> None:
    """Draw the start page."""
    st.header(c["start_header"], anchor=False)
    st.markdown(c["start_lead"])

    for column, (value, label, source) in zip(st.columns(3), c["start_metrics"]):
        column.metric(label, value, help=source, border=True, height="stretch")
    with st.expander(c["scale_expander"]):
        for line in c["start_scale"]:
            st.markdown(f"- {line}")

    with st.expander(c["principle_header"], icon=":material/route:"):
        st.markdown(c["principle_intro"])
        ui.card_grid(c["principle_steps"], columns=3)
        st.info(c["principle_note"], icon=":material/search:")

    with st.expander(c["affected_header"], icon=":material/groups:"):
        ui.card_grid(c["affected"], columns=3)

    with st.expander(c["why_header"], icon=":material/lightbulb:"):
        ui.card_grid(c["why_tools"], columns=2)

    with st.expander(c["data_header"], icon=":material/database:"):
        for line in c["data_points"]:
            st.markdown(f"- {line}")
        st.button(c["data_more_button"], on_click=state.go_to, args=("about",), icon=":material/info:")

    with st.expander(c["live_header"], icon=":material/cable:"):
        st.markdown(c["live_intro"])
        ui.card_grid(c["live_steps"], columns=3)

    with st.expander(c["sources_header"]):
        for title, url in content.SOURCES:
            st.markdown(f"- [{title}]({url})")

    with st.container(border=True, key="card_cta"):
        st.markdown(f"**{c['cta_text']}**")
        st.button(
            c["cta_button"], on_click=state.go_to, args=("overview",),
            type="primary", icon=":material/arrow_forward:",
        )