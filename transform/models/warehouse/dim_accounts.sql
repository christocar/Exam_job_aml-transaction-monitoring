{#
    dim_accounts
    Grain: one row per account (bank + account number).
    Role-playing dimension: fct_transactions references it twice,
    as sender (from_account_key) and as receiver (to_account_key).
    entity_name is treated as personal data and is pseudonymized
    before it is exposed in marts and the dashboard.
#}

select
    account_key,
    account_id,
    bank_id,
    entity_id,
    entity_name,
    entity_type

from {{ ref('stg_accounts') }}