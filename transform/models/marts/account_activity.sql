{#
    account_activity
    Grain: one row per account with at least one transaction.
    Counts each account's transactions in and out, with the same filters
    as the detection rules (no self-transfers, no exact duplicates).
    is_hub marks accounts with var('hub_min_transactions') transactions or
    more. They behave like payment hubs or clearing accounts, not like
    ordinary customers: in the data, the median account has 10 transactions
    and the 99.9th percentile 180, while the 15 hub accounts have 6,468 to
    169,756. The limit is set from that distribution, not from the labels
    (decision 015).
#}

with transactions as (

    select from_account_key, to_account_key
    from {{ ref('fct_transactions') }}
    where not is_self_transfer
      and not is_exact_duplicate

),

per_account as (

    select from_account_key as account_key from transactions
    union all
    select to_account_key from transactions

)

select
    account_key,
    count(*)                                                as transaction_count,
    count(*) >= {{ var('hub_min_transactions') }}           as is_hub

from per_account
group by account_key
