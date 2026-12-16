"""AML transaction monitoring dashboard.

Streamlit app for business users without a technical background.
Shows flagged accounts, why they were flagged and how good each
detection rule is. All account holders are pseudonymized and all
account numbers are masked. Navigation is a segmented control, so the
sidebar filters are shown only on the views they apply to. The user can
switch between Swedish and English in the header; all texts live in
content.py and formatting.py.
"""

import html
from functools import partial

import pandas as pd
import streamlit as st

import content
import data
import formatting as fmt

GREEN = "#1B7F3B"
# Neutral colour for data marks (bars), so that green stays reserved for
# the brand and for things the user can click.
DATA_GREY = "#5F6B66"
# Muted status colours for risk levels (background, text). They match the
# red and orange status colours in .streamlit/config.toml and meet WCAG AA.
RISK_STYLE = {"High": ("#FCE8E6", "#912018"), "Medium": ("#FDF0DF", "#93370D")}
RISK_BADGE = {"High": ("red", ":material/warning:"), "Medium": ("orange", ":material/info:")}

# Horizontal padding of the page. The header band uses the same value as
# a negative margin, so that it reaches the edges of the main area.
PAGE_PADDING = "3rem"

# Widget state is kept in session state. This lets the filters survive
# views where they are hidden (Streamlit otherwise drops the state of
# widgets that are not drawn in a run) and lets the language be read
# before the language control is drawn. Defaults are set here instead of
# on the widgets, because a widget may not have both a default and a
# value set through session state.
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
for key, default in STATE_DEFAULTS.items():
    st.session_state[key] = st.session_state.get(key, default)

lang = fmt.LANGUAGES[st.session_state["language"]]
c = content.CONTENT[lang]
levels = fmt.RISK_LEVEL_LABELS[lang]

# Must be the first call that draws anything.
st.set_page_config(page_title=c["page_title"], layout="wide")

risk = data.load_account_risk()
evaluation = data.load_rule_evaluation()


def keep_language() -> None:
    """Callback that stops the language control from being deselected."""
    if st.session_state["language"] is None:
        st.session_state["language"] = st.session_state["last_language"]
    st.session_state["last_language"] = st.session_state["language"]


def app_header(title: str, caption: str) -> None:
    """Draw a full-width green header with the title and the language control.

    Streamlit's own top bar is coloured green too, so the band covers the
    whole top of the page. Texts are HTML-escaped.
    """
    st.html(
        f"""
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
    )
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
                on_change=keep_language,
                label_visibility="collapsed",
                width="stretch",
            )


app_header(c["title"], c["caption"])


def go_to(view: str) -> None:
    """Callback for buttons that switch view."""
    st.session_state["view"] = view


view = st.segmented_control(
    "Navigation",
    list(c["views"]),
    format_func=lambda key: c["views"][key],
    key="view",
    label_visibility="collapsed",
    width="stretch",
)
view = view or "start"

# ---------- Filters (only where they apply) ----------

filtered = risk
if view in ("accounts", "detail"):
    st.sidebar.header(c["filter_header"])
    st.sidebar.caption(c["filter_caption"])
    # Options are language-independent codes, so selections survive a language switch.
    selected_levels = st.sidebar.multiselect(
        c["filter_level"], list(levels),
        format_func=levels.get, key="filter_levels",
    )
    selected_rules = st.sidebar.multiselect(
        c["filter_rule"], list(fmt.RULES),
        format_func=lambda col: fmt.RULES[col]["label"][lang], key="filter_rules",
    )
    entity_types = st.sidebar.multiselect(
        c["filter_entity"], sorted(risk["entity_type"].unique()),
        help=c["filter_entity_help"], key="filter_entities",
    )
    bank_search = st.sidebar.text_input(c["filter_bank"], key="filter_bank")

    filtered = filtered[filtered["risk_level"].isin(selected_levels)]
    filtered = filtered[filtered[selected_rules].any(axis=1)] if selected_rules else filtered.iloc[0:0]
    if entity_types:
        filtered = filtered[filtered["entity_type"].isin(entity_types)]
    if bank_search:
        filtered = filtered[filtered["bank_name"].str.contains(bank_search, case=False, na=False)]
    filtered = filtered.sort_values(["risk_score", "account_ref"], ascending=[False, True])


def card_grid(items, columns: int) -> None:
    """Draw (icon, title, text) items as bordered cards, a fixed number per row."""
    for start in range(0, len(items), columns):
        row_items = items[start:start + columns]
        for index, (column, (icon, title, text)) in enumerate(zip(st.columns(columns), row_items)):
            with column, st.container(border=True, height="stretch", key=f"card_{icon}_{start + index}"):
                st.markdown(f"**:material/{icon}: {title}**")
                st.markdown(text)


# ---------- Start ----------

if view == "start":
    st.header(c["start_header"], anchor=False)
    st.markdown(c["start_lead"])

    for column, (value, label, source) in zip(st.columns(3), c["start_metrics"]):
        column.metric(label, value, help=source, border=True, height="stretch")
    with st.expander(c["scale_expander"]):
        for line in c["start_scale"]:
            st.markdown(f"- {line}")

    st.subheader(f":material/route: {c['principle_header']}", anchor=False, divider="gray")
    st.markdown(c["principle_intro"])
    card_grid(c["principle_steps"], columns=3)
    st.info(c["principle_note"], icon=":material/search:")

    st.subheader(f":material/groups: {c['affected_header']}", anchor=False, divider="gray")
    card_grid(c["affected"], columns=3)

    st.subheader(f":material/lightbulb: {c['why_header']}", anchor=False, divider="gray")
    card_grid(c["why_tools"], columns=2)

    st.subheader(f":material/database: {c['data_header']}", anchor=False, divider="gray")
    for line in c["data_points"]:
        st.markdown(f"- {line}")
    st.button(c["data_more_button"], on_click=go_to, args=("about",), icon=":material/info:")

    with st.expander(c["sources_header"]):
        for title, url in content.SOURCES:
            st.markdown(f"- [{title}]({url})")

    with st.container(border=True, key="card_cta"):
        st.markdown(f"**{c['cta_text']}**")
        st.button(
            c["cta_button"], on_click=go_to, args=("overview",),
            type="primary", icon=":material/arrow_forward:",
        )

# ---------- Overview ----------

if view == "overview":
    with st.expander(c["levels_expander"]):
        st.markdown(c["levels_text"])

    st.subheader(c["looking_for"])
    for index, (column, explanation) in enumerate(zip(st.columns(3), fmt.RULE_EXPLANATIONS[lang])):
        with column, st.container(border=True, key=f"card_rule_{index}"):
            st.markdown(f"#### {explanation['label']}")
            st.markdown(explanation["meaning"])
            st.code(explanation["example"], language=None)
            st.markdown(f"**{c['why_suspicious']}** {explanation['why']}")

    st.subheader(c["status_header"])
    col1, col2, col3 = st.columns(3)
    col1.metric(c["metric_flagged"], fmt.fmt_int(len(risk), lang), border=True)
    col2.metric(c["metric_high"], fmt.fmt_int(int((risk["risk_level"] == "High").sum()), lang), border=True)
    col3.metric(c["metric_medium"], fmt.fmt_int(int((risk["risk_level"] == "Medium").sum()), lang), border=True)

    st.subheader(c["per_rule_header"])
    per_rule = pd.DataFrame(
        {
            c["col_reason"]: [rule["label"][lang] for rule in fmt.RULES.values()],
            c["col_accounts"]: [int(risk[col].sum()) for col in fmt.RULES],
        }
    ).set_index(c["col_reason"])
    st.bar_chart(per_rule, color=DATA_GREY, horizontal=True)

    st.subheader(c["eval_header"])
    st.caption(c["eval_caption"])
    eval_values = [
        evaluation["rule_name"].map(lambda name: fmt.rule_label_by_name(name, lang)),
        evaluation["flagged_accounts"].map(lambda v: fmt.fmt_int(v, lang)),
        evaluation["precision"].map(lambda v: fmt.fmt_per_hundred(v, lang)),
        evaluation["pattern_recall"].map(lambda v: fmt.fmt_per_hundred(v, lang)),
        evaluation["lift"].map(lambda v: fmt.fmt_times(v, lang)),
    ]
    eval_display = pd.DataFrame(dict(zip(c["eval_cols"], eval_values)))
    st.dataframe(eval_display, hide_index=True, width="stretch")

# ---------- Flagged accounts ----------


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


if view == "accounts":
    for column, label, value in zip(
        st.columns(3),
        c["accounts_summary"],
        [
            len(filtered),
            int((filtered["risk_level"] == "High").sum()),
            int((filtered["risk_level"] == "Medium").sum()),
        ],
    ):
        column.metric(label, fmt.fmt_int(value, lang), border=True)

    cols = c["accounts_cols"]
    accounts_display = pd.DataFrame(
        {
            cols["risk_level"]: filtered["risk_level"].map(levels),
            cols["account"]: filtered["account_ref"],
            cols["reasons"]: filtered.apply(lambda row: fmt.rule_labels(row, lang), axis=1)
            if len(filtered) else [],
            cols["receivers"]: filtered["fan_out_receivers"],
            cols["senders"]: filtered["fan_in_senders"],
            cols["cycle"]: filtered["shortest_cycle_length"],
            cols["bank"]: filtered["bank_name"],
            cols["type"]: filtered["entity_type"],
            cols["account_number"]: filtered["account_id_masked"],
        }
    )
    st.session_state["account_order"] = filtered["account_ref"].tolist()

    st.caption(c["accounts_hint"])
    table_key = f"accounts_table_{st.session_state['table_version']}"
    bar_max = {
        col: int(filtered[source].max()) if filtered[source].notna().any() else 1
        for col, source in [("receivers", "fan_out_receivers"), ("senders", "fan_in_senders")]
    }
    # Colour the risk level cells. The text label stays, so the meaning
    # does not depend on colour alone (colour-blind users).
    risk_css = {
        levels[code]: f"background-color: {bg}; color: {fg}; font-weight: 600"
        for code, (bg, fg) in RISK_STYLE.items()
    }
    styled = accounts_display.style.map(lambda v: risk_css.get(v, ""), subset=[cols["risk_level"]])
    st.dataframe(
        styled,
        hide_index=True,
        width="stretch",
        key=table_key,
        # st.dataframe has no args parameter, so the key is bound with partial.
        on_select=partial(open_selected_account, table_key),
        selection_mode="single-row",
        column_config={
            cols["reasons"]: st.column_config.ListColumn(cols["reasons"], width="large"),
            cols["receivers"]: st.column_config.ProgressColumn(
                cols["receivers"], help=c["accounts_help"]["receivers"],
                min_value=0, max_value=bar_max["receivers"], format="%d", color=DATA_GREY,
            ),
            cols["senders"]: st.column_config.ProgressColumn(
                cols["senders"], help=c["accounts_help"]["senders"],
                min_value=0, max_value=bar_max["senders"], format="%d", color=DATA_GREY,
            ),
            cols["cycle"]: st.column_config.NumberColumn(
                cols["cycle"], help=c["accounts_help"]["cycle"], format="%d",
            ),
        },
    )

    # utf-8-sig adds a byte order mark so that Excel shows å, ä and ö correctly.
    export = accounts_display.assign(**{cols["reasons"]: accounts_display[cols["reasons"]].str.join(", ")})
    st.download_button(
        c["download_label"],
        data=export.to_csv(index=False).encode("utf-8-sig"),
        file_name=c["download_file"],
        mime="text/csv",
        icon=":material/download:",
    )

# ---------- Account detail ----------

if view == "detail":
    if filtered.empty:
        st.info(c["no_match"])
    else:
        options = filtered["account_ref"].tolist()
        if st.session_state["selected_account"] not in options:
            st.session_state["selected_account"] = options[0]
        account_ref = st.selectbox(c["select_account"], options, key="selected_account")
        row = filtered.loc[filtered["account_ref"] == account_ref].iloc[0]

        badge_color, badge_icon = RISK_BADGE[row["risk_level"]]
        st.badge(f"{c['detail_metrics'][0]}: {levels[row['risk_level']]}", icon=badge_icon, color=badge_color)
        metric_values = [row["bank_name"], row["entity_type"], row["holder_ref"]]
        for column, label, value in zip(st.columns(3), c["detail_metrics"][1:], metric_values):
            column.metric(label, value, border=True)

        st.subheader(c["reasons_header"])
        for index, reason in enumerate(fmt.detailed_reasons(row, lang)):
            with st.container(border=True, key=f"card_reason_{index}"):
                st.markdown(f"#### {reason['title']}")
                st.markdown(f"**{c['reason_what']}:** {reason['what']}")
                st.markdown(f"**{c['reason_normal']}:** {reason['normal']}")
                st.markdown(f"**{c['reason_why']}:** {reason['why']}")

        st.subheader(c["transactions_header"])
        transactions = data.load_account_transactions(row["account_key"])
        transactions["direction"] = transactions["direction"].map(fmt.DIRECTION_LABELS[lang])
        st.caption(c["transactions_caption"].format(n=fmt.fmt_int(len(transactions), lang)))
        st.dataframe(
            transactions.rename(columns=c["transaction_cols"]),
            hide_index=True,
            width="stretch",
        )

# ---------- About the data ----------

if view == "about":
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

    st.subheader(c["expectations_header"])
    for line in c["expectations"]:
        st.markdown(f"- {line}")

    st.subheader(c["limitations_header"])
    for line in c["limitations"]:
        st.markdown(f"- {line}")