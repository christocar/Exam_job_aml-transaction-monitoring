"""Overview view: what the rules look for and how well they perform.

The title and lead text stay visible. Each section below them sits in an
expander, so the page opens compact and the user unfolds the parts they
want to read.
"""

import pandas as pd
import streamlit as st

import formatting as fmt
import ui


def render(
    c: dict,
    lang: str,
    risk: pd.DataFrame,
    combinations: pd.DataFrame,
    sensitivity: pd.DataFrame,
) -> None:
    """Draw the overview. Uses all flagged accounts, not the sidebar filters.

    Per-rule figures (flagged accounts, hit rate, known cases found) are shown
    once, in the threshold slider, which starts at today's thresholds.
    """
    st.header(c["overview_header"], anchor=False)
    st.markdown(c["overview_lead"])

    with st.expander(c["levels_expander"]):
        st.markdown(c["levels_text"])

    with st.expander(c["looking_for"], icon=":material/search:"):
        for index, (column, explanation) in enumerate(zip(st.columns(3), fmt.RULE_EXPLANATIONS[lang])):
            with column, st.container(border=True, key=f"card_rule_{index}"):
                st.markdown(f"#### {explanation['label']}")
                st.markdown(explanation["meaning"])
                st.code(explanation["example"], language=None)
                st.markdown(f"**{c['why_suspicious']}** {explanation['why']}")

    with st.expander(c["status_header"], icon=":material/monitoring:"):
        counts = risk["risk_level"].value_counts()
        labels = [c["metric_flagged"], c["metric_high"], c["metric_medium"], c["metric_low"], c["metric_hub"]]
        values = [
            len(risk),
            counts.get("High", 0),
            counts.get("Medium", 0),
            counts.get("Low", 0),
            counts.get("Hub", 0),
        ]
        for column, label, value in zip(st.columns(5), labels, values):
            column.metric(label, fmt.fmt_int(int(value), lang), border=True)

    with st.expander(c["combo_header"], icon=":material/join_inner:"):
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

    with st.expander(c["slider_header"], icon=":material/tune:"):
        _threshold_slider(c, lang, sensitivity)


def _threshold_slider(c: dict, lang: str, sensitivity: pd.DataFrame) -> None:
    """Interactive what-if: how a rule's threshold changes workload and hits.

    Reads rule_threshold_sensitivity, which is precomputed in dbt, so moving
    the slider needs no new BigQuery query. Drawn inside the section's
    expander, so it has no heading of its own.
    """
    st.markdown(c["slider_intro"])

    rule_names = [rule["rule_name"] for rule in fmt.RULES.values()]
    rule_name = st.segmented_control(
        c["slider_rule"],
        rule_names,
        format_func=lambda name: fmt.rule_label_by_name(name, lang),
        default=rule_names[0],
        key="slider_rule",
    ) or rule_names[0]

    rows = sensitivity[sensitivity["rule_name"] == rule_name].set_index("threshold")
    current_threshold = int(rows.index[rows["is_current"]][0])
    unit = c["slider_units"][rule_name]
    threshold = st.slider(
        c["slider_label"][rule_name],
        min_value=int(rows.index.min()),
        max_value=int(rows.index.max()),
        value=current_threshold,
        key=f"slider_{rule_name}",
    )
    st.caption(c["slider_current"].format(value=current_threshold, unit=unit))

    current, selected = rows.loc[current_threshold], rows.loc[threshold]
    change = fmt.threshold_change(current, selected)

    def delta(value: float, suffix: str = "") -> str | None:
        if threshold == current_threshold:
            return None
        sign = "+" if value > 0 else ""
        return f"{sign}{fmt.fmt_int(value, lang)}{suffix}"

    col1, col2, col3 = st.columns(3)
    col1.metric(
        c["slider_metrics"][0],
        fmt.fmt_int(selected["flagged_accounts"], lang),
        delta=delta(change["extra_accounts"]),
        delta_color="inverse",  # more accounts to review is worse
        help=c["slider_delta_help"],
        border=True,
    )
    col2.metric(
        c["slider_metrics"][1],
        fmt.fmt_per_hundred(selected["precision"], lang),
        delta=delta(round((selected["precision"] - current["precision"]) * 100), " %-enh." if lang == "sv" else " pp"),
        help=c["slider_delta_help"],
        border=True,
    )
    col3.metric(
        c["slider_metrics"][2],
        fmt.fmt_per_hundred(selected["pattern_recall"], lang),
        delta=delta(
            round((selected["pattern_recall"] - current["pattern_recall"]) * 100),
            " %-enh." if lang == "sv" else " pp",
        ),
        help=c["slider_delta_help"],
        border=True,
    )

    if threshold == current_threshold:
        st.info(c["slider_is_current"], icon=":material/check_circle:")
    elif change["accounts_per_case"] is None:
        st.info(c["slider_same_cases"].format(accounts=delta(change["extra_accounts"])), icon=":material/info:")
    else:
        template = c["slider_more"] if change["extra_cases"] > 0 else c["slider_fewer"]
        st.info(
            template.format(
                cases=fmt.fmt_int(abs(change["extra_cases"]), lang),
                accounts=fmt.fmt_int(abs(change["extra_accounts"]), lang),
                per_case=fmt.fmt_int(change["accounts_per_case"], lang),
            ),
            icon=":material/balance:",
        )

    chart = pd.DataFrame(
        {
            c["slider_chart_series"][0]: (rows["precision"] * 100).round(1),
            c["slider_chart_series"][1]: (rows["pattern_recall"] * 100).round(1),
        },
        index=rows.index.rename(c["slider_units"][rule_name]),
    )
    st.line_chart(chart, color=[ui.DATA_GREY, ui.GREEN])
    st.caption(c["slider_chart_caption"])
    