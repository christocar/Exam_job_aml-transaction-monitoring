-- 04_categorical_mix
-- How transactions are spread over payment formats and currencies, and the
-- laundering share in each. Shows which categories carry the laundering.
-- Run: see docs/data_profiling.md

with transactions as (

    select * from {{ ref('stg_transactions') }}

)

select
    'payment_format'                                        as dimension,
    payment_format                                          as value,
    count(*)                                                as transactions,
    round(100 * count(*) / sum(count(*)) over (), 2)        as share_pct,
    countif(is_laundering)                                  as laundering_transactions,
    round(100 * countif(is_laundering) / count(*), 3)       as laundering_share_pct
from transactions
group by payment_format

union all

select
    'payment_currency',
    payment_currency,
    count(*),
    round(100 * count(*) / sum(count(*)) over (), 2),
    countif(is_laundering),
    round(100 * countif(is_laundering) / count(*), 3)
from transactions
group by payment_currency

order by dimension, transactions desc
