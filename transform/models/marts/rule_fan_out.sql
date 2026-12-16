{#
    rule_fan_out
    Grain: one row per account flagged by the fan-out rule.
    Fan-out: an account sends money to many different receivers,
    spreading funds to make them hard to trace.
    Threshold: var('fan_out_min_counterparties'), chosen from the
    distribution of normal accounts (about the 99th percentile).
    Self-transfers and flagged exact duplicates are excluded.
#}

with outgoing as (

    select
        from_account_key    as account_key,
        to_account_key      as counterparty_key,
        transaction_at
    from {{ ref('fct_transactions') }}
    where not is_self_transfer
      and not is_exact_duplicate

)

select
    account_key,
    'FAN-OUT'                           as rule_name,
    count(distinct counterparty_key)    as counterparty_count,
    count(*)                            as transaction_count,
    min(transaction_at)                 as first_transaction_at,
    max(transaction_at)                 as last_transaction_at

from outgoing
group by account_key
having count(distinct counterparty_key) >= {{ var('fan_out_min_counterparties') }}
