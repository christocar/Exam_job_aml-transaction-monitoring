"""Start view: why transaction monitoring is needed."""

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

    st.subheader(f":material/route: {c['principle_header']}", anchor=False, divider="gray")
    st.markdown(c["principle_intro"])
    ui.card_grid(c["principle_steps"], columns=3)
    st.info(c["principle_note"], icon=":material/search:")

    st.subheader(f":material/groups: {c['affected_header']}", anchor=False, divider="gray")
    ui.card_grid(c["affected"], columns=3)

    st.subheader(f":material/lightbulb: {c['why_header']}", anchor=False, divider="gray")
    ui.card_grid(c["why_tools"], columns=2)

    st.subheader(f":material/database: {c['data_header']}", anchor=False, divider="gray")
    for line in c["data_points"]:
        st.markdown(f"- {line}")
    st.button(c["data_more_button"], on_click=state.go_to, args=("about",), icon=":material/info:")

    st.subheader(f":material/cable: {c['live_header']}", anchor=False, divider="gray")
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