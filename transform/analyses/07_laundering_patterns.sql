-- 07_laundering_patterns
-- The known laundering attempts in the patterns file, per pattern type:
-- how many, how many transactions each and how long they last. Shows which
-- patterns the rules target (fan-out, fan-in, cycle) and their size.
-- Ground truth: used to understand the data, never as rule input.
-- Run: see docs/data_profiling.md

select
    pattern_type,
    count(*)                                                    as attempts,
    sum(transaction_count)                                      as transactions,
    min(transaction_count)                                      as min_transactions,
    approx_quantiles(transaction_count, 2)[offset(1)]           as median_transactions,
    max(transaction_count)                                      as max_transactions,
    round(avg(timestamp_diff(
        cast(last_transaction_at as timestamp),
        cast(first_transaction_at as timestamp),
        hour) / 24), 1)                                         as avg_duration_days

from {{ ref('dim_laundering_attempts') }}
group by pattern_type
order by attempts desc
