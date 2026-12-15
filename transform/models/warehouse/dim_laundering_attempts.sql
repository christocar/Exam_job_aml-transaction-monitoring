{#
    dim_laundering_attempts
    Grain: one row per known laundering attempt (ground truth).
    Built from stg_patterns. Used only to evaluate detection rules,
    never as input to them.
#}

select
    attempt_id,
    pattern_type,
    pattern_detail,
    count(*)                as transaction_count,
    min(transaction_at)     as first_transaction_at,
    max(transaction_at)     as last_transaction_at

from {{ ref('stg_patterns') }}
group by attempt_id, pattern_type, pattern_detail
