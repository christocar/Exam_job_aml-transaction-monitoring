"""Shared look and feel for the AML dashboard.

Colour constants, the global CSS, the green page header and reusable
layout helpers. Views import from here so that the visual language stays
consistent. The theme colours themselves live in .streamlit/config.toml.
"""

import html

import streamlit as st

import formatting as fmt
import state

GREEN = "#1B7F3B"
# Neutral colour for data marks (bars), so that green stays reserved for
# the brand and for things the user can click.
DATA_GREY = "#5F6B66"
# Muted status colours for risk levels (background, text). They match the
# red and orange status colours in .streamlit/config.toml and meet WCAG AA.
# Low is neutral grey: it is still flagged, but can wait.
RISK_STYLE = {
    "High": ("#FCE8E6", "#912018"),
    "Medium": ("#FDF0DF", "#93370D"),
    "Low": ("#EEF0EF", "#3F4643"),
    "Hub": ("#EFEAF7", "#4A3A75"),  # violet: a different kind of account, not a risk level
}
RISK_BADGE = {
    "High": ("red", ":material/warning:"),
    "Medium": ("orange", ":material/info:"),
    "Low": ("gray", ":material/arrow_downward:"),
    "Hub": ("violet", ":material/hub:"),
}

# Horizontal padding of the page. The header band uses the same value as
# a negative margin, so that it reaches the edges of the main area.
PAGE_PADDING = "3rem"

CSS = f"""
<style>
[data-testid="stHeader"] {{ background: {GREEN}; }}
[data-testid="stHeader"] button, [data-testid="stHeader"] a {{ color: #FFFFFF; }}
[data-testid="stMainBlockContainer"] {{
  padding: 3.75rem {PAGE_PADDING} 4rem; max-width: none;
}}
.st-key-app_header {{
  background: {GREEN}; color: #FFFFFF;
  width: calc(100% + 2 * {PAGE_PADDING}) !important; max-width: none !important;
  margin: 0 -{PAGE_PADDING}; padding: 0.5rem {PAGE_PADDING} 1.75rem;
}}
/* Cards: white surfaces on the light grey page background. */
[data-testid="stMetric"], [data-testid="stExpander"] details, [class*="st-key-card"],
[data-testid="stMainBlockContainer"] [data-testid="stButtonGroup"] button:not([aria-checked="true"]) {{
  background: #FFFFFF;
}}
/* Soft elevation on cards, a little stronger on hover. */
[data-testid="stMetric"], [class*="st-key-card"] {{
  box-shadow: 0 1px 2px rgba(16, 24, 20, 0.06), 0 1px 3px rgba(16, 24, 20, 0.08);
  transition: box-shadow 0.15s ease, transform 0.15s ease;
}}
[data-testid="stMetric"]:hover, [class*="st-key-card"]:hover {{
  box-shadow: 0 4px 12px rgba(16, 24, 20, 0.12);
  transform: translateY(-1px);
}}
/* Section headings are expanders: larger, bolder and with a green icon,
   so that they read as headings and as something to click. */
[data-testid="stExpander"] details {{
  box-shadow: 0 1px 2px rgba(16, 24, 20, 0.06), 0 1px 3px rgba(16, 24, 20, 0.08);
}}
[data-testid="stExpander"] summary {{ padding-top: 0.9rem; padding-bottom: 0.9rem; }}
[data-testid="stExpander"] summary p {{ font-size: 1.2rem; font-weight: 600; }}
[data-testid="stExpander"] summary [data-testid="stIconMaterial"] {{
  color: {GREEN}; font-size: 1.5rem;
}}
[data-testid="stExpander"] summary:hover p {{ color: {GREEN}; }}
/* Captions: slightly darker grey for better contrast. */
[data-testid="stCaptionContainer"] {{ color: #4F5652; opacity: 1; }}
/* Selected filter values: light green chips instead of solid green. */
[data-testid="stMultiSelectTagsContainer"] [data-tag] {{
  background: #E6F2EA !important; color: #14532D !important;
}}
[data-testid="stMultiSelectTagsContainer"] [data-tag] * {{ color: #14532D !important; }}
.st-key-app_header .app-title {{ font-size: 2.25rem; font-weight: 700; line-height: 1.2; }}
.st-key-app_header .app-caption {{ font-size: 0.95rem; opacity: 0.9; margin-top: 0.4rem; }}
.st-key-app_header button {{
  background: transparent !important; color: #FFFFFF !important;
  border-color: rgba(255, 255, 255, 0.6) !important;
}}
.st-key-app_header button p {{ color: inherit; }}
.st-key-app_header button[aria-checked="true"] {{
  background: #FFFFFF !important; color: {GREEN} !important;
  border-color: #FFFFFF !important; font-weight: 600;
}}
</style>
"""


def app_header(title: str, caption: str) -> None:
    """Draw a full-width green header with the title and the language control.

    Streamlit's own top bar is coloured green too, so the band covers the
    whole top of the page. Texts are HTML-escaped.
    """
    st.html(CSS)
    with st.container(key="app_header"):
        title_col, language_col = st.columns([5, 1], vertical_alignment="center")
        with title_col:
            st.html(
                f'<div class="app-title">{html.escape(title)}</div>'
                f'<div class="app-caption">{html.escape(caption)}</div>'
            )
        with language_col:
            st.segmented_control(
                "Språk / Language",
                list(fmt.LANGUAGES),
                key="language",
                on_change=state.keep_language,
                label_visibility="collapsed",
                width="stretch",
            )


def card_grid(items, columns: int) -> None:
    """Draw (icon, title, text) items as bordered cards, a fixed number per row."""
    for start in range(0, len(items), columns):
        row_items = items[start:start + columns]
        for index, (column, (icon, title, text)) in enumerate(zip(st.columns(columns), row_items)):
            with column, st.container(border=True, height="stretch", key=f"card_{icon}_{start + index}"):
                st.markdown(f"**:material/{icon}: {title}**")
                st.markdown(text)


def type_pills(c: dict, lang: str, entity_types: list[str]) -> None:
    """Buttons for choosing account holder types, placed above the content.

    They mirror the sidebar filter: the buttons are set from it before they
    are drawn, and a click copies the choice back (state.sync_entity_pills).
    ``entity_types`` are all types in the data, so the buttons never change.
    """
    st.session_state["entity_pills"] = st.session_state["filter_entities"]
    st.pills(
        c["type_pills_label"],
        entity_types,
        selection_mode="multi",
        format_func=lambda value: fmt.entity_type_label(value, lang),
        key="entity_pills",
        on_change=state.sync_entity_pills,
        help=c["type_pills_help"],
    )