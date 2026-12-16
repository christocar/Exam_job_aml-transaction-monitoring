{#
    rule_fan_in
    Grain: one row per account flagged by the fan-in rule.
    Fan-in: an account receives money from many different senders,
    collecting funds from several sources into one account.
    Threshold: var('fan_in_min_counterparties'), chosen from the
    distribution of normal accounts (about the 99th percentile).
    Self-transfers and flagged exact duplicates are excluded.
#}

with incoming as (

    select
        to_account_key      as account_key,
        from_account_key    as counterparty_key,
        transaction_at
    from {{ ref('fct_transactions') }}
    where not is_self_transfer
      and not is_exact_duplicate

)

select
    account_key,
    'FAN-IN'                            as rule_name,
    count(distinct counterparty_key)    as counterparty_count,
    count(*)                            as transaction_count,
    min(transaction_at)                 as first_transaction_at,
    max(transaction_at)                 as last_transaction_at

from incoming
group by account_key
having count(distinct counterparty_key) >= {{ var('fan_in_min_counterparties') }}
