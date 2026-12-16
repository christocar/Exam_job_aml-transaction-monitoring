"""Data access for the AML dashboard.

Reads only from the marts layer and pseudonymized or masked columns.
The laundering labels (is_laundering) are never loaded, since a real
investigator would not have them.
"""

import os

import pandas as pd
import streamlit as st
from google.cloud import bigquery

PROJECT_ID = os.getenv("GCP_PROJECT_ID", "aml-monitoring-christocar")
LOCATION = "EU"
MARTS = f"{PROJECT_ID}.aml_marts"
WAREHOUSE = f"{PROJECT_ID}.aml_warehouse"
CACHE_SECONDS = 3600


@st.cache_resource
def get_client() -> bigquery.Client:
    """One BigQuery client per app session, authenticated with ADC."""
    return bigquery.Client(project=PROJECT_ID, location=LOCATION)


def _query(sql: str, params: list | None = None) -> pd.DataFrame:
    job_config = bigquery.QueryJobConfig(query_parameters=params or [])
    return get_client().query(sql, job_config=job_config).to_dataframe()


@st.cache_data(ttl=CACHE_SECONDS)
def load_account_risk() -> pd.DataFrame:
    """All flagged accounts with risk level, priority and rule flags."""
    sql = f"""
        select
            account_key,
            account_ref,
            holder_ref,
            account_id_masked,
            entity_type,
            bank_name,
            is_fan_out,
            is_fan_in,
            is_cycle,
            fan_out_receivers,
            fan_in_senders,
            shortest_cycle_length,
            risk_score,
            risk_level,
            rule_combination,
            expected_hit_rate,
            priority_rank
        from `{MARTS}.mart_account_risk`
        order by priority_rank
    """
    return _query(sql)


@st.cache_data(ttl=CACHE_SECONDS)
def load_rule_evaluation() -> pd.DataFrame:
    """Precision, pattern recall and lift per detection rule."""
    sql = f"""
        select
            rule_name,
            flagged_accounts,
            precision,
            pattern_recall,
            lift
        from `{MARTS}.rule_evaluation`
        order by lift desc
    """
    return _query(sql)


@st.cache_data(ttl=CACHE_SECONDS)
def load_rule_combinations() -> pd.DataFrame:
    """Precision and lift per combination of rules, best first."""
    sql = f"""
        select
            rule_combination,
            flagged_accounts,
            precision,
            lift,
            risk_level
        from `{MARTS}.rule_combination_evaluation`
        order by precision desc
    """
    return _query(sql)


@st.cache_data(ttl=CACHE_SECONDS)
def load_threshold_sensitivity() -> pd.DataFrame:
    """Flagged accounts, precision and pattern recall per rule and threshold."""
    sql = f"""
        select
            rule_name,
            threshold,
            is_current,
            flagged_accounts,
            flagged_laundering_accounts,
            precision,
            pattern_recall
        from `{MARTS}.rule_threshold_sensitivity`
        order by rule_name, threshold
    """
    return _query(sql)


@st.cache_data(ttl=CACHE_SECONDS)
def load_account_transactions(account_key: str) -> pd.DataFrame:
    """Transactions for one account, with the counterparty masked."""
    sql = f"""
        select
            t.transaction_at,
            if(t.from_account_key = @account_key, 'Utgående', 'Inkommande') as direction,
            concat('****', right(c.account_id, 4))                            as counterparty_account,
            cb.bank_name                                                       as counterparty_bank,
            t.amount_paid,
            t.paid_currency_key                                                as currency,
            t.payment_format_key                                               as payment_format
        from `{WAREHOUSE}.fct_transactions` as t
        inner join `{WAREHOUSE}.dim_accounts` as c
            on c.account_key = if(
                t.from_account_key = @account_key,
                t.to_account_key,
                t.from_account_key
            )
        inner join `{WAREHOUSE}.dim_banks` as cb
            on cb.bank_id = c.bank_id
        where t.from_account_key = @account_key
           or t.to_account_key = @account_key
        order by t.transaction_at
    """
    params = [bigquery.ScalarQueryParameter("account_key", "STRING", account_key)]
    return _query(sql, params)
    


@st.cache_data(ttl=CACHE_SECONDS)
def load_flag_amounts(account_key: str) -> pd.DataFrame:
    """Transactions behind the account's flags, summed per currency.

    Each transaction is counted once, even if it is part of several rules.
    """
    sql = f"""
        with transactions as (
            select distinct
                transaction_id,
                transaction_at,
                amount_paid,
                paid_currency_key
            from `{MARTS}.flagged_transactions`
            where account_key = @account_key
        )
        select
            paid_currency_key       as currency,
            count(*)                as transaction_count,
            sum(amount_paid)        as amount,
            min(transaction_at)     as first_at,
            max(transaction_at)     as last_at
        from transactions
        group by paid_currency_key
    """
    params = [bigquery.ScalarQueryParameter("account_key", "STRING", account_key)]
    return _query(sql, params)


@st.cache_data(ttl=CACHE_SECONDS)
def load_flag_counts_by_rule(account_key: str) -> pd.DataFrame:
    """Number of transactions behind the account's flag, per rule."""
    sql = f"""
        select
            rule_name,
            count(*) as transaction_count
        from `{MARTS}.flagged_transactions`
        where account_key = @account_key
        group by rule_name
    """
    params = [bigquery.ScalarQueryParameter("account_key", "STRING", account_key)]
    return _query(sql, params)
    