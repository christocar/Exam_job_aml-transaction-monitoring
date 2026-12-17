-- 03_exact_duplicates
-- Rows that are identical in every column. The source has no transaction
-- ID, so they cannot be told apart. Led to decision 009 (flag, not remove).
-- Run: see docs/data_profiling.md

select
    payment_format,
    payment_currency,
    count(*)                        as duplicate_rows,
    count(distinct transaction_id)  as distinct_ids,
    min(amount_paid)                as smallest_amount,
    max(amount_paid)                as largest_amount,
    countif(is_laundering)          as laundering_rows

from {{ ref('stg_transactions') }}
where is_exact_duplicate
group by payment_format, payment_currency
order by duplicate_rows desc
