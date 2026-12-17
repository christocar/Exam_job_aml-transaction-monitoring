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
            transaction_count,
            is_hub,
            priority_rank
        from `{MARTS}.mart_account_risk`
        order by priority_rank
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
def load_account_network(account_key: str) -> pd.DataFrame:
    """Money flows around one account, for the network picture.

    One row per sender and receiver pair: every pair that involves the
    account, plus the other links of the cycles the account is part of.
    is_flagged marks pairs with transactions behind the flag. sort_amount
    is the pair's largest total in a single currency (currencies are never
    added together); it only decides the order when two pairs have the same
    number of transactions. Accounts get
    numeric node ids per query and masked labels, so no account key or full
    account number reaches the browser.
    """
    sql = f"""
        with flagged as (
            select distinct transaction_id, from_account_key, to_account_key, rule_name
            from `{MARTS}.flagged_transactions`
            where account_key = @account_key
        ),

        direct_by_currency as (
            select
                t.from_account_key                      as src,
                t.to_account_key                        as dst,
                count(*)                                as transaction_count,
                sum(t.amount_paid)                      as amount,
                logical_or(f.transaction_id is not null) as is_flagged
            from `{WAREHOUSE}.fct_transactions` as t
            left join (select distinct transaction_id from flagged) as f using (transaction_id)
            where (t.from_account_key = @account_key or t.to_account_key = @account_key)
              and not t.is_self_transfer
            group by t.from_account_key, t.to_account_key, t.paid_currency_key
        ),

        direct_edges as (
            select
                src,
                dst,
                sum(transaction_count)                  as transaction_count,
                max(amount)                             as sort_amount,
                logical_or(is_flagged)                  as is_flagged
            from direct_by_currency
            group by src, dst
        ),

        -- Links of the account's cycles that do not touch the account itself
        cycle_edges as (
            select
                from_account_key                        as src,
                to_account_key                          as dst,
                count(*)                                as transaction_count,
                cast(0 as numeric)                      as sort_amount,
                true                                    as is_flagged
            from flagged
            where rule_name = 'CYCLE'
              and from_account_key != @account_key
              and to_account_key != @account_key
            group by from_account_key, to_account_key
        ),

        edges as (
            select * from direct_edges
            union all
            select * from cycle_edges
        ),

        nodes as (
            select key, dense_rank() over (order by key) as node_id
            from (select src as key from edges union distinct select dst from edges)
        ),

        labels as (
            select
                n.key,
                n.node_id,
                concat('****', right(a.account_id, 4))  as masked_account,
                b.bank_name
            from nodes as n
            inner join `{WAREHOUSE}.dim_accounts` as a on a.account_key = n.key
            inner join `{WAREHOUSE}.dim_banks` as b on b.bank_id = a.bank_id
        )

        select
            s.node_id                                   as src_id,
            s.masked_account                            as src_account,
            s.bank_name                                 as src_bank,
            e.src = @account_key                        as src_is_center,
            d.node_id                                   as dst_id,
            d.masked_account                            as dst_account,
            d.bank_name                                 as dst_bank,
            e.dst = @account_key                        as dst_is_center,
            e.transaction_count,
            e.sort_amount,
            e.is_flagged
        from edges as e
        inner join labels as s on s.key = e.src
        inner join labels as d on d.key = e.dst
    """
    params = [bigquery.ScalarQueryParameter("account_key", "STRING", account_key)]
    return _query(sql, params)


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
    """Transactions behind the account's flags, summarized per currency.

    Each transaction is counted once, even if it is part of several rules.
    The median is returned besides the sum, because amounts in the data are
    very skewed: a few huge transfers can dominate the sum.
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
            approx_quantiles(amount_paid, 2)[offset(1)] as median_amount,
            max(amount_paid)        as largest_amount,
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
    