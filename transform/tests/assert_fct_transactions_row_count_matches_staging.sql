{#
    Row count reconciliation: fct_transactions must contain exactly
    as many rows as stg_transactions. The test returns a row (and
    fails) if the counts differ, including when the fact table is empty.
#}

with fct as (

    select count(*) as row_count
    from {{ ref('fct_transactions') }}

),

stg as (

    select count(*) as row_count
    from {{ ref('stg_transactions') }}

)

select
    fct.row_count as fct_rows,
    stg.row_count as stg_rows

from fct
cross join stg
where fct.row_count != stg.row_count