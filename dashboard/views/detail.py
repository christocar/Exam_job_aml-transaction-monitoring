"""Account detail view: why one account was flagged and its transactions.

The title, the account choice, the risk badge and the key figures stay
visible, so the user always sees which account is open. The sections
below them sit in expanders.
"""

import pandas as pd
import streamlit as st

import data
import formatting as fmt
import network
import ui


def render(c: dict, lang: str, filtered: pd.DataFrame, entity_types: list[str]) -> None:
    """Draw the review of the selected account.

    ``entity_types`` are all holder types in the data, so the type buttons
    stay the same whatever is selected.
    """
    st.header(c["detail_header"], anchor=False)
    st.markdown(c["detail_lead"])

    ui.type_pills(c, lang, entity_types)

    if filtered.empty:
        st.info(c["no_match"])
        return

    levels = fmt.RISK_LEVEL_LABELS[lang]
    options = filtered["account_ref"].tolist()
    labels = {row["account_ref"]: fmt.account_option_label(row, lang) for _, row in filtered.iterrows()}
    if st.session_state["selected_account"] not in options:
        st.session_state["selected_account"] = options[0]
    account_ref = st.selectbox(
        c["select_account"],
        options,
        format_func=labels.get,
        key="selected_account",
        help=c["select_account_help"],
    )
    row = filtered.loc[filtered["account_ref"] == account_ref].iloc[0]

    badge_color, badge_icon = ui.RISK_BADGE[row["risk_level"]]
    if row["is_hub"]:
        # Hub accounts have no hit rate: it would only reflect their size (decision 015).
        hit_rate = c["detail_hub"].format(n=fmt.fmt_int(row["transaction_count"], lang))
    else:
        hit_rate = c["detail_hit_rate"].format(n=round(row["expected_hit_rate"] * 100))
    st.badge(
        f"{c['detail_metrics'][0]}: {levels[row['risk_level']]} · {hit_rate}",
        icon=badge_icon,
        color=badge_color,
    )
    metric_values = [row["bank_name"], fmt.entity_type_label(row["entity_type"], lang), row["holder_ref"]]
    for column, label, value in zip(st.columns(3), c["detail_metrics"][1:], metric_values):
        column.metric(label, value, border=True)
    _flag_metrics(c, lang, row["account_key"])

    with st.expander(c["reasons_header"], icon=":material/flag:"):
        for index, reason in enumerate(fmt.detailed_reasons(row, lang)):
            with st.container(border=True, key=f"card_reason_{index}"):
                st.markdown(f"#### {reason['title']}")
                st.markdown(f"**{c['reason_what']}:** {reason['what']}")
                st.markdown(f"**{c['reason_normal']}:** {reason['normal']}")
                st.markdown(f"**{c['reason_why']}:** {reason['why']}")

    _network(c, lang, row)

    with st.expander(c["transactions_header"], icon=":material/receipt_long:"):
        transactions = data.load_account_transactions(row["account_key"])
        transactions["direction"] = transactions["direction"].map(fmt.DIRECTION_LABELS[lang])
        st.caption(c["transactions_caption"].format(n=fmt.fmt_int(len(transactions), lang)))
        st.dataframe(
            transactions.rename(columns=c["transaction_cols"]),
            hide_index=True,
            width="stretch",
        )


def _flag_metrics(c: dict, lang: str, account_key: str) -> None:
    """Second row of metrics: the transactions behind the flag.

    Counts and amounts come from the dbt model flagged_transactions, so they
    use exactly the same transactions as the detection rules.
    """
    summary = fmt.summarize_flag_amounts(data.load_flag_amounts(account_key))
    if summary is None:
        return

    by_rule = data.load_flag_counts_by_rule(account_key)
    parts = ", ".join(
        f"{fmt.rule_label_by_name(name, lang)} {fmt.fmt_int(count, lang)}"
        for name, count in zip(by_rule["rule_name"], by_rule["transaction_count"])
    )
    amount_help = c["flag_amount_help"].format(
        median=fmt.fmt_amount(summary["main_median"], lang),
        total=fmt.fmt_amount(summary["main_amount"], lang),
        largest=fmt.fmt_amount(summary["main_largest"], lang),
        currency=summary["main_currency"],
    )
    if summary["other_amounts"]:
        others = ", ".join(f"{name} {fmt.fmt_amount(value, lang)}" for name, value in summary["other_amounts"])
        amount_help += "\n\n" + c["flag_amount_other"].format(others=others)
    days = summary["days"]
    period = c["flag_period_value_one"] if days == 1 else c["flag_period_value"].format(days=days)

    col1, col2, col3 = st.columns(3)
    col1.metric(
        c["flag_count_label"],
        fmt.fmt_int(summary["transaction_count"], lang),
        help=c["flag_count_help"] + "\n\n" + c["flag_count_by_rule"].format(parts=parts),
        border=True,
    )
    col2.metric(
        c["flag_amount_label"].format(currency=summary["main_currency"]),
        fmt.fmt_amount(summary["main_median"], lang),
        help=amount_help,
        border=True,
    )
    col3.metric(
        c["flag_period_label"],
        period,
        help=c["flag_period_help"].format(first=summary["first_date"], last=summary["last_date"]),
        border=True,
    )


def _network(c: dict, lang: str, row: pd.Series) -> None:
    """Draw the money flows around the account as a network picture.

    The expander is created only when there are flows to show, so an
    account without a network gets no empty section.
    """
    edges = data.load_account_network(row["account_key"])
    if edges.empty:
        return
    shown, hidden = network.select_edges(edges)
    dot = network.network_dot(
        shown,
        row["account_ref"],
        hidden,
        c["network_more"],
        format_number=lambda value: fmt.fmt_int(value, lang),
    )

    with st.expander(c["network_header"], icon=":material/hub:"):
        st.markdown(c["network_intro"])
        with st.container(border=True, key="card_network"):
            # Natural size: stretching a tall graph to full width makes it huge.
            st.graphviz_chart(dot, width="content")
        st.markdown(c["network_legend"])
        if any(hidden.values()):
            st.caption(c["network_hidden"])