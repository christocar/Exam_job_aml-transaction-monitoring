"""Flagged accounts view: the work list for investigators."""

from functools import partial

import pandas as pd
import streamlit as st

import formatting as fmt
import state
import ui


def render(c: dict, lang: str, filtered: pd.DataFrame, entity_types: list[str]) -> None:
    """Draw type buttons, summary metrics, the account table and the CSV export.

    ``entity_types`` are all holder types in the data, for the type buttons.
    """
    levels = fmt.RISK_LEVEL_LABELS[lang]
    ui.type_pills(c, lang, entity_types)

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
            # Shown as text so that accounts without a chain get an empty cell instead of "None".
            cols["cycle"]: filtered["shortest_cycle_length"].map(lambda v: "" if pd.isna(v) else str(int(v))),
            cols["bank"]: filtered["bank_name"],
            cols["type"]: filtered["entity_type"].map(lambda value: fmt.entity_type_label(value, lang)),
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
        for code, (bg, fg) in ui.RISK_STYLE.items()
    }
    styled = accounts_display.style.map(lambda v: risk_css.get(v, ""), subset=[cols["risk_level"]])
    st.dataframe(
        styled,
        hide_index=True,
        width="stretch",
        key=table_key,
        # st.dataframe has no args parameter, so the key is bound with partial.
        on_select=partial(state.open_selected_account, table_key),
        selection_mode="single-row",
        column_config={
            cols["reasons"]: st.column_config.ListColumn(cols["reasons"], width="large"),
            cols["receivers"]: st.column_config.ProgressColumn(
                cols["receivers"], help=c["accounts_help"]["receivers"],
                min_value=0, max_value=bar_max["receivers"], format="%d", color=ui.DATA_GREY,
            ),
            cols["senders"]: st.column_config.ProgressColumn(
                cols["senders"], help=c["accounts_help"]["senders"],
                min_value=0, max_value=bar_max["senders"], format="%d", color=ui.DATA_GREY,
            ),
            cols["cycle"]: st.column_config.TextColumn(cols["cycle"], help=c["accounts_help"]["cycle"]),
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
    