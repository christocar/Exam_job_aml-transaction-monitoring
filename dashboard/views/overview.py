"""Overview view: what the rules look for and how well they perform."""

import pandas as pd
import streamlit as st

import formatting as fmt
import ui


def render(
    c: dict, lang: str, risk: pd.DataFrame, evaluation: pd.DataFrame, combinations: pd.DataFrame
) -> None:
    """Draw the overview. Uses all flagged accounts, not the sidebar filters."""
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
    counts = risk["risk_level"].value_counts()
    labels = [c["metric_flagged"], c["metric_high"], c["metric_medium"], c["metric_low"]]
    values = [len(risk), counts.get("High", 0), counts.get("Medium", 0), counts.get("Low", 0)]
    for column, label, value in zip(st.columns(4), labels, values):
        column.metric(label, fmt.fmt_int(int(value), lang), border=True)

    st.subheader(c["per_rule_header"])
    per_rule = pd.DataFrame(
        {
            c["col_reason"]: [rule["label"][lang] for rule in fmt.RULES.values()],
            c["col_accounts"]: [int(risk[col].sum()) for col in fmt.RULES],
        }
    ).set_index(c["col_reason"])
    st.bar_chart(per_rule, color=ui.DATA_GREY, horizontal=True)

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

    st.subheader(c["combo_header"])
    st.caption(c["combo_caption"])
    levels = fmt.RISK_LEVEL_LABELS[lang]
    combo_values = [
        combinations["rule_combination"].map(lambda value: fmt.combination_label(value, lang)),
        combinations["flagged_accounts"].map(lambda v: fmt.fmt_int(v, lang)),
        combinations["precision"].map(lambda v: fmt.fmt_per_hundred(v, lang)),
        combinations["lift"].map(lambda v: fmt.fmt_times(v, lang)),
        combinations["risk_level"].map(levels),
    ]
    combo_display = pd.DataFrame(dict(zip(c["combo_cols"], combo_values)))
    st.dataframe(combo_display, hide_index=True, width="stretch")
    