"""Unit tests for dashboard/formatting.py.

formatting.py has no Streamlit or BigQuery imports, so these tests run
fast and without credentials, locally and in CI.
"""

import re
from pathlib import Path

import pandas as pd
import pytest

import formatting as fmt

DBT_PROJECT = Path(__file__).resolve().parents[1] / "transform" / "dbt_project.yml"


def account_row(**overrides) -> pd.Series:
    """A flagged account as it comes from mart_account_risk."""
    row = {
        "account_ref": "ACC-000CA1B2C3D4",
        "risk_level": "High",
        "entity_type": "Individual",
        "bank_name": "First Bank",
        "is_fan_out": True,
        "is_fan_in": False,
        "is_cycle": True,
        "fan_out_receivers": 12,
        "fan_in_senders": None,
        "shortest_cycle_length": 3,
    }
    row.update(overrides)
    return pd.Series(row)


# ---------- Numbers ----------


@pytest.mark.parametrize(
    ("value", "lang", "expected"),
    [
        (5078345, "sv", "5 078 345"),
        (5078345, "en", "5,078,345"),
        (999, "sv", "999"),
        (0, "en", "0"),
    ],
)
def test_fmt_int_uses_the_thousands_separator_of_the_language(value, lang, expected):
    assert fmt.fmt_int(value, lang) == expected


def test_fmt_per_hundred_rounds_to_whole_numbers():
    assert fmt.fmt_per_hundred(0.103, "sv") == "10 av 100"
    assert fmt.fmt_per_hundred(0.886, "en") == "89 in 100"


def test_fmt_times_uses_the_decimal_mark_of_the_language():
    assert fmt.fmt_times(8.4, "sv") == "8,4 gånger"
    assert fmt.fmt_times(8.4, "en") == "8.4 times"


def test_fmt_amount_rounds_to_whole_units():
    assert fmt.fmt_amount(2080000.4, "sv") == "2 080 000"
    assert fmt.fmt_amount(1234.5, "en") == "1,234"  # Python rounds halves to even


# ---------- Rule labels ----------


def test_rule_label_by_name_returns_plain_language():
    assert fmt.rule_label_by_name("FAN-IN", "sv") == "Samlar in pengar"
    assert fmt.rule_label_by_name("CYCLE", "en") == "Money goes in circles"


def test_rule_label_by_name_keeps_unknown_names():
    assert fmt.rule_label_by_name("UNKNOWN", "sv") == "UNKNOWN"


def test_combination_label_joins_the_rules():
    assert fmt.combination_label("FAN-OUT+FAN-IN", "sv") == "Sprider pengar + Samlar in pengar"


def test_rule_labels_lists_only_triggered_rules():
    assert fmt.rule_labels(account_row(), "en") == ["Spreads money", "Money goes in circles"]


# ---------- Reasons ----------


def test_short_reason_explains_each_triggered_rule():
    reason = fmt.short_reason(account_row(), "sv")
    assert reason == "Skickade till 12 olika mottagare (vanligt: 1) · Pengar kom tillbaka via 3 steg inom 7 dagar"


def test_detailed_reasons_has_one_entry_per_rule_with_all_parts():
    reasons = fmt.detailed_reasons(account_row(is_fan_in=True, fan_in_senders=15), "en")
    assert [reason["title"] for reason in reasons] == ["Spreads money", "Collects money", "Money goes in circles"]
    for reason in reasons:
        assert set(reason) == {"title", "what", "normal", "why"}
        assert all(reason.values())


# ---------- Account picker ----------


def test_entity_type_label_translates_known_types_to_swedish():
    assert fmt.entity_type_label("Individual", "sv") == "Privatperson"
    assert fmt.entity_type_label("Corporation", "sv") == "Aktiebolag"


def test_entity_type_label_keeps_undocumented_types_and_english():
    assert fmt.entity_type_label("Direct", "sv") == "Direct"
    assert fmt.entity_type_label("Individual", "en") == "Individual"


def test_account_option_label_contains_every_searchable_part():
    label = fmt.account_option_label(account_row(), "sv")
    assert label == "Hög · Privatperson · First Bank · Sprider pengar, Pengar går runt · ACC-000CA1B2C3D4"


# ---------- Transactions behind a flag ----------


def test_summarize_flag_amounts_returns_none_without_transactions():
    empty = pd.DataFrame(
        columns=["currency", "transaction_count", "amount", "median_amount", "largest_amount", "first_at", "last_at"]
    )
    assert fmt.summarize_flag_amounts(empty) is None


def test_summarize_flag_amounts_never_adds_currencies_together():
    per_currency = pd.DataFrame(
        {
            "currency": ["Euro", "US Dollar"],
            "transaction_count": [4, 21],
            "amount": [99000.5, 2080000.4],
            "median_amount": [900.0, 1018.0],
            "largest_amount": [60000.0, 1615849280.83],
            "first_at": pd.to_datetime(["2022-09-03 10:00", "2022-09-01 08:00"]),
            "last_at": pd.to_datetime(["2022-09-04 10:00", "2022-09-05 09:00"]),
        }
    )
    summary = fmt.summarize_flag_amounts(per_currency)
    assert summary["transaction_count"] == 25
    assert summary["main_currency"] == "US Dollar"
    assert summary["main_amount"] == pytest.approx(2080000.4)
    assert summary["main_median"] == pytest.approx(1018.0)
    assert summary["main_largest"] == pytest.approx(1615849280.83)
    assert summary["other_amounts"] == [("Euro", pytest.approx(99000.5))]
    assert summary["days"] == 5


# ---------- Threshold slider ----------


def test_threshold_change_counts_accounts_per_extra_case():
    current = {"flagged_accounts": 2913, "flagged_laundering_accounts": 300}
    lower = {"flagged_accounts": 5396, "flagged_laundering_accounts": 448}
    change = fmt.threshold_change(current, lower)
    assert change == {"extra_accounts": 2483, "extra_cases": 148, "accounts_per_case": 17}


def test_threshold_change_without_new_cases_has_no_cost_per_case():
    current = {"flagged_accounts": 100, "flagged_laundering_accounts": 10}
    same = {"flagged_accounts": 120, "flagged_laundering_accounts": 10}
    assert fmt.threshold_change(current, same)["accounts_per_case"] is None


# ---------- Consistency with dbt ----------


def test_hub_limit_in_the_texts_matches_dbt():
    """The texts say "more than 1 000 transactions"; the dbt limit must agree."""
    assert dbt_var("hub_min_transactions") == 1000


def dbt_var(name: str) -> float:
    """Read a variable from transform/dbt_project.yml."""
    match = re.search(rf"^\s*{name}:\s*([\d.]+)", DBT_PROJECT.read_text(encoding="utf-8"), re.MULTILINE)
    assert match, f"{name} not found in dbt_project.yml"
    return float(match.group(1))


def test_dashboard_thresholds_match_the_dbt_rules():
    """The explanations in the dashboard must state the thresholds the rules use."""
    assert fmt.FAN_OUT_THRESHOLD == dbt_var("fan_out_min_counterparties")
    assert fmt.FAN_IN_THRESHOLD == dbt_var("fan_in_min_counterparties")
    assert fmt.CYCLE_MAX_DAYS == dbt_var("cycle_max_days")


def test_risk_levels_match_the_dbt_risk_levels():
    for labels in fmt.RISK_LEVEL_LABELS.values():
        assert set(labels) == {"High", "Medium", "Low", "Hub"}
        