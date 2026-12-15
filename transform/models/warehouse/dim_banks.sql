{#
    dim_banks
    Grain: one row per bank.
    Built from stg_accounts. The unique test on bank_id guarantees
    that each bank ID maps to exactly one bank name.
#}

select distinct
    bank_id,
    bank_name

from {{ ref('stg_accounts') }}