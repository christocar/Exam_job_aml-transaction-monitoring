{#
    brg_pattern_transactions
    Grain: one row per (laundering attempt, transaction).
    The patterns source has no transaction ID, so each pattern row is
    matched to stg_transactions on every descriptive column. Only
    transactions labelled as laundering are candidates. A reconciliation
    test checks that every pattern row matches exactly one transaction.
#}

with patterns as (

    select * from {{ ref('stg_patterns') }}

),

laundering_transactions as (

    select *
    from {{ ref('stg_transactions') }}
    where is_laundering

)

select
    concat(cast(p.attempt_id as string), '|', t.transaction_id)    as pattern_transaction_key,
    p.attempt_id,
    t.transaction_id

from patterns as p
inner join laundering_transactions as t
    on  p.transaction_at     = t.transaction_at
    and p.from_account_key   = t.from_account_key
    and p.to_account_key     = t.to_account_key
    and p.amount_paid        = t.amount_paid
    and p.payment_currency   = t.payment_currency
    and p.amount_received    = t.amount_received
    and p.receiving_currency = t.receiving_currency
    and p.payment_format     = t.payment_format
    