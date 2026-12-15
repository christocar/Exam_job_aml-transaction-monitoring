{#
    Row count reconciliation: every pattern row must match exactly one
    transaction. Fewer bridge rows means unmatched pattern rows; more
    means a pattern row matched several transactions.
#}

with brg as (

    select count(*) as row_count
    from {{ ref('brg_pattern_transactions') }}

),

stg as (

    select count(*) as row_count
    from {{ ref('stg_patterns') }}

)

select
    brg.row_count as bridge_rows,
    stg.row_count as pattern_rows

from brg
cross join stg
where brg.row_count != stg.row_count