-- 01_dataset_overview
-- Size and time span of the source data, and the share labelled as
-- laundering (the base rate the detection rules are compared with).
-- Run: see docs/data_profiling.md

with raw_counts as (

    select
        (select count(*) from {{ source('aml_raw', 'transactions') }})  as raw_transactions,
        (select count(*) from {{ source('aml_raw', 'accounts') }})      as raw_accounts,
        (select count(*) from {{ source('aml_raw', 'patterns') }})      as raw_pattern_rows,
        (select count(distinct attempt_id) from {{ ref('stg_patterns') }}) as laundering_attempts

),

transactions as (

    select
        min(transaction_at)                                 as first_transaction_at,
        max(transaction_at)                                 as last_transaction_at,
        count(distinct from_bank_id)                        as sending_banks,
        count(distinct from_account_key)                    as sending_accounts,
        count(distinct to_account_key)                      as receiving_accounts,
        countif(is_laundering)                              as laundering_transactions,
        round(100 * countif(is_laundering) / count(*), 3)   as laundering_share_pct
    from {{ ref('stg_transactions') }}

)

select *
from raw_counts
cross join transactions
